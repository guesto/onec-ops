"""Перекрёстная загрузка XML-выгрузки между платформами.

Берёт выгрузки из test_platforms (``<корень>/test_platforms/<версия>/xml``),
поэтому запускается после него. Новая платформа читает старый формат;
старая на новый формат должна получить отказ onec-ops до запуска 1С.
"""

from __future__ import annotations

import pytest

from onec_ops.lib.xml_format import FORMAT_MIN_PLATFORM, read_format_version

from .conftest import live_platforms, platform_id


def pytest_generate_tests(metafunc):
    if "source" in metafunc.fixturenames:
        platforms = live_platforms()
        metafunc.parametrize(
            "source", platforms or [None], ids=[platform_id(p) for p in platforms] or ["-"]
        )


def test_load_from(ws, source, live_root):
    if source is None or platform_id(source) == platform_id(ws.platform):
        pytest.skip("та же платформа")
    xml = live_root / "test_platforms" / platform_id(source) / "xml"
    if not (xml / "Configuration.xml").is_file():
        pytest.skip(f"нет выгрузки {platform_id(source)}")
    target = ws.root / f"from-{platform_id(source)}"
    created = ws.run(
        f"create_{platform_id(source)}", "create-ib", "--type", "file", "--path", str(target)
    )
    assert created.returncode == 0, created.explain()

    result = ws.run(
        f"load_{platform_id(source)}", "load-config", "--ib", str(target), "--from", str(xml)
    )
    fmt = read_format_version(xml / "Configuration.xml")
    required = FORMAT_MIN_PLATFORM.get(fmt) if fmt else None
    if required is not None and ws.version[:3] < required:
        assert result.returncode == 1, result.explain()
        assert "--platform" in result.output, result.explain()
    else:
        assert result.returncode == 0, result.explain()

"""Тесты проверки версии формата XML-выгрузки (#33)."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from onec_ops.actions.load_config import LoadConfigAction
from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.runner import RunContext
from onec_ops.lib.xml_format import check_format_supported, read_format_version

PLATFORM_851 = Path("/opt/1cv8/x86_64/8.5.1.1529/1cv8")
PLATFORM_854 = Path("/opt/1cv8/x86_64/8.5.4.2072/1cv8")


def _xml(version: str) -> str:
    return (
        '﻿<?xml version="1.0" encoding="UTF-8"?>\n'
        '<MetaDataObject xmlns="http://v8.1c.ru/8.3/MDClasses"\n'
        f'\txmlns:xs="http://www.w3.org/2001/XMLSchema" version="{version}">\n'
        '\t<Configuration uuid="1"/>\n</MetaDataObject>\n'
    )


def _write(path: Path, version: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_xml(version), encoding="utf-8")
    return path


def test_read_format_version(tmp_path):
    assert read_format_version(_write(tmp_path / "Configuration.xml", "2.22")) == (2, 22)


def test_read_format_version_skips_xml_declaration(tmp_path):
    path = tmp_path / "a.xml"
    path.write_text('<?xml version="1.0"?>\n<Other version="2.22"/>', encoding="utf-8")
    assert read_format_version(path) is None


def test_read_format_version_missing_file(tmp_path):
    assert read_format_version(tmp_path / "nope.xml") is None


@pytest.mark.parametrize(
    ("version", "platform"),
    [
        ("2.22", (8, 5, 4, 2072)),
        ("2.21", (8, 5, 4, 2072)),
        ("2.21", (8, 5, 1, 1529)),
        ("2.20", (8, 3, 27, 1)),
        ("2.99", (8, 5, 1, 1529)),
    ],
)
def test_supported_or_unknown_pairs_pass(tmp_path, version, platform):
    check_format_supported([_write(tmp_path / "Configuration.xml", version)], platform)


def test_unknown_platform_skips_check(tmp_path):
    check_format_supported([_write(tmp_path / "Configuration.xml", "2.22")], None)


@pytest.mark.parametrize(
    ("version", "platform", "required"),
    [("2.22", (8, 5, 1, 1529), "8.5.4"), ("2.21", (8, 3, 27, 1859), "8.5.1")],
)
def test_newer_format_rejected(tmp_path, version, platform, required):
    path = _write(tmp_path / "Configuration.xml", version)
    with pytest.raises(OneCOpsError, match=rf"формате {version}.*{required} и новее"):
        check_format_supported([path], platform)


def _namespace(tmp_path: Path, **options) -> argparse.Namespace:
    ib = tmp_path / "ib"
    ib.mkdir(exist_ok=True)
    (ib / "1Cv8.1CD").touch()
    values = {
        "ib": ib,
        "from_": tmp_path / "xml",
        "extension": None,
        "all_extensions": False,
        "update_db_cfg": False,
        "partial_items": None,
    }
    values.update(options)
    return argparse.Namespace(**values)


def test_load_config_rejects_854_dump_on_851(tmp_path):
    _write(tmp_path / "xml" / "Configuration.xml", "2.22")
    with pytest.raises(OneCOpsError, match="--platform"):
        LoadConfigAction().pre_run(_namespace(tmp_path), RunContext(PLATFORM_851))


def test_load_config_accepts_851_dump_on_854(tmp_path):
    _write(tmp_path / "xml" / "Configuration.xml", "2.21")
    LoadConfigAction().pre_run(_namespace(tmp_path), RunContext(PLATFORM_854))


def test_load_config_checks_extension_dirs(tmp_path):
    _write(tmp_path / "xml" / "Ext1" / "Configuration.xml", "2.21")
    _write(tmp_path / "xml" / "Ext2" / "Configuration.xml", "2.22")
    ns = _namespace(tmp_path, all_extensions=True)
    with pytest.raises(OneCOpsError, match="2.22"):
        LoadConfigAction().pre_run(ns, RunContext(PLATFORM_851))


def test_load_config_checks_partial_files(tmp_path):
    _write(tmp_path / "xml" / "Catalogs" / "Клиенты.xml", "2.22")
    (tmp_path / "xml" / "Catalogs" / "Клиенты" / "Ext").mkdir(parents=True)
    (tmp_path / "xml" / "Catalogs" / "Клиенты" / "Ext" / "ObjectModule.bsl").write_text("")
    ns = _namespace(
        tmp_path,
        partial_items=["Catalogs/Клиенты/Ext/ObjectModule.bsl", "Catalogs/Клиенты.xml"],
    )
    try:
        with pytest.raises(OneCOpsError, match="Клиенты.xml"):
            LoadConfigAction().pre_run(ns, RunContext(PLATFORM_851))
    finally:
        LoadConfigAction().cleanup(ns)
    assert getattr(ns, "partial_list_path", None) is None


def test_load_config_unknown_platform_path_not_checked(tmp_path):
    _write(tmp_path / "xml" / "Configuration.xml", "2.22")
    LoadConfigAction().pre_run(_namespace(tmp_path), RunContext(tmp_path / "1cv8"))


def test_cli_load_config_does_not_start_1c(tmp_path, mocker, caplog):
    from onec_ops.cli import main

    _write(tmp_path / "xml" / "Configuration.xml", "2.22")
    ib = tmp_path / "ib"
    ib.mkdir()
    (ib / "1Cv8.1CD").touch()
    mocker.patch("onec_ops.cli.check_environment")
    run = mocker.patch("onec_ops.cli.run_1c")
    code = main(
        [
            "--platform",
            str(PLATFORM_851),
            "--ib",
            str(ib),
            "load-config",
            "--from",
            str(tmp_path / "xml"),
        ]
    )
    assert code == 1
    run.assert_not_called()
    assert "Неизвестная версия формата 2.22" in caplog.text

"""Тесты действия dump-config."""

from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from onec_ops.actions.dump_config import DumpConfigAction
from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.runner import RunContext


def _namespace(tmp_path: Path, **options) -> argparse.Namespace:
    ib = tmp_path / "ib"
    ib.mkdir(exist_ok=True)
    (ib / "1Cv8.1CD").touch()
    values = {
        "ib": ib,
        "to": tmp_path / "xml",
        "format": None,
        "extension": None,
        "all_extensions": False,
    }
    values.update(options)
    return argparse.Namespace(**values)


def _base_args(ns: argparse.Namespace) -> list[str]:
    return [
        "DESIGNER",
        "/F",
        str(ns.ib),
        "/DisableStartupDialogs",
        "/DumpConfigToFiles",
        str(Path(ns.to).resolve()),
    ]


def test_validate_extension_and_all_extensions_mutually_exclusive(tmp_path):
    with pytest.raises(OneCOpsError, match="взаимоисключающие"):
        DumpConfigAction().validate(_namespace(tmp_path, extension="Test", all_extensions=True))


def test_validate_ok(tmp_path):
    DumpConfigAction().validate(_namespace(tmp_path))


def test_build_1c_args_default_no_format(tmp_path):
    parser = argparse.ArgumentParser()
    action = DumpConfigAction()
    action.add_arguments(parser)
    ns = parser.parse_args(["--to", str(tmp_path / "xml")])
    ns.ib = tmp_path / "ib"

    args = action.build_1c_args(ns, RunContext(tmp_path / "1cv8"))

    assert ns.format is None
    assert args == _base_args(ns)
    assert "-Format" not in args


def test_build_1c_args_format_none(tmp_path):
    ns = _namespace(tmp_path, format=None)
    args = DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8"))
    assert args == _base_args(ns)
    assert "-Format" not in args


def test_build_1c_args_plain_format(tmp_path):
    ns = _namespace(tmp_path, format="plain")
    args = DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8"))
    assert args == [*_base_args(ns), "-Format", "Plain"]


def test_build_1c_args_extension(tmp_path):
    ns = _namespace(tmp_path, extension="Test")
    assert DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8")) == [
        *_base_args(ns),
        "-Extension",
        "Test",
    ]


def test_build_1c_args_all_extensions(tmp_path):
    ns = _namespace(tmp_path, all_extensions=True)
    assert DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8")) == [
        *_base_args(ns),
        "-AllExtensions",
    ]


def test_pre_run_creates_directory(tmp_path):
    ns = _namespace(tmp_path, to=tmp_path / "nested" / "xml")
    DumpConfigAction().pre_run(ns, RunContext(tmp_path / "1cv8"))
    assert ns.to.is_dir()


def test_pre_run_warns_about_overwrite(tmp_path, caplog):
    ns = _namespace(tmp_path)
    ns.to.mkdir()
    old_file = ns.to / "Configuration.xml"
    old_file.write_text("original", encoding="utf-8")
    with caplog.at_level("WARNING"):
        DumpConfigAction().pre_run(ns, RunContext(tmp_path / "1cv8"))
    assert "перезаписаны" in caplog.text
    assert old_file.read_text(encoding="utf-8") == "original"


def test_validate_missing_to(tmp_path):
    with pytest.raises(OneCOpsError, match="--to"):
        DumpConfigAction().validate(_namespace(tmp_path, to=None))


def test_validate_destination_is_file(tmp_path):
    path = tmp_path / "file"
    path.touch()
    with pytest.raises(OneCOpsError, match="каталогом"):
        DumpConfigAction().validate(_namespace(tmp_path, to=path / "xml"))


def test_validate_destination_not_writable(tmp_path, mocker):
    mocker.patch("onec_ops.actions.dump_config.os.access", return_value=False)
    with pytest.raises(OneCOpsError, match="недоступен для записи"):
        DumpConfigAction().validate(_namespace(tmp_path))


def test_pre_run_directory_error(tmp_path, mocker):
    ns = _namespace(tmp_path)
    mocker.patch("onec_ops.actions.dump_config.Path.mkdir", side_effect=PermissionError("denied"))
    with pytest.raises(OneCOpsError, match="Не удалось подготовить"):
        DumpConfigAction().pre_run(ns, RunContext(tmp_path / "1cv8"))


PLATFORM_851 = Path("/opt/1cv8/x86_64/8.5.1.1529/1cv8")
PLATFORM_854 = Path("/opt/1cv8/x86_64/8.5.4.2072/1cv8")


@pytest.mark.parametrize(("fmt", "value"), [("hierarchical", "Hierarchical"), ("plain", "Plain")])
def test_format_value_capitalized_before_854(tmp_path, fmt, value):
    # 8.5.1 отклоняет «hierarchical» и «plain»: «Недопустимое значение формата XML выгрузки».
    ns = _namespace(tmp_path, format=fmt)
    args = DumpConfigAction().build_1c_args(ns, RunContext(PLATFORM_851))
    assert args == [*_base_args(ns), "-Format", value]


def test_hierarchical_on_854_omits_format(tmp_path, caplog):
    ns = _namespace(tmp_path, format="hierarchical")
    with caplog.at_level("INFO"):
        args = DumpConfigAction().build_1c_args(ns, RunContext(PLATFORM_854))
    assert args == _base_args(ns)
    assert "только иерархический" in caplog.text


@pytest.mark.parametrize(
    "platform",
    [
        PLATFORM_854,
        Path("/opt/1cv8/x86_64/8.5.10.1/1cv8"),
        Path("/opt/1cv8/x86_64/8.6.1.1/1cv8"),
    ],
)
def test_plain_on_854_and_newer_rejected(tmp_path, platform):
    ns = _namespace(tmp_path, format="plain")
    with pytest.raises(OneCOpsError, match="удалён в платформе 8.5.4"):
        DumpConfigAction().build_1c_args(ns, RunContext(platform))


def test_plain_on_854_rejected_before_creating_directory(tmp_path):
    ns = _namespace(tmp_path, format="plain")
    with pytest.raises(OneCOpsError, match="--platform"):
        DumpConfigAction().pre_run(ns, RunContext(PLATFORM_854))
    assert not ns.to.exists()


def test_format_passed_when_version_unknown(tmp_path):
    ns = _namespace(tmp_path, format="plain")
    args = DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8"))
    assert args[-2:] == ["-Format", "Plain"]


def test_cli_plain_on_854_does_not_start_1c(tmp_path, mocker, caplog):
    from onec_ops.cli import main

    ib = tmp_path / "ib"
    ib.mkdir()
    (ib / "1Cv8.1CD").touch()
    mocker.patch("onec_ops.cli.check_environment")
    run = mocker.patch("onec_ops.cli.run_1c")
    code = main(
        [
            "--platform",
            str(PLATFORM_854),
            "--ib",
            str(ib),
            "dump-config",
            "--to",
            str(tmp_path / "xml"),
            "--format",
            "plain",
        ]
    )
    assert code == 1
    run.assert_not_called()
    assert "удалён в платформе 8.5.4" in caplog.text
    assert not (tmp_path / "xml").exists()


# --jobs


def test_build_1c_args_jobs_on_854(tmp_path):
    ns = _namespace(tmp_path, jobs=4)
    platform = tmp_path / "8.5.4.2072" / "1cv8"
    args = DumpConfigAction().build_1c_args(ns, RunContext(platform))
    assert args[-2:] == ["-JobsCount", "4"]


def test_build_1c_args_jobs_before_854_rejected(tmp_path):
    ns = _namespace(tmp_path, jobs=4)
    platform = tmp_path / "8.5.1.1621" / "1cv8"
    with pytest.raises(OneCOpsError, match="8.5.4"):
        DumpConfigAction().build_1c_args(ns, RunContext(platform))


def test_build_1c_args_jobs_unknown_platform_passed(tmp_path):
    """Версия не видна из пути: ключ передаётся, решает сама 1С."""
    ns = _namespace(tmp_path, jobs=4)
    args = DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8"))
    assert args[-2:] == ["-JobsCount", "4"]


def test_build_1c_args_without_jobs(tmp_path):
    ns = _namespace(tmp_path)
    args = DumpConfigAction().build_1c_args(ns, RunContext(tmp_path / "1cv8"))
    assert "-JobsCount" not in args


def test_jobs_parser_requires_positive_int(tmp_path):
    parser = argparse.ArgumentParser()
    DumpConfigAction().add_arguments(parser)
    for bad in ("0", "-1", "abc"):
        with pytest.raises(SystemExit) as err:
            parser.parse_args(["--to", str(tmp_path / "xml"), "--jobs", bad])
        assert err.value.code == 2

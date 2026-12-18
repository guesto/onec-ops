"""Тесты build-cf: сборка .cf/.cfe из XML через ibcmd config import."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import pytest

from onec_ops.actions.build_cf import BuildCfAction
from onec_ops.cli import build_parser, main
from onec_ops.lib.config import ibcmd_path
from onec_ops.lib.exceptions import OneCFailed, OneCOpsError, PlatformNotFound


@pytest.fixture
def xml_dir(tmp_path):
    xml = tmp_path / "xml"
    xml.mkdir()
    (xml / "Configuration.xml").write_text("<Configuration/>", encoding="utf-8")
    return xml


def _make_platform(tmp_path, mocker, version_dir: str, with_ibcmd: bool = True):
    directory = tmp_path / version_dir
    directory.mkdir(exist_ok=True)
    platform = directory / "1cv8"
    if with_ibcmd:
        tool = ibcmd_path(platform)
        tool.touch()
        tool.chmod(0o755)
    mocker.patch("onec_ops.lib.ibcmd.resolve_platform", return_value=platform)
    return platform


@pytest.fixture
def platform_854(tmp_path, mocker):
    return _make_platform(tmp_path, mocker, "8.5.4.2072")


@pytest.fixture
def run(mocker):
    return mocker.patch("onec_ops.lib.ibcmd.subprocess.run")


def _ns(source, target, *args):
    return build_parser().parse_args(
        ["build-cf", "--from", str(source), "--to", str(target), *args]
    )


def _completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


# validate


def test_validate_missing_from(tmp_path):
    with pytest.raises(OneCOpsError, match="не существует"):
        BuildCfAction().validate(_ns(tmp_path / "none", tmp_path / "base.cf"))


def test_validate_to_must_be_file(xml_dir, tmp_path):
    with pytest.raises(OneCOpsError, match="файлом"):
        BuildCfAction().validate(_ns(xml_dir, tmp_path))


def test_validate_rejects_ib(xml_dir, tmp_path):
    ns = _ns(xml_dir, tmp_path / "base.cf")
    ns.ib = Path("base")
    with pytest.raises(OneCOpsError, match="неприменимы"):
        BuildCfAction().validate(ns)


def test_validate_warns_unknown_suffix(xml_dir, tmp_path, caplog):
    target = tmp_path / "base.dat"
    with caplog.at_level("WARNING"):
        BuildCfAction().validate(_ns(xml_dir, target))
    assert "ожидается .cf или .cfe" in caplog.text


# execute


def test_execute_runs_import(xml_dir, platform_854, run, tmp_path):
    run.return_value = _completed(stdout="[INFO] Импорт конфигурации из XML успешно завершен\n")
    target = tmp_path / "rebuilt.cf"
    ns = _ns(xml_dir, target)
    BuildCfAction().validate(ns)
    BuildCfAction().execute(ns)
    command = run.call_args.args[0]
    assert Path(command[0]).stem == "ibcmd"
    assert command[1:3] == ["config", "import"]
    assert str(xml_dir) in command
    assert f"--out={target}" in command


def test_execute_old_platform_rejected(xml_dir, tmp_path, mocker, run):
    _make_platform(tmp_path, mocker, "8.5.1.1621")
    with pytest.raises(OneCOpsError, match="8.5.4"):
        BuildCfAction().execute(_ns(xml_dir, tmp_path / "rebuilt.cf"))
    run.assert_not_called()


def test_execute_missing_ibcmd(xml_dir, tmp_path, mocker):
    _make_platform(tmp_path, mocker, "8.5.4.2072", with_ibcmd=False)
    with pytest.raises(PlatformNotFound, match="ibcmd"):
        BuildCfAction().execute(_ns(xml_dir, tmp_path / "rebuilt.cf"))


def test_execute_nonzero_passes_ibcmd_text(xml_dir, platform_854, run, tmp_path):
    run.return_value = _completed(returncode=1, stderr="Ошибка загрузки XML")
    with pytest.raises(OneCFailed, match="Ошибка загрузки XML"):
        BuildCfAction().execute(_ns(xml_dir, tmp_path / "rebuilt.cf"))


def test_dry_run_skips_subprocess(xml_dir, platform_854, run, tmp_path):
    ns = _ns(xml_dir, tmp_path / "rebuilt.cf", "--dry-run")
    BuildCfAction().validate(ns)
    BuildCfAction().execute(ns)
    run.assert_not_called()


# CLI


def test_cli_success(xml_dir, platform_854, run, tmp_path):
    run.return_value = _completed(stdout="[INFO] ок\n")
    assert main(["build-cf", "--from", str(xml_dir), "--to", str(tmp_path / "rebuilt.cf")]) == 0


def test_cli_old_platform_returns_1(xml_dir, tmp_path, mocker, run):
    _make_platform(tmp_path, mocker, "8.5.1.1621")
    assert main(["build-cf", "--from", str(xml_dir), "--to", str(tmp_path / "r.cf")]) == 1
    run.assert_not_called()


# --threads


def test_execute_threads_passed(xml_dir, platform_854, run, tmp_path):
    run.return_value = _completed(stdout="[INFO] ок\n")
    target = tmp_path / "rebuilt.cf"
    ns = _ns(xml_dir, target, "--threads", "4")
    BuildCfAction().validate(ns)
    BuildCfAction().execute(ns)
    command = run.call_args.args[0]
    assert "--threads=4" in command


def test_threads_parser_requires_positive_int(xml_dir, tmp_path):
    parser = argparse.ArgumentParser()
    BuildCfAction().add_arguments(parser)
    for bad in ("0", "-1", "abc"):
        with pytest.raises(SystemExit) as err:
            parser.parse_args(
                ["--from", str(xml_dir), "--to", str(tmp_path / "r.cf"), "--threads", bad]
            )
        assert err.value.code == 2

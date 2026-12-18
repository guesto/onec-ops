"""Тесты unpack-cf: разборка .cf/.cfe в XML через ibcmd config export."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import pytest

from onec_ops.actions.unpack_cf import UnpackCfAction
from onec_ops.cli import build_parser, main
from onec_ops.lib.config import ibcmd_path
from onec_ops.lib.exceptions import OneCFailed, OneCOpsError, PlatformNotFound


@pytest.fixture
def cf(tmp_path):
    cf = tmp_path / "base.cf"
    cf.write_bytes(b"cf")
    return cf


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


def _ns(cf, target, *args):
    return build_parser().parse_args(["unpack-cf", "--from", str(cf), "--to", str(target), *args])


def _completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


# validate


def test_validate_missing_from(tmp_path):
    with pytest.raises(OneCOpsError, match="не существует"):
        UnpackCfAction().validate(_ns(tmp_path / "none.cf", tmp_path / "xml"))


def test_validate_empty_from(cf):
    cf.write_bytes(b"")
    with pytest.raises(OneCOpsError, match="пустой"):
        UnpackCfAction().validate(_ns(cf, cf.parent / "xml"))


def test_validate_to_must_be_directory(cf, tmp_path):
    target = tmp_path / "file.txt"
    target.touch()
    with pytest.raises(OneCOpsError, match="каталогом"):
        UnpackCfAction().validate(_ns(cf, target))


def test_validate_rejects_ib(cf, tmp_path):
    ns = _ns(cf, tmp_path / "xml")
    ns.ib = Path("base")
    with pytest.raises(OneCOpsError, match="неприменимы"):
        UnpackCfAction().validate(ns)


def test_validate_warns_unknown_suffix(cf, tmp_path, caplog):
    odd = cf.with_suffix(".dat")
    odd.write_bytes(b"cf")
    with caplog.at_level("WARNING"):
        UnpackCfAction().validate(_ns(odd, tmp_path / "xml"))
    assert "ожидается .cf или .cfe" in caplog.text


# execute


def test_execute_runs_export(cf, platform_854, run, tmp_path):
    run.return_value = _completed(stdout="[INFO] Экспорт конфигурации в XML успешно завершен\n")
    target = tmp_path / "xml"
    ns = _ns(cf, target)
    UnpackCfAction().validate(ns)
    UnpackCfAction().execute(ns)
    assert target.is_dir()
    command = run.call_args.args[0]
    assert Path(command[0]).stem == "ibcmd"
    assert command[1:3] == ["config", "export"]
    assert f"--file={cf}" in command
    assert str(target) in command


def test_execute_old_platform_rejected(cf, tmp_path, mocker, run):
    _make_platform(tmp_path, mocker, "8.5.1.1621")
    with pytest.raises(OneCOpsError, match="8.5.4"):
        UnpackCfAction().execute(_ns(cf, tmp_path / "xml"))
    run.assert_not_called()


def test_execute_missing_ibcmd(cf, tmp_path, mocker):
    _make_platform(tmp_path, mocker, "8.5.4.2072", with_ibcmd=False)
    with pytest.raises(PlatformNotFound, match="ibcmd"):
        UnpackCfAction().execute(_ns(cf, tmp_path / "xml"))


def test_execute_nonzero_passes_ibcmd_text(cf, platform_854, run, tmp_path):
    run.return_value = _completed(returncode=1, stderr="Ошибка чтения файла")
    with pytest.raises(OneCFailed, match="Ошибка чтения файла"):
        UnpackCfAction().execute(_ns(cf, tmp_path / "xml"))


def test_dry_run_skips_subprocess(cf, platform_854, run, tmp_path):
    ns = _ns(cf, tmp_path / "xml", "--dry-run")
    UnpackCfAction().validate(ns)
    UnpackCfAction().execute(ns)
    run.assert_not_called()


# CLI


def test_cli_success(cf, platform_854, run, tmp_path):
    run.return_value = _completed(stdout="[INFO] ок\n")
    assert main(["unpack-cf", "--from", str(cf), "--to", str(tmp_path / "xml")]) == 0


def test_cli_old_platform_returns_1(cf, tmp_path, mocker, run):
    _make_platform(tmp_path, mocker, "8.3.27.2490")
    assert main(["unpack-cf", "--from", str(cf), "--to", str(tmp_path / "xml")]) == 1
    run.assert_not_called()


# --threads


def test_execute_threads_passed(cf, platform_854, run, tmp_path):
    run.return_value = _completed(stdout="[INFO] ок\n")
    target = tmp_path / "xml"
    ns = _ns(cf, target, "--threads", "4")
    UnpackCfAction().validate(ns)
    UnpackCfAction().execute(ns)
    command = run.call_args.args[0]
    assert "--threads=4" in command


def test_threads_parser_requires_positive_int(cf, tmp_path):
    parser = argparse.ArgumentParser()
    UnpackCfAction().add_arguments(parser)
    for bad in ("0", "-1", "abc"):
        with pytest.raises(SystemExit) as err:
            parser.parse_args(["--from", str(cf), "--to", str(tmp_path / "xml"), "--threads", bad])
        assert err.value.code == 2

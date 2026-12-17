"""Тесты checksum: контрольная сумма .cf/.cfe через ibcmd config checksum."""

from __future__ import annotations

import signal
import subprocess
from pathlib import Path

import pytest

from onec_ops.actions.checksum import ChecksumAction
from onec_ops.cli import build_parser, main
from onec_ops.lib.config import ibcmd_path
from onec_ops.lib.exceptions import OneCFailed, OneCOpsError, PlatformNotFound

HASH = "7122822ddde0a2737bd8950cdaf56a1670e11d94ad614d87e1c6af9a9599a253"


@pytest.fixture
def cf(tmp_path):
    cf = tmp_path / "base.cf"
    cf.write_bytes(b"cf")
    return cf


def _make_platform(tmp_path, mocker, version_dir: str, with_ibcmd: bool = True):
    """Фиктивная платформа: каталог версии, исполняемый ibcmd рядом с 1cv8."""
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


def _ns(cf, *args):
    return build_parser().parse_args(["checksum", "--file", str(cf), *args])


def _completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess([], returncode, stdout, stderr)


# validate


def test_validate_missing_file(tmp_path):
    with pytest.raises(OneCOpsError, match="не существует"):
        ChecksumAction().validate(_ns(tmp_path / "none.cf"))


def test_validate_empty_file(cf):
    cf.write_bytes(b"")
    with pytest.raises(OneCOpsError, match="пустой"):
        ChecksumAction().validate(_ns(cf))


def test_validate_rejects_ib(cf):
    ns = _ns(cf)
    ns.ib = Path("base")
    with pytest.raises(OneCOpsError, match="неприменимы"):
        ChecksumAction().validate(ns)


def test_validate_rejects_os_auth(cf):
    ns = _ns(cf)
    ns.os_auth = True
    with pytest.raises(OneCOpsError, match="неприменимы"):
        ChecksumAction().validate(ns)


def test_validate_warns_unknown_suffix(cf, caplog):
    epf = cf.with_suffix(".epf")
    epf.write_bytes(b"epf")
    with caplog.at_level("WARNING"):
        ChecksumAction().validate(_ns(epf))
    assert "ожидается .cf или .cfe" in caplog.text


# execute


def test_execute_prints_hash(cf, platform_854, run, capsys):
    run.return_value = _completed(stdout=f"{HASH}\n")
    action = ChecksumAction()
    ns = _ns(cf)
    action.validate(ns)
    action.execute(ns)
    assert capsys.readouterr().out == f"{HASH}\n"
    command = run.call_args.args[0]
    assert Path(command[0]).stem == "ibcmd"
    assert command[1:] == ["config", "checksum", str(cf)]


def test_execute_finds_hash_among_noise(cf, platform_854, run, capsys):
    run.return_value = _completed(stdout=f"Информация о файле\n  {HASH}  \n")
    ChecksumAction().execute(_ns(cf))
    assert capsys.readouterr().out == f"{HASH}\n"


def test_execute_old_platform_rejected(cf, tmp_path, mocker, run):
    _make_platform(tmp_path, mocker, "8.5.1.1621")
    with pytest.raises(OneCOpsError, match="8.5.4"):
        ChecksumAction().execute(_ns(cf))
    run.assert_not_called()


def test_execute_unknown_version_runs(cf, tmp_path, mocker, run, capsys):
    """Путь без каталога версии: решает сам ibcmd, запуск не блокируем."""
    platform = tmp_path / "1cv8"
    tool = ibcmd_path(platform)
    tool.touch()
    tool.chmod(0o755)
    mocker.patch("onec_ops.lib.ibcmd.resolve_platform", return_value=platform)
    run.return_value = _completed(stdout=HASH)
    ChecksumAction().execute(_ns(cf))
    assert capsys.readouterr().out.strip() == HASH


def test_execute_missing_ibcmd(cf, tmp_path, mocker):
    _make_platform(tmp_path, mocker, "8.5.4.2072", with_ibcmd=False)
    with pytest.raises(PlatformNotFound, match="ibcmd"):
        ChecksumAction().execute(_ns(cf))


def test_execute_nonzero_passes_ibcmd_text(cf, platform_854, run):
    run.return_value = _completed(returncode=2, stderr="Указана неполная команда")
    with pytest.raises(OneCFailed, match="неполная команда"):
        ChecksumAction().execute(_ns(cf))


def test_execute_crash_hint_for_signal(cf, platform_854, run):
    run.return_value = _completed(returncode=-signal.SIGSEGV)
    with pytest.raises(OneCFailed, match=r"SIGSEGV.*\.epf/\.erf"):
        ChecksumAction().execute(_ns(cf))


def test_execute_timeout(cf, platform_854, run):
    run.side_effect = subprocess.TimeoutExpired(["ibcmd"], 600)
    with pytest.raises(OneCFailed, match="не завершился за 600 секунд"):
        ChecksumAction().execute(_ns(cf))


def test_execute_no_hash_in_output(cf, platform_854, run):
    run.return_value = _completed(stdout="что-то другое\n")
    with pytest.raises(OneCOpsError, match="не вернул контрольную сумму"):
        ChecksumAction().execute(_ns(cf))


def test_dry_run_skips_subprocess(cf, platform_854, run, capsys):
    ns = _ns(cf, "--dry-run")
    ChecksumAction().validate(ns)
    ChecksumAction().execute(ns)
    run.assert_not_called()
    assert capsys.readouterr().out == ""


# CLI


def test_cli_success(cf, platform_854, run, capsys):
    run.return_value = _completed(stdout=f"{HASH}\n")
    assert main(["checksum", "--file", str(cf)]) == 0
    assert capsys.readouterr().out == f"{HASH}\n"


def test_cli_old_platform_returns_1(cf, tmp_path, mocker, run):
    _make_platform(tmp_path, mocker, "8.3.27.2490")
    assert main(["checksum", "--file", str(cf)]) == 1
    run.assert_not_called()


def test_cli_ib_rejected(cf, platform_854, run):
    assert main(["checksum", "--file", str(cf), "--ib", "base"]) == 1
    run.assert_not_called()

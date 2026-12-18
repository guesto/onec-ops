"""Тесты clean-cache: очистка пользовательского кэша клиента 1С."""

from __future__ import annotations

from pathlib import Path

import pytest

from onec_ops.actions.clean_cache import CleanCacheAction
from onec_ops.cli import build_parser, main
from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.user_cache import cache_dirs, find_base_guid, registered_bases

GUID1 = "11111111-1111-1111-1111-111111111111"
GUID2 = "22222222-2222-2222-2222-222222222222"

IBASES = f"""[base1c/test]
Connect=File="/bases/test";
ID={GUID1}
OrderInList=16384

[erp]
Connect=Srv="srv1c";Ref="erp";
ID={GUID2}
OrderInList=16385
"""


@pytest.fixture
def profile(tmp_path, monkeypatch):
    """Фиктивный профиль: корень кэша с GUID-каталогами и ibases.v8i."""
    root = tmp_path / "cache-root"
    root.mkdir()
    (root / GUID1).mkdir()
    (root / GUID2).mkdir()
    (root / "conf").mkdir()
    (root / "standalone-server").mkdir()
    (root / "not-a-guid").mkdir()
    (root / "1cv8cmn.pfl").write_bytes(b"pfl")
    bases = tmp_path / "ibases.v8i"
    bases.write_text(IBASES, encoding="utf-8")
    monkeypatch.setattr("onec_ops.actions.clean_cache.cache_root", lambda: root)
    monkeypatch.setattr("onec_ops.actions.clean_cache.ibases_path", lambda: bases)
    monkeypatch.setattr("onec_ops.actions.clean_cache.running_1c_processes", list)
    return root


def _ns(*args):
    return build_parser().parse_args(["clean-cache", *args])


def _leftovers(root: Path) -> set[str]:
    return {path.name for path in root.iterdir()}


# ibases.v8i


def test_registered_bases_parses_file_and_server(tmp_path):
    bases = tmp_path / "ibases.v8i"
    bases.write_text(IBASES, encoding="utf-8")
    parsed = registered_bases(bases)
    assert [base.name for base in parsed] == ["base1c/test", "erp"]
    assert parsed[0].guid == GUID1
    assert parsed[1].guid == GUID2
    assert 'Ref="erp"' in parsed[1].connect


def test_registered_bases_missing_file(tmp_path):
    assert registered_bases(tmp_path / "none.v8i") == []


def test_find_base_guid_by_file_path(tmp_path):
    bases = tmp_path / "ibases.v8i"
    bases.write_text(IBASES, encoding="utf-8")
    assert find_base_guid(Path("/bases/test"), bases) == GUID1
    assert find_base_guid(Path("/bases/other"), bases) is None


def test_find_base_guid_by_server(tmp_path):
    bases = tmp_path / "ibases.v8i"
    bases.write_text(IBASES, encoding="utf-8")
    ns = _ns("--ib", "srv1c/erp")
    assert find_base_guid(ns.ib, bases) == GUID2
    ns = _ns("--ib", 'Srvr="srv1c";Ref="erp";')
    assert find_base_guid(ns.ib, bases) == GUID2


def test_cache_dirs_only_guid(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / GUID1).mkdir()
    (root / "conf").mkdir()
    (root / "not-a-guid").mkdir()
    assert [path.name for path in cache_dirs(root)] == [GUID1]
    assert cache_dirs(tmp_path / "missing") == []


# execute


def test_clean_all_removes_only_guid_dirs(profile):
    action = CleanCacheAction()
    ns = _ns("--yes")
    action.validate(ns)
    action.execute(ns)
    assert _leftovers(profile) == {"conf", "standalone-server", "not-a-guid", "1cv8cmn.pfl"}


def test_clean_single_file_ib(profile):
    ns = _ns("--ib", "/bases/test", "--yes")
    CleanCacheAction().execute(ns)
    assert _leftovers(profile) == {
        "conf",
        "standalone-server",
        "not-a-guid",
        "1cv8cmn.pfl",
        GUID2,
    }


def test_clean_single_server_ib(profile):
    ns = _ns("--ib", "srv1c/erp", "--yes")
    CleanCacheAction().execute(ns)
    assert _leftovers(profile) == {
        "conf",
        "standalone-server",
        "not-a-guid",
        "1cv8cmn.pfl",
        GUID1,
    }


def test_unknown_ib_errors_with_registered_names(profile):
    with pytest.raises(OneCOpsError, match="не найдена в списке баз.*base1c/test, erp"):
        CleanCacheAction().execute(_ns("--ib", "/unknown", "--yes"))


def test_running_processes_refused(profile, monkeypatch):
    monkeypatch.setattr("onec_ops.actions.clean_cache.running_1c_processes", lambda: ["1cv8"])
    with pytest.raises(OneCOpsError, match="Запущены процессы 1С: 1cv8"):
        CleanCacheAction().execute(_ns("--yes"))
    assert (profile / GUID1).is_dir()


def test_running_processes_force_ignores(profile, monkeypatch):
    monkeypatch.setattr("onec_ops.actions.clean_cache.running_1c_processes", lambda: ["1cv8"])
    CleanCacheAction().execute(_ns("--force", "--yes"))
    assert not (profile / GUID1).is_dir()


def test_dry_run_lists_and_keeps(profile, capsys):
    ns = _ns("--dry-run")
    CleanCacheAction().execute(ns)
    out = capsys.readouterr().out
    assert str(profile / GUID1) in out
    assert (profile / GUID1).is_dir()
    assert (profile / GUID2).is_dir()


def test_no_yes_in_non_tty_refused(profile):
    with pytest.raises(OneCOpsError, match="интерактивного подтверждения"):
        CleanCacheAction().execute(_ns())


def test_auth_flags_rejected(profile):
    ns = _ns("--yes")
    ns.ib_user = "user"
    with pytest.raises(OneCOpsError, match="неприменимы"):
        CleanCacheAction().validate(ns)


def test_nothing_to_clean_empty_root(tmp_path, monkeypatch, caplog):
    root = tmp_path / "empty"
    root.mkdir()
    monkeypatch.setattr("onec_ops.actions.clean_cache.cache_root", lambda: root)
    with caplog.at_level("INFO"):
        CleanCacheAction().execute(_ns("--yes"))
    assert "не найдены" in caplog.text


def test_missing_cache_dir_for_known_base(profile):
    (profile / GUID2).rmdir()
    ns = _ns("--ib", "srv1c/erp", "--yes")
    CleanCacheAction().execute(ns)  # кэш этой базы уже отсутствует — не ошибка
    assert (profile / GUID1).is_dir()


# CLI


def test_cli_dry_run(profile, capsys):
    assert main(["clean-cache", "--dry-run"]) == 0
    assert (profile / GUID1).is_dir()


def test_cli_unknown_ib_returns_1(profile):
    assert main(["clean-cache", "--ib", "/unknown", "--yes"]) == 1


def test_cli_success(profile):
    assert main(["clean-cache", "--yes"]) == 0
    assert not (profile / GUID1).is_dir()

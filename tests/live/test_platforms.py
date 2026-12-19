"""Пакетные команды onec-ops на настоящей платформе: шаг за шагом.

Тесты идут по порядку и делят состояние через ``ws``: база из первого шага
нужна следующим. Если шаг не прошёл, зависящие от него пропускаются.
"""

from __future__ import annotations

import os
import re
import sys

import pytest

from onec_ops.lib.xml_format import read_format_version

from .conftest import ENV_EPF_EXPECT, ENV_EXTENSION, Workspace, asset

LINUX = sys.platform.startswith("linux")
EXTENSION = os.environ.get(ENV_EXTENSION, "OnecOpsExtention")
EPF_EXPECT = os.environ.get(ENV_EPF_EXPECT, "onec-ops OK тест")


def ok(ws: Workspace, step: str, *args: str) -> None:
    result = ws.run(step, *args)
    assert result.returncode == 0, result.explain()
    ws.done.add(step)
    return result


# --- База -------------------------------------------------------------------


def test_create_ib(ws):
    ok(ws, "create_ib", "create-ib", "--type", "file", "--path", str(ws.ib))
    assert (ws.ib / "1Cv8.1CD").is_file()
    ok(ws, "create_ib2", "create-ib", "--type", "file", "--path", str(ws.ib2))


def test_create_ib_path_with_space(ws):
    path = ws.root / "ib с пробелом"
    ok(ws, "create_ib_space", "create-ib", "--type", "file", "--path", str(path))
    assert (path / "1Cv8.1CD").is_file()


def test_create_ib_force(ws):
    ws.require("create_ib2")
    ok(
        ws,
        "create_ib_force",
        "create-ib",
        "--type",
        "file",
        "--path",
        str(ws.ib2),
        "--force",
        "--yes",
    )


def test_dry_run(ws):
    """1С не запускается: каталог создаётся (так задокументировано), XML в нём нет."""
    ws.require("create_ib")
    target = ws.root / "dry"
    ok(ws, "dry_run", "--dry-run", "--ib", str(ws.ib), "dump-config", "--to", str(target))
    assert not (target / "Configuration.xml").exists()


# --- Конфигурация -------------------------------------------------------------


def test_load_base_cf(ws, assets):
    """Тестовая конфигурация с общим модулем: без неё шаги идут на пустой."""
    ws.require("create_ib")
    cf = asset(assets, "base.cf")
    ok(ws, "load_base_cf", "load-cf", "--ib", str(ws.ib), "--from", str(cf), "--update-db-cfg")


def test_dump_config(ws):
    ws.require("create_ib")
    xml = ws.root / "xml"
    ok(ws, "dump_config", "dump-config", "--ib", str(ws.ib), "--to", str(xml))
    configuration = xml / "Configuration.xml"
    assert configuration.is_file()
    if "load_base_cf" in ws.done:
        assert (xml / "CommonModules" / "test.xml").is_file(), "нет общего модуля из base.cf"
    version = read_format_version(configuration)
    (ws.root / "format.txt").write_text(".".join(map(str, version or ())), encoding="utf-8")


def test_dump_config_plain(ws):
    ws.require("create_ib")
    result = ws.run(
        "dump_config_plain",
        "dump-config",
        "--ib",
        str(ws.ib),
        "--to",
        str(ws.root / "xml-plain"),
        "--format",
        "plain",
    )
    if ws.version[:3] >= (8, 5, 4):
        assert result.returncode == 1, result.explain()
        assert "plain" in result.output, result.explain()
    else:
        assert result.returncode == 0, result.explain()


def test_dump_config_jobs(ws):
    """-JobsCount без -Server: 8.5.4+ выгружает многопоточно, старше — отказ."""
    ws.require("create_ib")
    result = ws.run(
        "dump_config_jobs",
        "dump-config",
        "--ib",
        str(ws.ib),
        "--to",
        str(ws.root / "xml-jobs"),
        "--jobs",
        "2",
    )
    if ws.version[:3] >= (8, 5, 4):
        assert result.returncode == 0, result.explain()
        assert (ws.root / "xml-jobs" / "Configuration.xml").is_file()
        ws.done.add("dump_config_jobs")
    else:
        assert result.returncode == 1, result.explain()
        assert "JobsCount" in result.output, result.explain()


def test_load_config(ws):
    ws.require("dump_config")
    ok(
        ws,
        "load_config",
        "load-config",
        "--ib",
        str(ws.ib),
        "--from",
        str(ws.root / "xml"),
        "--update-db-cfg",
    )


def test_check_modules(ws):
    ws.require("create_ib")
    ok(ws, "check_modules", "check-modules", "--ib", str(ws.ib))


def test_check_config(ws):
    ws.require("create_ib")
    ok(ws, "check_config", "check-config", "--ib", str(ws.ib))


def test_update_db(ws):
    ws.require("create_ib")
    ok(ws, "update_db", "update-db", "--ib", str(ws.ib))


def test_dump_cf(ws):
    ws.require("create_ib")
    ok(ws, "dump_cf", "dump-cf", "--ib", str(ws.ib), "--to", str(ws.root / "base.cf"))
    assert (ws.root / "base.cf").is_file()


def test_load_cf(ws):
    ws.require("dump_cf")
    result = ws.run(
        "load_cf",
        "load-cf",
        "--ib",
        str(ws.ib),
        "--from",
        str(ws.root / "base.cf"),
        "--update-db-cfg",
    )
    if result.returncode != 0 and LINUX and ws.version[:4] == (8, 5, 4, 2072):
        pytest.xfail("известная ошибка 8.5.4.2072 под Linux: SIGSEGV на .cf из 8.5.4")
    assert result.returncode == 0, result.explain()
    ws.done.add("load_cf")


def test_checksum(ws, assets):
    """ibcmd config checksum: 8.5.4+ считает .cf/.cfe, старше — отказ до запуска."""
    cf = asset(assets, "base.cf")
    result = ws.run("checksum", "checksum", "--file", str(cf))
    if ws.version[:3] >= (8, 5, 4):
        assert result.returncode == 0, result.explain()
        hashes = [
            line.strip()
            for line in result.stdout.splitlines()
            if re.fullmatch(r"[0-9a-fA-F]{64}", line.strip())
        ]
        assert hashes, f"в выводе нет контрольной суммы: {result.stdout!r}"
        ws.done.add("checksum")
        ok(ws, "checksum_cfe", "checksum", "--file", str(asset(assets, "test.cfe")))
    else:
        assert result.returncode == 1, result.explain()
        assert "8.5.4" in result.output, result.explain()


def test_convert_cf(ws, assets):
    """ibcmd без базы: .cf → XML (unpack-cf) → .cf (build-cf) → checksum."""
    cf = asset(assets, "base.cf")
    xml = ws.root / "cf-xml"
    result = ws.run("unpack_cf", "unpack-cf", "--from", str(cf), "--to", str(xml))
    if ws.version[:3] >= (8, 5, 4):
        assert result.returncode == 0, result.explain()
        assert (xml / "Configuration.xml").is_file()
        ws.done.add("unpack_cf")
        rebuilt = ws.root / "rebuilt.cf"
        ok(ws, "build_cf", "build-cf", "--from", str(xml), "--to", str(rebuilt))
        ok(ws, "rebuilt_checksum", "checksum", "--file", str(rebuilt))
    else:
        assert result.returncode == 1, result.explain()
        assert "8.5.4" in result.output, result.explain()


def test_clean_cache(ws):
    """Чистка пользовательского кэша клиента: dry-run и отказ для неизвестной базы."""
    result = ws.run("clean_cache", "clean-cache", "--dry-run")
    assert result.returncode == 0, result.explain()
    ws.done.add("clean_cache")
    result = ws.run(
        "clean_cache_unknown",
        "clean-cache",
        "--ib",
        str(ws.root / "no-such-ib"),
        "--yes",
    )
    assert result.returncode == 1, result.explain()
    assert "не найдена в списке баз" in result.output, result.explain()


# --- Бэкап ----------------------------------------------------------------------


def test_dump_dt(ws):
    ws.require("create_ib")
    ok(ws, "dump_dt", "dump-dt", "--ib", str(ws.ib), "--to", str(ws.root / "base.dt"))
    assert (ws.root / "base.dt").is_file()


def test_restore_dt(ws):
    ws.require("dump_dt")
    ok(
        ws,
        "restore_dt",
        "restore-dt",
        "--ib",
        str(ws.ib),
        "--from",
        str(ws.root / "base.dt"),
        "--force",
        "--yes",
    )


def test_restore_dt_other_ib(ws):
    ws.require("dump_dt", "create_ib2")
    ok(
        ws,
        "restore_dt_ib2",
        "restore-dt",
        "--ib",
        str(ws.ib2),
        "--from",
        str(ws.root / "base.dt"),
        "--force",
        "--yes",
    )


# --- Расширения (нужен test.cfe) ---------------------------------------------------


def test_extension_load_cfe(ws, assets):
    ws.require("create_ib")
    cfe = asset(assets, "test.cfe")
    ok(
        ws,
        "ext_load_cf",
        "load-cf",
        "--ib",
        str(ws.ib),
        "--from",
        str(cfe),
        "--extension",
        EXTENSION,
        "--update-db-cfg",
    )


def test_extension_list(ws):
    ws.require("ext_load_cf")
    result = ok(ws, "ext_list", "list-extensions", "--ib", str(ws.ib))
    assert EXTENSION in result.stdout, result.explain()


def test_extension_check(ws):
    ws.require("ext_load_cf")
    ok(ws, "ext_check", "check-extension", "--ib", str(ws.ib), "--extension", EXTENSION)


def test_extension_xml_round_trip(ws):
    ws.require("ext_load_cf")
    xml = ws.root / "ext-xml"
    ok(
        ws,
        "ext_dump_config",
        "dump-config",
        "--ib",
        str(ws.ib),
        "--to",
        str(xml),
        "--extension",
        EXTENSION,
    )
    ok(
        ws,
        "ext_load_config",
        "load-config",
        "--ib",
        str(ws.ib),
        "--from",
        str(xml),
        "--extension",
        EXTENSION,
    )


def test_extension_dump_cfe(ws):
    ws.require("ext_load_cf")
    target = ws.root / "dumped.cfe"
    ok(
        ws,
        "ext_dump_cf",
        "dump-cf",
        "--ib",
        str(ws.ib),
        "--to",
        str(target),
        "--extension",
        EXTENSION,
    )
    assert target.is_file()


def test_extension_update_db(ws):
    ws.require("ext_load_cf")
    ok(ws, "ext_update_db", "update-db", "--ib", str(ws.ib), "--extension", EXTENSION)


@pytest.mark.parametrize("update_db", [False, True], ids=["load", "load+update"])
def test_extension_wrong_name(ws, assets, update_db):
    """1С не всегда ставит расширение под именем из --extension (с /UpdateDBCfg
    на непустой конфигурации берёт имя из .cfe). onec-ops не должен молча
    сообщать об успехе, если расширения с таким именем в базе нет."""
    ws.require("load_base_cf")
    cfe = asset(assets, "test.cfe")
    suffix = "upd" if update_db else "load"
    ib = ws.root / f"ib-wrong-name-{suffix}"
    ok(ws, f"ext_wrong_name_ib_{suffix}", "create-ib", "--type", "file", "--path", str(ib))
    ok(
        ws,
        f"ext_wrong_name_base_{suffix}",
        "load-cf",
        "--ib",
        str(ib),
        "--from",
        str(assets / "base.cf"),
        "--update-db-cfg",
    )
    args = ["load-cf", "--ib", str(ib), "--from", str(cfe), "--extension", "НеТоИмя"]
    result = ws.run(f"ext_wrong_name_{suffix}", *args, *(["--update-db-cfg"] if update_db else []))
    listed = ws.run(
        f"ext_wrong_name_list_{suffix}", "list-extensions", "--ib", str(ib)
    ).stdout.split()
    if result.returncode == 0:
        assert "НеТоИмя" in listed, result.explain()
    else:
        assert "НеТоИмя" not in listed, result.explain()
        assert "в базе нет" in result.output, result.explain()


def test_extension_delete(ws):
    ws.require("ext_load_cf")
    ok(ws, "ext_delete", "delete-extension", "--ib", str(ws.ib), "--extension", EXTENSION, "--yes")
    result = ok(ws, "ext_list_after", "list-extensions", "--ib", str(ws.ib))
    assert EXTENSION not in result.stdout, result.explain()


# --- Внешние обработки (нужен check.epf) -------------------------------------------


def test_epf_dump(ws, assets):
    ws.require("create_ib")
    epf = asset(assets, "check.epf")
    ok(
        ws,
        "epf_dump",
        "dump-epf",
        "--ib",
        str(ws.ib),
        "--epf",
        str(epf),
        "--to",
        str(ws.root / "epf-xml"),
    )


def test_epf_load(ws, assets):
    ws.require("epf_dump")
    asset(assets, "check.epf")
    # Корневой файл назван по имени объекта обработки, а не по имени .epf.
    roots = sorted((ws.root / "epf-xml").glob("*.xml"))
    assert len(roots) == 1, f"ожидался один корневой XML, найдено: {roots}"
    root = roots[0]
    target = ws.root / "rebuilt.epf"
    ok(ws, "epf_load", "load-epf", "--ib", str(ws.ib), "--root", str(root), "--epf", str(target))
    assert target.is_file()


def _run_epf(ws: Workspace, step: str, epf) -> None:
    result = ws.run(step, "run-epf", "--ib", str(ws.ib), "--epf", str(epf), "--param", "тест")
    if result.returncode == 1 and "DisableUnsafeActionProtection" in result.output:
        pytest.skip(
            "защита от опасных действий не отключена для тестовых баз; "
            "см. tests/live/README.md («run-epf»)"
        )
    assert result.returncode == 0, result.explain()
    assert EPF_EXPECT in result.stdout, result.explain()
    ws.done.add(step)


def test_run_epf(ws, assets):
    ws.require("create_ib")
    _run_epf(ws, "run_epf", asset(assets, "check.epf"))


def test_run_epf_rebuilt(ws):
    ws.require("epf_load", "run_epf")
    _run_epf(ws, "run_epf_rebuilt", ws.root / "rebuilt.epf")


# --- Файловое хранилище ----------------------------------------------------------


def test_repo_create(ws):
    ws.require("create_ib")
    ok(
        ws,
        "repo_create",
        "repo-create",
        "--ib",
        str(ws.ib),
        "--storage",
        str(ws.root / "repo"),
        "--user",
        "admin",
    )


def test_repo_add_user(ws):
    ws.require("repo_create")
    ok(
        ws,
        "repo_add_user",
        "repo-add-user",
        "--ib",
        str(ws.ib),
        "--storage",
        str(ws.root / "repo"),
        "--storage-user",
        "admin",
        "--user",
        "dev",
        "--rights",
        "ReadOnly",
    )


def test_repo_bind(ws):
    ws.require("repo_add_user", "create_ib2")
    ok(
        ws,
        "repo_bind",
        "repo-bind",
        "--ib",
        str(ws.ib2),
        "--storage",
        str(ws.root / "repo"),
        "--storage-user",
        "dev",
        "--force",
    )


def test_repo_update(ws):
    ws.require("repo_bind")
    ok(
        ws,
        "repo_update",
        "repo-update",
        "--ib",
        str(ws.ib2),
        "--storage",
        str(ws.root / "repo"),
        "--storage-user",
        "dev",
    )


def test_repo_unbind_and_delete(ws):
    ws.require("repo_create")
    if "repo_bind" in ws.done:
        ok(
            ws,
            "repo_unbind_ib2",
            "repo-unbind",
            "--ib",
            str(ws.ib2),
            "--storage-user",
            "dev",
            "--force",
        )
    ok(ws, "repo_unbind", "repo-unbind", "--ib", str(ws.ib), "--storage-user", "admin", "--force")
    ok(ws, "repo_delete", "repo-delete", "--storage", str(ws.root / "repo"), "--yes")
    assert not (ws.root / "repo").exists()

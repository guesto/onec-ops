"""Тесты клиент-серверных ИБ: разбор --ib, /S, create-ib --type server."""

from __future__ import annotations

import argparse
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import pytest

from onec_ops.actions import get_actions
from onec_ops.actions.base import Action
from onec_ops.actions.create_ib_file import CreateIbFileAction
from onec_ops.actions.dump_config import DumpConfigAction
from onec_ops.cli import _resolve_ib_auth, build_parser, main
from onec_ops.lib.eventlog import read_errors
from onec_ops.lib.exceptions import OneCFailed, OneCOpsError
from onec_ops.lib.infobase import (
    ServerInfobase,
    ib_arg,
    ib_args,
    is_server_ib,
    parse_connection_string,
)
from onec_ops.lib.runner import OneCCompletedProcess, RawArg, RunContext, _mask_passwords
from onec_ops.lib.unsafe_protection import connection_string, disabled_by, suggested_line

from .test_ib_auth import ACTION_ARGS, IB_ACTIONS

SERVER_IB = ServerInfobase("localhost", "onec_srv")


@pytest.fixture(autouse=True)
def _clear_db_environment(monkeypatch):
    monkeypatch.delenv("ONEC_OPS_DB_PASSWORD", raising=False)
    monkeypatch.delenv("ONEC_OPS_CLUSTER_PASSWORD", raising=False)


@pytest.fixture
def ctx(tmp_path):
    return RunContext(tmp_path / "1cv8")


# --- Разбор --ib ---------------------------------------------------------------


@pytest.mark.parametrize(
    "value, expected",
    [
        ("localhost/onec_srv", SERVER_IB),
        ("srv1c:1541/base", ServerInfobase("srv1c:1541", "base")),
        ("Srvr=localhost;Ref=onec_srv;", SERVER_IB),
        ('Srvr="localhost";Ref="onec_srv";', SERVER_IB),
        ("  srvr = localhost ; REF = onec_srv", SERVER_IB),
        ('Srvr="a,b";Ref="x";', ServerInfobase("a,b", "x")),
    ],
)
def test_server_forms(value, expected):
    assert ib_arg(value) == expected


@pytest.mark.parametrize(
    "value",
    ["/opt/ib", "ib", "./a/b", "~/a", "a/b/c", "C:/ib", "a\\b"],
)
def test_file_forms(value):
    assert ib_arg(value) == Path(value)


def test_file_connection_string():
    assert ib_arg('File="/opt/my ib";') == Path("/opt/my ib")


def test_existing_relative_directory_is_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "bases" / "test").mkdir(parents=True)
    assert ib_arg("bases/test") == Path("bases/test")


@pytest.mark.parametrize(
    "value, message",
    [
        ("Srvr=localhost;", "имя ИБ"),
        ("Ref=x;", "сервер 1С"),
        ("Usr=admin;", "File=… или Srvr="),
        ("=x;", "Не удалось разобрать"),
    ],
)
def test_bad_connection_strings(value, message):
    with pytest.raises(OneCOpsError, match=message):
        ib_arg(value)


def test_parse_connection_string_unquotes_doubled_quotes():
    assert parse_connection_string('Ref="a""b";X=1') == {"ref": 'a"b', "x": "1"}


def test_server_part_with_quote_rejected():
    with pytest.raises(OneCOpsError, match="двойную кавычку"):
        ib_arg('Srvr="a""b";Ref=x;')


def test_cli_reports_bad_ib_as_usage_error(capsys):
    with pytest.raises(SystemExit) as error:
        build_parser().parse_args(["--ib", "Usr=x;", "dump-cf", "--to", "a.cf"])
    assert error.value.code == 2
    assert "Srvr=" in capsys.readouterr().err


def test_ib_args():
    assert ib_args(SERVER_IB) == ["/S", "localhost/onec_srv"]
    assert ib_args(Path("/ib")) == ["/F", str(Path("/ib"))]
    assert is_server_ib(SERVER_IB) and not is_server_ib(Path("/ib"))


# --- Действия с серверной ИБ ---------------------------------------------------


@pytest.mark.parametrize("name", sorted(ACTION_ARGS))
def test_every_ib_action_uses_s_for_server(name, ctx):
    argv = ["--ib", "localhost/onec_srv", "--ib-user", "admin", "--ib-password", "pw"]
    ns = build_parser().parse_args([*argv, name, *ACTION_ARGS[name]])
    action = IB_ACTIONS[name]
    _resolve_ib_auth(ns, action)
    action.resolve_paths(ns)
    assert ns.ib == SERVER_IB
    args = action.command_args(ns, ctx)
    assert "/F" not in args
    index = args.index("/S")
    assert args[index : index + 6] == ["/S", "localhost/onec_srv", "/N", "admin", "/P", "pw"]


def test_validate_skips_1cd_check_for_server():
    Action.validate(DumpConfigAction(), argparse.Namespace(ib=SERVER_IB))


def test_missing_file_ib_message_shows_input_and_hint(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ns = build_parser().parse_args(["--ib", "a/b/c", "dump-config", "--to", "xml"])
    action = DumpConfigAction()
    action.resolve_paths(ns)
    with pytest.raises(OneCOpsError) as error:
        action.validate(ns)
    message = str(error.value)
    expected = f"Файловая ИБ --ib не найдена: нет файла 1Cv8.1CD в {Path('a/b/c')} (каталог "
    assert message.startswith(expected)
    assert "Srvr=…;Ref=…;" in message


def test_dry_run_dump_config_server(tmp_path, caplog, mocker):
    platform = tmp_path / "1cv8"
    platform.touch(mode=0o755)
    mocker.patch("onec_ops.cli.check_environment")
    with caplog.at_level("INFO"):
        code = main(
            [
                "--dry-run",
                "--platform",
                str(platform),
                "--ib",
                "Srvr=localhost;Ref=onec_srv;",
                "dump-config",
                "--to",
                str(tmp_path / "xml"),
            ]
        )
    assert code == 0
    assert "'/S', 'localhost/onec_srv'" in caplog.text


def test_unsafe_protection_for_server(tmp_path):
    assert connection_string(SERVER_IB) == 'Srvr="localhost";Ref="onec_srv";'
    line = suggested_line(SERVER_IB)
    assert line == "DisableUnsafeActionProtection=.*Ref=.onec_srv\\W.*"
    conf = tmp_path / "conf" / "conf.cfg"
    conf.parent.mkdir()
    conf.write_text(line + "\n", encoding="utf-8")
    platform = tmp_path / "1cv8"
    assert disabled_by(SERVER_IB, platform) == conf
    assert disabled_by(ServerInfobase("localhost", "onec_srv2"), platform) is None


def test_eventlog_not_read_for_server():
    assert read_errors(SERVER_IB, datetime.now(UTC)) == []


# --- create-ib --type server ---------------------------------------------------


def _server_ns(**values):
    argv = ["create-ib", "--type", "server", "--server", "localhost", "--ref", "test_srv"]
    for key, value in values.items():
        option = "--" + key.replace("_", "-")
        argv += [option] if value is True else [option, value]
    return build_parser().parse_args(argv)


def test_create_server_ib_args(ctx):
    ns = _server_ns(db_server="localhost", db_user="postgres", db_password="secret", create_db=True)
    action = CreateIbFileAction()
    action.validate(ns)
    args = action.build_1c_args(ns, ctx)
    assert args == [
        "CREATEINFOBASE",
        (
            'Srvr="localhost";Ref="test_srv";DBMS="PostgreSQL";DBSrvr="localhost";'
            'DB="test_srv";DBUID="postgres";DBPwd="secret";CrSQLDB="Y";'
        ),
        "/DisableStartupMessages",
    ]
    assert isinstance(args[1], RawArg)


def test_create_server_ib_all_options(ctx, monkeypatch):
    monkeypatch.setenv("ONEC_OPS_DB_PASSWORD", "env-db")
    monkeypatch.setenv("ONEC_OPS_CLUSTER_PASSWORD", "env-cl")
    ns = _server_ns(
        dbms="MSSQLServer",
        db_server="sql01",
        db_name="other",
        db_user="sa",
        deny_scheduled_jobs=True,
        cluster_user="admin",
    )
    action = CreateIbFileAction()
    action.validate(ns)
    assert action.build_1c_args(ns, ctx)[1] == (
        'Srvr="localhost";Ref="test_srv";DBMS="MSSQLServer";DBSrvr="sql01";DB="other";'
        'DBUID="sa";DBPwd="env-db";SchJobDn="Y";SUsr="admin";SPwd="env-cl";'
    )


@pytest.mark.parametrize(
    "argv, message",
    [
        (["--server", "localhost"], "--server и --ref"),
        (["--ref", "x"], "--server и --ref"),
        (["--server", "localhost", "--ref", "x"], "--db-server"),
        (["--server", "h", "--ref", "x", "--db-server", "d", "--db-password", "p"], "--db-user"),
        (
            ["--server", "h", "--ref", "x", "--db-server", "d", "--cluster-password", "p"],
            "--cluster-user",
        ),
        (
            ["--server", "h", "--ref", "x", "--db-server", "d", "--db-user", 'a"b'],
            "двойную кавычку",
        ),
        (["--server", "h", "--ref", "x", "--db-server", "d", "--force"], "--force"),
        (["--server", "h", "--ref", "x", "--db-server", "d", "--path", "/ib"], "--path"),
    ],
)
def test_create_server_ib_validation(argv, message):
    ns = build_parser().parse_args(["create-ib", "--type", "server", *argv])
    with pytest.raises(OneCOpsError, match=message):
        CreateIbFileAction().validate(ns)


def _completed(out_text: str) -> OneCCompletedProcess:
    result = OneCCompletedProcess(["1cv8"], 0, "", "")
    result.out_text = out_text
    return result


def test_create_file_ib_requires_path():
    ns = build_parser().parse_args(["create-ib", "--type", "file"])
    with pytest.raises(OneCOpsError, match="--path"):
        CreateIbFileAction().validate(ns)


def test_create_server_ib_success(ctx):
    ns = _server_ns(db_server="localhost")
    CreateIbFileAction().post_run(
        ns, ctx, _completed("Создание информационной базы (…) успешно завершено")
    )


def test_create_server_ib_exit_zero_without_success_is_error(ctx):
    ns = _server_ns(db_server="localhost")
    text = "Сервер баз данных не обнаружен\nбаза данных не существует"
    with pytest.raises(OneCFailed, match="база данных не существует") as error:
        CreateIbFileAction().post_run(ns, ctx, _completed(text))
    assert "--create-db" in str(error.value)


def test_create_server_ib_empty_out_is_error(ctx):
    ns = _server_ns(db_server="localhost", create_db=True)
    with pytest.raises(OneCFailed, match="не вывела сообщений") as error:
        CreateIbFileAction().post_run(ns, ctx, _completed(""))
    assert "--create-db" not in str(error.value)


def test_create_server_ib_dry_run_skips_check(tmp_path):
    ns = _server_ns(db_server="localhost")
    CreateIbFileAction().post_run(ns, RunContext(tmp_path, dry_run=True), _completed(""))


def test_create_file_ib_post_run_ignores_out(ctx, tmp_path):
    ns = build_parser().parse_args(["create-ib", "--type", "file", "--path", str(tmp_path)])
    CreateIbFileAction().post_run(ns, ctx, _completed(""))


def test_create_server_ib_pre_run_does_nothing(ctx, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ns = _server_ns(db_server="localhost")
    CreateIbFileAction().pre_run(ns, ctx)
    assert list(tmp_path.iterdir()) == []


def test_create_server_ib_end_to_end(tmp_path, mocker):
    platform = tmp_path / "1cv8"
    platform.touch(mode=0o755)
    mocker.patch("onec_ops.cli.check_environment")
    calls = []

    def fake_execute(command, *, timeout):
        calls.append(command)
        out = Path(command[command.index("/Out") + 1])
        out.write_text("\ufeffСервер баз данных не обнаружен", encoding="utf-8")
        return subprocess.CompletedProcess(command, 0, "", "")

    mocker.patch("onec_ops.lib.runner._execute", side_effect=fake_execute)
    code = main(
        [
            "--platform",
            str(platform),
            "create-ib",
            "--type",
            "server",
            "--server",
            "localhost",
            "--ref",
            "t",
            "--db-server",
            "localhost",
        ]
    )
    assert code == 1
    assert calls and calls[0][-2] == "/Out"


def test_create_ib_server_in_action_list():
    assert any(isinstance(item, CreateIbFileAction) for item in get_actions())


# --- Маскирование паролей ------------------------------------------------------


def test_mask_connection_passwords():
    command = [
        "1cv8",
        "CREATEINFOBASE",
        RawArg('Srvr="h";DBUID="u";DBPwd="a;b";SPwd=x;Ref="pwd"'),
        "/P",
        "secret",
    ]
    masked = _mask_passwords(command)
    assert masked[2] == 'Srvr="h";DBUID="u";DBPwd=***;SPwd=***;Ref="pwd"'
    assert isinstance(masked[2], RawArg)
    assert masked[4] == "***"
    assert command[2].count("a;b") == 1


def test_out_text_passwords_masked(tmp_path):
    from onec_ops.lib.runner import _read_out_file

    out = tmp_path / "out.txt"
    out.write_text(
        '\ufeffСоздание информационной базы ("Srvr="h";DBUID="u";DBPwd="secret";'
        'CrSQLDB="Y";") успешно завершено',
        encoding="utf-8",
    )
    text = _read_out_file(out)
    assert "secret" not in text
    assert 'DBPwd=***;CrSQLDB="Y"' in text
    assert text.endswith("успешно завершено")


def _failed(message: str) -> OneCFailed:
    return OneCFailed(message, returncode=1, command=["1cv8"], stderr="")


def test_create_server_ib_missing_db_hint(ctx):
    ns = _server_ns(db_server="localhost")
    error = _failed('Сервер баз данных не обнаружен\nбаза данных "x" не существует')
    with pytest.raises(OneCFailed, match="--create-db") as raised:
        CreateIbFileAction().on_failed(ns, ctx, error)
    assert raised.value.returncode == 1


@pytest.mark.parametrize(
    "argv, message",
    [
        ({"db_server": "localhost", "create_db": True}, "база данных не существует"),
        ({"db_server": "localhost"}, "Указанная информационная база уже существует."),
    ],
)
def test_create_server_ib_no_hint(ctx, argv, message):
    CreateIbFileAction().on_failed(_server_ns(**argv), ctx, _failed(message))


def test_create_file_ib_on_failed_passes(ctx, tmp_path):
    ns = build_parser().parse_args(["create-ib", "--type", "file", "--path", str(tmp_path)])
    CreateIbFileAction().on_failed(ns, ctx, _failed("не существует"))

"""Действие создания информационной базы: файловой или клиент-серверной."""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from onec_ops.lib.exceptions import OneCFailed, OneCOpsError
from onec_ops.lib.infobase import server_infobase
from onec_ops.lib.runner import RawArg, RunContext

from .base import Action

logger = logging.getLogger(__name__)

DBMS_CHOICES = ("PostgreSQL", "MSSQLServer", "IBMDB2", "OracleDatabase")
DB_PASSWORD_ENV = "ONEC_OPS_DB_PASSWORD"
CLUSTER_PASSWORD_ENV = "ONEC_OPS_CLUSTER_PASSWORD"
# /Out при успехе: «Создание информационной базы (…) успешно завершено».
_SUCCESS_MARK = "успешно завершено"
_CREATE_DB_HINT = "Если базы данных в СУБД нет, создайте её заранее или добавьте --create-db."


class CreateIbFileAction(Action):
    """Создаёт файловую или клиент-серверную информационную базу 1С."""

    name = "create-ib"
    help = "Создать информационную базу"
    requires_ib = False
    path_args = ("path",)

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет аргументы create-ib."""
        parser.add_argument("--type", choices=("file", "server"), required=True, dest="ib_type")
        parser.add_argument("--path", type=Path, help="Путь к файловой ИБ")
        parser.add_argument("--force", action="store_true", help="Перезаписать существующую ИБ")
        parser.add_argument(
            "--yes",
            action="store_true",
            help="Подтвердить удаление без интерактива (для CI)",
        )
        server = parser.add_argument_group("Клиент-серверная ИБ (--type server)")
        server.add_argument("--server", help="Сервер 1С (кластер), например localhost или srv:1541")
        server.add_argument("--ref", help="Имя ИБ в кластере")
        server.add_argument(
            "--dbms",
            choices=DBMS_CHOICES,
            default="PostgreSQL",
            help="СУБД (по умолчанию PostgreSQL)",
        )
        server.add_argument("--db-server", help="Сервер СУБД, например localhost")
        server.add_argument("--db-name", help="Имя базы данных в СУБД (по умолчанию как --ref)")
        server.add_argument("--db-user", help="Пользователь СУБД")
        server.add_argument(
            "--db-password", help=f"Пароль пользователя СУБД (или переменная {DB_PASSWORD_ENV})"
        )
        server.add_argument(
            "--create-db",
            action="store_true",
            help="Создать базу данных в СУБД, если её нет (CrSQLDB=Y)",
        )
        server.add_argument(
            "--deny-scheduled-jobs",
            action="store_true",
            help="Запретить регламентные задания в новой ИБ (SchJobDn=Y)",
        )
        server.add_argument("--cluster-user", help="Администратор кластера 1С")
        server.add_argument(
            "--cluster-password",
            help=f"Пароль администратора кластера (или переменная {CLUSTER_PASSWORD_ENV})",
        )

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет параметры создания ИБ."""
        if ns.ib_type == "server":
            self._validate_server(ns)
            return
        if ns.path is None:
            raise OneCOpsError("Для --type file обязательно укажите --path.")
        path = Path(ns.path)
        if '"' in str(path.resolve()):
            raise OneCOpsError(f"Путь --path не может содержать двойную кавычку: {path}")
        if path.exists() and not path.is_dir():
            raise OneCOpsError(f"--path должен указывать на каталог: {path}")
        database_file = path / "1Cv8.1CD"
        if not database_file.exists():
            return
        if not ns.force:
            raise OneCOpsError(
                f"ИБ уже существует: {ns.path}. Если вы уверены, что хотите "
                "её удалить и создать заново, запустите с флагом --force."
            )
        if ns.yes:
            logger.warning("--force --yes: удаляю существующую ИБ: %s", ns.path)
            return
        if not sys.stdin.isatty():
            raise OneCOpsError(
                "--force требует интерактивного подтверждения. "
                "В неинтерактивной среде используйте --force --yes."
            )
        print(
            f"\nВНИМАНИЕ! Каталог {ns.path} будет полностью удалён,\n"
            "включая все данные и файл 1Cv8.1CD.\n\n"
            "Для подтверждения введите Y: ",
            file=sys.stderr,
            end="",
            flush=True,
        )
        answer = sys.stdin.readline().strip()
        if not answer or answer[0].lower() != "y":
            raise OneCOpsError("Отменено пользователем.")

    def _validate_server(self, ns: argparse.Namespace) -> None:
        """Проверяет параметры клиент-серверной ИБ."""
        if getattr(ns, "path", None) is not None:
            raise OneCOpsError(
                "--path относится к --type file; для --type server укажите --server и --ref."
            )
        if getattr(ns, "force", False):
            raise OneCOpsError(
                "--force не поддерживается для --type server: onec-ops не удаляет серверные ИБ. "
                "Удалите базу средствами администрирования кластера."
            )
        if not getattr(ns, "server", None) or not getattr(ns, "ref", None):
            raise OneCOpsError("Для --type server обязательно укажите --server и --ref.")
        server_infobase(ns.server, ns.ref)
        if not getattr(ns, "db_server", None):
            raise OneCOpsError("Для --type server обязательно укажите --db-server (сервер СУБД).")
        if getattr(ns, "db_password", None) is None:
            ns.db_password = os.environ.get(DB_PASSWORD_ENV) or None
        if getattr(ns, "cluster_password", None) is None:
            ns.cluster_password = os.environ.get(CLUSTER_PASSWORD_ENV) or None
        if ns.db_password and not getattr(ns, "db_user", None):
            raise OneCOpsError("--db-password требует --db-user.")
        if ns.cluster_password and not getattr(ns, "cluster_user", None):
            raise OneCOpsError("--cluster-password требует --cluster-user.")
        for option, value in self._server_params(ns):
            if '"' in value:
                raise OneCOpsError(f"Параметр {option} не может содержать двойную кавычку.")

    @staticmethod
    def _server_params(ns: argparse.Namespace) -> list[tuple[str, str]]:
        """Пары «ключ строки соединения — значение» для серверной ИБ."""
        params = [
            ("Srvr", ns.server.strip()),
            ("Ref", ns.ref.strip()),
            ("DBMS", ns.dbms),
            ("DBSrvr", ns.db_server),
            ("DB", getattr(ns, "db_name", None) or ns.ref.strip()),
        ]
        if getattr(ns, "db_user", None):
            params.append(("DBUID", ns.db_user))
        if getattr(ns, "db_password", None):
            params.append(("DBPwd", ns.db_password))
        if getattr(ns, "create_db", False):
            params.append(("CrSQLDB", "Y"))
        if getattr(ns, "deny_scheduled_jobs", False):
            params.append(("SchJobDn", "Y"))
        if getattr(ns, "cluster_user", None):
            params.append(("SUsr", ns.cluster_user))
        if getattr(ns, "cluster_password", None):
            params.append(("SPwd", ns.cluster_password))
        return params

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """Собирает CREATEINFOBASE для файловой или серверной ИБ."""
        if ns.ib_type == "server":
            connection = RawArg(
                "".join(f'{key}="{value}";' for key, value in self._server_params(ns))
            )
        else:
            connection = RawArg(f'File="{Path(ns.path).resolve()}"')
        return ["CREATEINFOBASE", connection, "/DisableStartupMessages"]

    def on_failed(self, ns: argparse.Namespace, ctx: RunContext, error: OneCFailed) -> None:
        """Серверная ИБ: если базы данных в СУБД нет, подсказывает --create-db."""
        if ns.ib_type != "server" or getattr(ns, "create_db", False):
            return
        if "не существует" not in str(error).lower():
            return
        raise OneCFailed(
            f"{error}\n{_CREATE_DB_HINT}",
            returncode=error.returncode,
            command=error.command,
            stderr=error.stderr,
        ) from error

    def post_run(
        self, ns: argparse.Namespace, ctx: RunContext, result: subprocess.CompletedProcess[str]
    ) -> None:
        """Серверная ИБ: код 0 без отметки об успехе в /Out — ошибка.

        CREATEINFOBASE для серверной ИБ при ошибке СУБД (например, базы данных нет,
        а --create-db не указан) завершается с кодом 0; текст ошибки есть только в /Out.
        """
        if ctx.dry_run or ns.ib_type != "server":
            return
        out_text = getattr(result, "out_text", "")
        if _SUCCESS_MARK not in out_text.lower():
            hint = "" if getattr(ns, "create_db", False) else f"\n{_CREATE_DB_HINT}"
            raise OneCFailed(
                "1С не подтвердила создание серверной ИБ "
                f"{ns.server}/{ns.ref}.\n{out_text or '(1С не вывела сообщений)'}{hint}",
                returncode=result.returncode,
                command=list(result.args),
                stderr=result.stderr,
            )
        logger.info("Серверная ИБ создана: %s/%s", ns.server, ns.ref)

    def pre_run(self, ns: argparse.Namespace, ctx: RunContext) -> None:
        """Удаляет существующую ИБ и создаёт её каталог."""
        if ns.ib_type != "file":
            return
        path = Path(ns.path).resolve()
        try:
            if ns.force and (path / "1Cv8.1CD").exists():
                if ctx.dry_run:
                    logger.info("Dry-run: существующая ИБ не удаляется: %s", path)
                    return
                logger.warning("Удаляю существующую ИБ: %s", path)
                shutil.rmtree(path)
            path.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise OneCOpsError(f"Не удалось подготовить каталог ИБ {path}: {error}") from error

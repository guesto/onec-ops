"""Базовый интерфейс действий CLI."""

from __future__ import annotations

import argparse
import logging
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path

from onec_ops.lib.exceptions import OneCFailed, OneCOpsError
from onec_ops.lib.infobase import ib_args, is_server_ib
from onec_ops.lib.runner import RunContext
from onec_ops.lib.storage import is_server_storage

logger = logging.getLogger(__name__)


class Action(ABC):
    """Базовый класс действия onec-ops."""

    name: str
    help: str
    description: str = ""
    requires_ib: bool = False
    requires_gui: bool = False
    """Требуется ли реальный DISPLAY (не Xvfb)."""
    path_args: tuple[str, ...] = ()
    default_timeout: int = 600
    """Таймаут в секундах, если --timeout не задан."""
    runs_1c: bool = True
    """Запускает ли действие 1С; если нет, CLI вызывает execute()."""
    removed_ib_auth_options: bool = False
    """Были ли у действия --user / --password (удалены в 0.13.0): тогда понятная ошибка."""

    @abstractmethod
    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет аргументы действия."""

    @abstractmethod
    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """Собирает аргументы для запуска 1С."""

    def reject_removed_ib_auth(self, ns: argparse.Namespace) -> None:
        """Останавливает запуск с удалёнными --user / --password и подсказывает замену."""
        if not self.removed_ib_auth_options:
            return
        if getattr(ns, "user", None) is not None or getattr(ns, "password", None) is not None:
            raise OneCOpsError(
                f"--user / --password у {self.name} удалены в 0.13.0: "
                "используйте --ib-user / --ib-password."
            )

    def reject_ib_arguments(self, ns: argparse.Namespace) -> None:
        """Отклоняет --ib и параметры входа для команд без информационной базы."""
        if (
            getattr(ns, "ib", None) is not None
            or getattr(ns, "ib_user", None) is not None
            or getattr(ns, "ib_password", None) is not None
            or getattr(ns, "os_auth", False)
        ):
            raise OneCOpsError(
                f"--ib / --ib-user / --ib-password / --os-auth неприменимы к {self.name}: "
                "команда работает без информационной базы."
            )

    def ib_auth_args(self, ns: argparse.Namespace) -> list[str]:
        """Возвращает ключи входа в ИБ: /WA+ (аутентификация ОС) или /N и /P."""
        if not self.requires_ib:
            return []
        if getattr(ns, "os_auth", False):
            return ["/WA+"]
        user = getattr(ns, "ib_user", None)
        password = getattr(ns, "ib_password", None)
        if password and not user:
            raise OneCOpsError("--ib-password требует --ib-user.")
        if not user:
            return []
        args = ["/N", user]
        if password:
            args += ["/P", password]
        return args

    def ib_args(self, ns: argparse.Namespace) -> list[str]:
        """Ключ подключения к ИБ: /F <каталог> или /S <сервер>/<имя>."""
        return ib_args(ns.ib)

    def command_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """Собирает аргументы 1С с ключами входа сразу после /F <ib> или /S <ib>."""
        args = self.build_1c_args(ns, ctx)
        auth = self.ib_auth_args(ns)
        if not auth:
            return args
        key = next((item for item in ("/F", "/S") if item in args), None)
        index = args.index(key) + 2 if key else len(args)
        return [*args[:index], *auth, *args[index:]]

    def resolve_paths(self, ns: argparse.Namespace) -> None:
        """Преобразует объявленные пути в абсолютные."""
        ib = getattr(ns, "ib", None)
        if self.requires_ib and ib and not is_server_ib(ib):
            ns.ib_source = str(ib)
            ns.ib = Path(ib).resolve()
        for name in self.path_args:
            value = getattr(ns, name, None)
            if value and not is_server_storage(value):
                setattr(ns, name, Path(value).resolve())

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет обязательную ИБ для действий с requires_ib.

        У файловой ИБ проверяется файл 1Cv8.1CD; серверную ИБ проверяет сама 1С.
        """
        if not self.requires_ib:
            return
        ib = getattr(ns, "ib", None)
        if ib is None:
            raise OneCOpsError("Для этого действия обязательно укажите --ib.")
        if is_server_ib(ib):
            return
        if not (Path(ib) / "1Cv8.1CD").is_file():
            source = getattr(ns, "ib_source", None)
            shown = f"{source} (каталог {ib})" if source and source != str(ib) else str(ib)
            raise OneCOpsError(
                f"Файловая ИБ --ib не найдена: нет файла 1Cv8.1CD в {shown}. "
                "Серверную ИБ укажите как сервер/имя или Srvr=…;Ref=…;"
            )

    def execute(self, ns: argparse.Namespace) -> None:
        """Выполняет действие без запуска 1С (для runs_1c = False)."""

    def pre_run(self, ns: argparse.Namespace, ctx: RunContext) -> None:
        """Выполняет подготовку перед запуском."""

    def post_run(
        self, ns: argparse.Namespace, ctx: RunContext, result: subprocess.CompletedProcess[str]
    ) -> None:
        """Выполняет пост-обработку результата."""

    def on_failed(self, ns: argparse.Namespace, ctx: RunContext, error: OneCFailed) -> None:
        """Может заменить ошибку 1С своей; если не заменил, ошибка идёт дальше."""

    def cleanup(self, ns: argparse.Namespace) -> None:
        """Освобождает ресурсы действия при успехе, ошибке и таймауте."""

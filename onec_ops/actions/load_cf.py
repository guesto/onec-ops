"""Действие загрузки конфигурации и расширений."""

from __future__ import annotations

import argparse
import logging
import signal
import subprocess
from pathlib import Path

from onec_ops.lib.exceptions import OneCFailed, OneCOpsError
from onec_ops.lib.runner import RunContext, run_1c

from .base import Action
from .extension_target import validate_extension_name
from .list_extensions import ListExtensionsAction, parse_extension_names

logger = logging.getLogger(__name__)

_CRASH_HINT = (
    "Платформа аварийно завершилась ({signal}). Так ведёт себя 8.5.4.2072 под Linux "
    "на некоторых .cf, выгруженных 8.5.4; ручной запуск 1cv8 падает так же. Обход: "
    "перенести конфигурацию через XML (dump-config / load-config) или .dt "
    "(dump-dt / restore-dt)."
)


def _signal_name(returncode: int) -> str:
    try:
        return signal.Signals(-returncode).name
    except ValueError:
        return f"сигнал {-returncode}"


class LoadCfAction(Action):
    """Загружает конфигурацию 1С из файла .cf или .cfe."""

    name = "load-cf"
    help = "Загрузить конфигурацию (.cf) или расширение (.cfe)"
    requires_ib = True
    path_args = ("from_",)

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет аргументы load-cf."""
        parser.add_argument(
            "--from",
            dest="from_",
            type=Path,
            required=True,
            help="Путь к файлу .cf или .cfe",
        )
        parser.add_argument(
            "--update-db-cfg",
            action="store_true",
            help="Обновить конфигурацию БД после загрузки",
        )

        parser.add_argument(
            "--extension",
            help="Имя расширения. Обязателен для файлов .cfe, запрещён для .cf.",
        )

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет ИБ и непустой входной файл."""
        super().validate(ns)
        validate_extension_name(ns.extension)
        if ns.from_ is None:
            raise OneCOpsError("Обязательно укажите --from.")
        path = Path(ns.from_)
        suffix = path.suffix.lower()
        if suffix == ".cfe" and not ns.extension:
            raise OneCOpsError("Для файлов .cfe требуется --extension.")
        if suffix == ".cf" and ns.extension:
            raise OneCOpsError("--extension запрещён для .cf.")
        if suffix not in (".cf", ".cfe"):
            logger.warning("Неизвестное расширение файла %s: ожидается .cf или .cfe", path)
        if not path.exists():
            raise OneCOpsError(f"Файл --from не существует: {path}")
        if not path.is_file():
            raise OneCOpsError(f"--from должен быть файлом: {path}")
        if path.stat().st_size == 0:
            raise OneCOpsError(f"Файл --from пустой: {path}")

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """Собирает LoadCfg и необязательное обновление конфигурации БД."""
        args = [
            "DESIGNER",
            *self.ib_args(ns),
            "/DisableStartupDialogs",
            "/LoadCfg",
            str(Path(ns.from_).resolve()),
        ]
        if ns.extension:
            args += ["-Extension", ns.extension]
        if ns.update_db_cfg:
            args += ["/UpdateDBCfg"]
        return args

    def on_failed(self, ns: argparse.Namespace, ctx: RunContext, error: OneCFailed) -> None:
        """Код < 0 — 1С убита сигналом: подсказывает обход вместо голого кода."""
        if error.returncode >= 0:
            return
        hint = _CRASH_HINT.format(signal=_signal_name(error.returncode))
        raise OneCFailed(
            f"{error}\n{hint}",
            returncode=error.returncode,
            command=error.command,
            stderr=error.stderr,
        ) from error

    def post_run(
        self, ns: argparse.Namespace, ctx: RunContext, result: subprocess.CompletedProcess[str]
    ) -> None:
        """Проверяет, что расширение появилось в базе под именем из --extension.

        1С не всегда регистрирует расширение под именем из -Extension: на 8.3.27, 8.5.1
        и 8.5.4 с /UpdateDBCfg на непустой конфигурации берётся имя из самого .cfe, и
        следующие команды с --extension его не найдут.
        """
        if ctx.dry_run or not ns.extension:
            return
        listing = ListExtensionsAction()
        names = parse_extension_names(run_1c(listing.command_args(ns, ctx), ctx).out_text)
        if ns.extension.casefold() in {name.casefold() for name in names}:
            return
        found = ", ".join(names) or "нет"
        raise OneCOpsError(
            f"1С загрузила файл, но расширения «{ns.extension}» в базе нет "
            f"(расширения в базе: {found}). 1С могла взять имя из самого .cfe: "
            "укажите в --extension имя расширения из файла."
        )

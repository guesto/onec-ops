"""Разборка .cf/.cfe в XML через ibcmd config export."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from onec_ops.lib.argtypes import positive_int
from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.ibcmd import (
    ibcmd_tool,
    require_no_ib_platform,
    resolve_tool_platform,
    run_ibcmd,
)
from onec_ops.lib.runner import RunContext

from .base import Action

logger = logging.getLogger(__name__)


class UnpackCfAction(Action):
    """Выгружает .cf/.cfe в каталог XML без информационной базы.

    С 8.5.4 ibcmd config export работает с файлом напрямую; на более ранних
    платформах ibcmd требует базу автономного сервера.
    """

    name = "unpack-cf"
    help = "Разобрать .cf/.cfe в XML (ibcmd, 8.5.4+)"
    requires_ib = False
    runs_1c = False
    path_args = ("from_", "to")

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет исходный файл и каталог выгрузки."""
        parser.add_argument(
            "--from",
            dest="from_",
            type=Path,
            required=True,
            help="Файл .cf или .cfe",
        )
        parser.add_argument("--to", type=Path, required=True, help="Каталог для XML")
        parser.add_argument(
            "--threads",
            type=positive_int,
            help="Число потоков ibcmd (по умолчанию — число логических ядер)",
        )

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет файл и каталог выгрузки."""
        self.reject_ib_arguments(ns)
        if ns.from_ is None:
            raise OneCOpsError("Обязательно укажите --from.")
        if ns.to is None:
            raise OneCOpsError("Обязательно укажите --to.")
        path = Path(ns.from_)
        if path.suffix.lower() not in (".cf", ".cfe"):
            logger.warning("Неизвестное расширение файла %s: ожидается .cf или .cfe", path)
        if not path.exists():
            raise OneCOpsError(f"Файл --from не существует: {path}")
        if not path.is_file():
            raise OneCOpsError(f"--from должен быть файлом: {path}")
        if path.stat().st_size == 0:
            raise OneCOpsError(f"Файл --from пустой: {path}")
        target = Path(ns.to)
        if target.exists() and not target.is_dir():
            raise OneCOpsError(f"--to должен быть каталогом: {target}")

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """1С не запускается."""
        return []

    def execute(self, ns: argparse.Namespace) -> None:
        """Запускает ibcmd config export."""
        platform = resolve_tool_platform(ns)
        require_no_ib_platform(platform, "ibcmd config export")
        tool = ibcmd_tool(platform)
        target = Path(ns.to).resolve()
        target.mkdir(parents=True, exist_ok=True)
        command = [
            str(tool),
            "config",
            "export",
            f"--file={Path(ns.from_).resolve()}",
            str(target),
        ]
        if ns.threads:
            command.append(f"--threads={ns.threads}")
        if getattr(ns, "dry_run", False):
            logger.info("Команда ibcmd: %s", command)
            logger.info("Dry-run: запуск ibcmd пропущен")
            return
        timeout = getattr(ns, "timeout", None) or self.default_timeout
        run_ibcmd(command, timeout)
        logger.info("Конфигурация выгружена в XML: %s", target)

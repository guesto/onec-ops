"""Контрольная сумма .cf/.cfe через ibcmd config checksum."""

from __future__ import annotations

import argparse
import logging
import re
from pathlib import Path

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

_HASH_LINE = re.compile(r"^\s*([0-9a-fA-F]{64})\s*$")
_CRASH_HINT = (
    "ibcmd аварийно завершился ({signal}). Так ведёт себя ibcmd config checksum "
    "на файлах .epf/.erf в 8.5.4 под Linux (проверено на 8.5.4.2072): на .cf и .cfe "
    "работает. Это ошибка платформы, а не onec-ops."
)


class ChecksumAction(Action):
    """Печатает контрольную сумму файла .cf/.cfe (ibcmd config checksum, 8.5.4+).

    Информационная база не нужна: ibcmd считает сумму по файлу.
    """

    name = "checksum"
    help = "Контрольная сумма .cf/.cfe (ibcmd, 8.5.4+)"
    requires_ib = False
    runs_1c = False
    path_args = ("file",)

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет --file."""
        parser.add_argument("--file", type=Path, required=True, help="Путь к .cf или .cfe")

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет входной файл и отсутствие параметров ИБ."""
        self.reject_ib_arguments(ns)
        if ns.file is None:
            raise OneCOpsError("Обязательно укажите --file.")
        path = Path(ns.file)
        if path.suffix.lower() not in (".cf", ".cfe"):
            logger.warning("Неизвестное расширение файла %s: ожидается .cf или .cfe", path)
        if not path.exists():
            raise OneCOpsError(f"Файл --file не существует: {path}")
        if not path.is_file():
            raise OneCOpsError(f"--file должен быть файлом: {path}")
        if path.stat().st_size == 0:
            raise OneCOpsError(f"Файл --file пустой: {path}")

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """1С не запускается."""
        return []

    def execute(self, ns: argparse.Namespace) -> None:
        """Запускает ibcmd config checksum и печатает сумму в stdout."""
        platform = resolve_tool_platform(ns)
        require_no_ib_platform(platform, "ibcmd config checksum")
        tool = ibcmd_tool(platform)
        command = [str(tool), "config", "checksum", str(Path(ns.file).resolve())]
        if getattr(ns, "dry_run", False):
            logger.info("Команда ibcmd: %s", command)
            logger.info("Dry-run: запуск ibcmd пропущен")
            return
        timeout = getattr(ns, "timeout", None) or self.default_timeout
        result = run_ibcmd(command, timeout, crash_hint=_CRASH_HINT)
        for line in result.stdout.splitlines():
            match = _HASH_LINE.match(line)
            if match:
                print(match.group(1))
                return
        raise OneCOpsError(
            f"ibcmd не вернул контрольную сумму. Вывод: {result.stdout.strip() or 'пустой'}"
        )

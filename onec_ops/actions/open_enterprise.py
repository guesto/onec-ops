"""GUI-действие open-enterprise."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.runner import (
    RunContext,
    _detect_codex_sandbox,
    _verify_display,
    run_1c,
    run_1c_popen,
)

from .base import Action
from .disable_extensions import add_disable_extension_arguments, disable_extension_args

logger = logging.getLogger(__name__)


class OpenEnterpriseAction(Action):
    """Открывает клиент 1С:Предприятие."""

    name = "open-enterprise"
    help = "Открыть клиент 1С"
    description = "Открывает клиент 1С:Предприятие."
    requires_ib = True
    requires_gui = True
    removed_ib_auth_options = True
    path_args = ("execute",)

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет параметры open-enterprise."""
        parser.add_argument("--user", help=argparse.SUPPRESS)  # удалено в 0.13.0
        parser.add_argument("--password", help=argparse.SUPPRESS)  # удалено в 0.13.0
        parser.add_argument("--execute", type=Path, help="Путь к обработке .epf")
        parser.add_argument("--c", help="Параметр запуска 1С")
        parser.add_argument("--no-wait", action="store_true", help="Не ждать закрытия окна")
        add_disable_extension_arguments(parser)

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет ИБ и доступность интерактивного дисплея."""
        super().validate(ns)
        if getattr(ns, "dry_run", False) or sys.platform == "win32":
            return
        display = os.environ.get("DISPLAY")
        if not display:
            raise OneCOpsError(
                "GUI-команды требуют реальный DISPLAY. "
                "Выполните команду в терминале графической сессии пользователя.",
            )
        if not _verify_display(display):
            raise OneCOpsError(f"X-сервер на DISPLAY={display} не отвечает.")
        if _detect_codex_sandbox():
            raise OneCOpsError(
                "GUI-команды недоступны в sandbox-режиме Codex. "
                "Выполните команду в терминале пользователя.",
            )

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """Собирает интерактивную команду 1С."""
        args = ["ENTERPRISE", *self.ib_args(ns), *disable_extension_args(ns)]
        if ns.execute:
            args += ["/Execute", str(Path(ns.execute).resolve())]
        if ns.c:
            args += ["/C", ns.c]
        return args

    def pre_run(self, ns: argparse.Namespace, ctx: RunContext) -> None:
        """Запускает окно один раз с ожиданием или без него."""
        ctx.requires_gui = True
        logger.info("Запуск GUI: %s", self.help)
        args = self.command_args(ns, ctx)
        if ns.no_wait:
            process = run_1c_popen(args, ctx)
            if process is not None:
                logger.info("GUI запущен, PID: %s", process.pid)
        else:
            run_1c(args, ctx)

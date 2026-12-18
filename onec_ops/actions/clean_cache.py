"""Очистка пользовательского кэша клиента 1С."""

from __future__ import annotations

import argparse
import logging
import shutil
import sys
from pathlib import Path

from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.runner import RunContext
from onec_ops.lib.user_cache import (
    cache_dirs,
    cache_root,
    find_base_guid,
    ibases_path,
    registered_bases,
    running_1c_processes,
)

from .base import Action

logger = logging.getLogger(__name__)


class CleanCacheAction(Action):
    """Удаляет каталоги кэша клиента 1С в профиле пользователя.

    Без --ib чистит кэш всех зарегистрированных баз, с --ib — только
    указанной. Настройки (ibases.v8i, conf, *.pfl) не трогает.
    Платформа и лицензия не нужны — чистая файловая операция.
    """

    name = "clean-cache"
    help = "Очистить пользовательский кэш клиента 1С"
    requires_ib = False
    runs_1c = False

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет подтверждения."""
        parser.add_argument(
            "--force", action="store_true", help="Чистить, даже если запущены клиенты 1С"
        )
        parser.add_argument("--yes", action="store_true", help="Удалить без подтверждения (для CI)")

    def validate(self, ns: argparse.Namespace) -> None:
        """Параметры входа в ИБ неприменимы: команда к базе не подключается."""
        if (
            getattr(ns, "ib_user", None) is not None
            or getattr(ns, "ib_password", None) is not None
            or getattr(ns, "os_auth", False)
        ):
            raise OneCOpsError(
                "--ib-user / --ib-password / --os-auth неприменимы к clean-cache: "
                "команда работает с профилем пользователя, а не с базой."
            )

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """1С не запускается."""
        return []

    def execute(self, ns: argparse.Namespace) -> None:
        """Удаляет каталоги кэша: все или одной базы."""
        root = cache_root()
        targets = self._targets(ns, root)
        if not targets:
            logger.info("Каталоги кэша не найдены: %s", root)
            return
        if not ns.force:
            processes = running_1c_processes()
            if processes:
                raise OneCOpsError(
                    "Запущены процессы 1С: "
                    + ", ".join(processes)
                    + ". Закройте клиентов 1С или повторите с --force."
                )
        for path in targets:
            logger.info("Будет удалено: %s", path)
        if getattr(ns, "dry_run", False):
            for path in targets:
                print(path)
            logger.info("Dry-run: кэш не удалён")
            return
        self._confirm(ns, targets)
        removed = 0
        for path in targets:
            try:
                shutil.rmtree(path)
                removed += 1
            except OSError as error:
                raise OneCOpsError(f"Не удалось удалить {path}: {error}") from error
        logger.info("Удалено каталогов кэша: %d", removed)

    def _targets(self, ns: argparse.Namespace, root: Path) -> list[Path]:
        """Каталоги к удалению: все GUID-каталоги или каталог указанной базы."""
        ib = getattr(ns, "ib", None)
        if ib is None:
            return cache_dirs(root)
        bases_file = ibases_path()
        guid = find_base_guid(ib, bases_file)
        if guid is None:
            known = ", ".join(base.name for base in registered_bases(bases_file)) or "пусто"
            raise OneCOpsError(
                f"База {ib} не найдена в списке баз клиента ({bases_file}). "
                f"Зарегистрированные базы: {known}."
            )
        path = root / guid
        return [path] if path.is_dir() else []

    @staticmethod
    def _confirm(ns: argparse.Namespace, targets: list[Path]) -> None:
        if ns.yes:
            logger.warning("--yes: удаляю без подтверждения")
            return
        if not sys.stdin.isatty():
            raise OneCOpsError(
                "Очистка кэша требует интерактивного подтверждения. "
                "В неинтерактивной среде используйте --force --yes."
            )
        print(
            f"\nВНИМАНИЕ! Будут удалены каталоги кэша клиента 1С ({len(targets)} шт.):\n"
            + "\n".join(f"  {path}" for path in targets)
            + "\n\nНастройки и данные баз не пострадают. Для подтверждения введите Y: ",
            file=sys.stderr,
            end="",
            flush=True,
        )
        answer = sys.stdin.readline().strip().lower()
        if answer not in ("y", "yes"):
            raise OneCOpsError("Отменено пользователем.")

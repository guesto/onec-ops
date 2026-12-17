"""Действие выгрузки конфигурации в XML."""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

from onec_ops.lib.config import platform_version
from onec_ops.lib.exceptions import OneCOpsError
from onec_ops.lib.runner import RunContext

from .base import Action
from .extension_target import validate_extension_target
from .partial_list import collect_items, remove_temp_list, write_temp_list

logger = logging.getLogger(__name__)

# Значения -Format в том написании, которое принимает 1С: 8.5.1 отклоняет
# «hierarchical» и «plain» («Недопустимое значение формата XML выгрузки»).
_FORMAT_VALUES = {"hierarchical": "Hierarchical", "plain": "Plain"}

# С 8.5.4 плоского формата нет, а -Format платформа молча пропускает:
# с «Plain» получается иерархическая выгрузка с кодом 0.
_NO_FORMAT_SINCE = (8, 5, 4)

# С 8.5.4 -JobsCount работает без -Server: выгрузка многопоточна и на клиенте.
# На 8.5.1 и 8.3.27 1С отвечает «Ключ -jobCount может использоваться только
# совместно с ключем выгрузки на сервере».
_JOBS_SINCE = (8, 5, 4)


def _positive_int(value: str) -> int:
    """Тип argparse для --jobs: целое число ≥ 1 (иначе ошибка использования, код 2)."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"ожидается целое число: {value}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"ожидается целое число ≥ 1: {value}")
    return number


def jobs_args(ns: argparse.Namespace, ctx: RunContext) -> list[str]:
    """Ключ -JobsCount для 8.5.4+; на более ранней известной платформе — отказ."""
    if not getattr(ns, "jobs", None):
        return []
    version = platform_version(ctx.platform_path)
    if version is None or version[:3] >= _JOBS_SINCE:
        return ["-JobsCount", str(ns.jobs)]
    shown = ".".join(map(str, version))
    raise OneCOpsError(
        f"Многопоточная выгрузка без сервера (-JobsCount) появилась в платформе 8.5.4, "
        f"выбрана {shown}: 1С ответила бы «Ключ -jobCount может использоваться только "
        "совместно с ключем выгрузки на сервере». Укажите платформу 8.5.4+ через --platform."
    )


def format_args(ns: argparse.Namespace, ctx: RunContext, *, quiet: bool = False) -> list[str]:
    """Ключ -Format для выбранной платформы; plain на 8.5.4+ — ошибка до запуска 1С."""
    if not ns.format:
        return []
    version = platform_version(ctx.platform_path)
    if version is None or version[:3] < _NO_FORMAT_SINCE:
        return ["-Format", _FORMAT_VALUES[ns.format]]
    shown = ".".join(map(str, version))
    if ns.format == "plain":
        raise OneCOpsError(
            f"Плоский формат выгрузки (--format plain) удалён в платформе 8.5.4, "
            f"выбрана {shown}: 1С выгрузила бы иерархический формат без ошибки. "
            "Уберите --format или укажите более раннюю платформу через --platform."
        )
    if not quiet:
        logger.info(
            "Платформа %s выгружает только иерархический формат, -Format не передаётся.", shown
        )
    return []


class DumpConfigAction(Action):
    """Выгружает конфигурацию 1С в каталог XML-файлов."""

    name = "dump-config"
    help = "Выгрузить конфигурацию в XML"
    requires_ib = True
    path_args = ("to", "list_file")

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Добавляет аргументы dump-config."""
        parser.add_argument("--to", type=Path, required=True, help="Каталог выгрузки XML")
        parser.add_argument(
            "--format",
            choices=("hierarchical", "plain"),
            default=None,
            help="Формат выгрузки. По умолчанию hierarchical. plain не "
            "поддерживается с платформы 8.5.4.",
        )
        parser.add_argument(
            "--jobs",
            type=_positive_int,
            help="Многопоточная выгрузка: число потоков (только платформа 8.5.4+)",
        )
        parser.add_argument("--extension", help="Имя расширения конфигурации")
        parser.add_argument(
            "--all-extensions", action="store_true", help="Выгрузить все расширения"
        )
        parser.add_argument(
            "--object",
            action="append",
            dest="objects",
            help="Объект для частичной выгрузки, например Catalog.Клиенты. Можно повторять",
        )
        parser.add_argument(
            "--list-file",
            type=Path,
            help="Файл со списком объектов для частичной выгрузки (UTF-8, по одному в строке)",
        )

    def validate(self, ns: argparse.Namespace) -> None:
        """Проверяет ИБ, выбор расширений и каталог выгрузки."""
        super().validate(ns)
        validate_extension_target(ns, required=False)
        ns.partial_items = collect_items(ns, items_attr="objects", items_option="--object")
        if ns.to is None:
            raise OneCOpsError("Обязательно укажите --to.")
        path = Path(ns.to).resolve()
        while not path.exists():
            path = path.parent
        if not path.is_dir():
            raise OneCOpsError(f"Путь выгрузки должен быть каталогом: {path}")
        if not os.access(path, os.W_OK | os.X_OK):
            raise OneCOpsError(f"Каталог выгрузки недоступен для записи: {path}")

    def build_1c_args(self, ns: argparse.Namespace, ctx: RunContext) -> list[str]:
        """Собирает DumpConfigToFiles для конфигурации или расширений."""
        args = [
            "DESIGNER",
            *self.ib_args(ns),
            "/DisableStartupDialogs",
            "/DumpConfigToFiles",
            str(Path(ns.to).resolve()),
        ]
        args += format_args(ns, ctx)
        args += jobs_args(ns, ctx)
        list_path = getattr(ns, "partial_list_path", None)
        if list_path is not None:
            args += ["-listFile", str(list_path)]
        if ns.extension:
            args += ["-Extension", ns.extension]
        if ns.all_extensions:
            args += ["-AllExtensions"]
        return args

    def pre_run(self, ns: argparse.Namespace, ctx: RunContext) -> None:
        """Создаёт каталог и предупреждает о возможной перезаписи."""
        format_args(ns, ctx, quiet=True)
        path = Path(ns.to).resolve()
        try:
            path.mkdir(parents=True, exist_ok=True)
            if any(path.iterdir()):
                logger.warning("Каталог выгрузки непустой, файлы могут быть перезаписаны: %s", path)
        except OSError as error:
            raise OneCOpsError(
                f"Не удалось подготовить каталог выгрузки {path}: {error}"
            ) from error
        items = getattr(ns, "partial_items", None)
        if items:
            write_temp_list(ns, items)

    def cleanup(self, ns: argparse.Namespace) -> None:
        """Удаляет временный список объектов."""
        remove_temp_list(ns)

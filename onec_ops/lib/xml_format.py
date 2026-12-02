"""Версия формата XML-выгрузки 1С и совместимость с платформой."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from .exceptions import OneCOpsError

logger = logging.getLogger(__name__)

# Версия формата XML-выгрузки и первая платформа, которая её читает.
# 8.5.1.1529 на выгрузку 2.22 отвечает «Неизвестная версия формата 2.22».
FORMAT_MIN_PLATFORM: dict[tuple[int, int], tuple[int, int, int]] = {
    (2, 21): (8, 5, 1),
    (2, 22): (8, 5, 4),
}

_VERSION_ATTR = re.compile(rb"<MetaDataObject\b[^>]*?\sversion=\"(\d+)\.(\d+)\"", re.DOTALL)
_HEAD_SIZE = 8192


def read_format_version(path: Path) -> tuple[int, int] | None:
    """Версия формата из корневого элемента MetaDataObject, например ``(2, 22)``."""
    try:
        with open(path, "rb") as file:
            head = file.read(_HEAD_SIZE)
    except OSError as error:
        logger.debug("Не удалось прочитать %s: %s", path, error)
        return None
    match = _VERSION_ATTR.search(head)
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2))


def _show(version: tuple[int, ...]) -> str:
    return ".".join(map(str, version))


def check_format_supported(files: list[Path], platform: tuple[int, ...] | None) -> None:
    """Останавливает загрузку, если выгрузка новее, чем читает выбранная платформа.

    Проверяются только известные пары «формат — платформа»: если версия
    платформы или формата неизвестна, решает сама 1С.
    """
    if platform is None:
        return
    for path in files:
        version = read_format_version(path)
        if version is None:
            continue
        required = FORMAT_MIN_PLATFORM.get(version)
        if required is None or platform[:3] >= required:
            continue
        raise OneCOpsError(
            f"Выгрузка в формате {_show(version)} ({path.name}) читается платформой "
            f"{_show(required)} и новее, выбрана {_show(platform)}: 1С ответила бы "
            f"«Неизвестная версия формата {_show(version)}». Укажите платформу "
            f"{_show(required)}+ через --platform или выгрузите конфигурацию на "
            "выбранной платформе."
        )

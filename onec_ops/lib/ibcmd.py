"""Запуск ibcmd — консольной утилиты платформы из каталога 1cv8."""

from __future__ import annotations

import argparse
import logging
import os
import signal
import subprocess
import sys
from pathlib import Path

from .config import ibcmd_path, load_config, platform_version, resolve_platform
from .exceptions import OneCFailed, OneCOpsError, PlatformNotFound

logger = logging.getLogger(__name__)

# ibcmd config checksum / import / export без подключения к информационной
# базе — с платформы 8.5.4: на 8.5.1 и 8.3.27 ibcmd требует базу
# автономного сервера («Отсутствует файл базы данных .../1Cv8.1CD»).
MIN_NO_IB = (8, 5, 4)


def _shown(version: tuple[int, ...]) -> str:
    return ".".join(map(str, version))


def resolve_tool_platform(ns: argparse.Namespace) -> Path:
    """Выбирает платформу для утилит рядом с 1cv8 по общим правилам CLI."""
    config = load_config(getattr(ns, "config", None))
    return resolve_platform(getattr(ns, "platform", None), config)


def require_no_ib_platform(platform_path: Path, feature: str) -> None:
    """Останавливает до запуска, если версия платформы раньше 8.5.4.

    Если версия не видна из пути к платформе, решает сам ibcmd.
    """
    version = platform_version(platform_path)
    if version is not None and version[:3] < MIN_NO_IB:
        raise OneCOpsError(
            f"{feature} без информационной базы появился в платформе "
            f"{_shown(MIN_NO_IB)}, выбрана {_shown(version)}. Укажите платформу "
            f"{_shown(MIN_NO_IB)}+ через --platform."
        )


def ibcmd_tool(platform_path: Path) -> Path:
    """Проверяет, что ibcmd есть рядом с исполняемым файлом платформы."""
    tool = ibcmd_path(platform_path)
    if not tool.is_file() or (sys.platform != "win32" and not os.access(tool, os.X_OK)):
        raise PlatformNotFound(f"ibcmd не найден или не исполняем рядом с платформой: {tool}")
    return tool


def _signal_name(returncode: int) -> str:
    try:
        return signal.Signals(-returncode).name
    except ValueError:
        return f"сигнал {-returncode}"


def run_ibcmd(
    command: list[str], timeout: int, *, crash_hint: str | None = None
) -> subprocess.CompletedProcess[str]:
    """Запускает ibcmd и превращает ошибки процесса в OneCFailed.

    crash_hint — шаблон с {signal} для аварийного завершения сигналом
    (returncode < 0), например ошибки сегментирования платформы.
    """
    logger.info("Команда ibcmd: %s", command)
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise OneCFailed(
            f"ibcmd не завершился за {timeout} секунд.",
            returncode=-1,
            command=command,
            stderr=str(error),
        ) from error
    except OSError as error:
        raise OneCFailed(
            f"Не удалось запустить ibcmd: {error}",
            returncode=-1,
            command=command,
            stderr=str(error),
        ) from error
    if result.returncode != 0:
        message = f"ibcmd завершился с ненулевым кодом: {result.returncode}"
        if result.returncode < 0 and crash_hint is not None:
            message = crash_hint.format(signal=_signal_name(result.returncode))
        details = (result.stderr or result.stdout or "").strip()
        raise OneCFailed(
            f"{message}\n{details}" if details else message,
            returncode=result.returncode,
            command=command,
            stderr=result.stderr,
        )
    return result

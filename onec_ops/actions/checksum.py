"""Контрольная сумма .cf/.cfe через ibcmd config checksum."""

from __future__ import annotations

import argparse
import logging
import os
import re
import signal
import subprocess
import sys
from pathlib import Path

from onec_ops.lib.config import ibcmd_path, load_config, platform_version, resolve_platform
from onec_ops.lib.exceptions import OneCFailed, OneCOpsError, PlatformNotFound
from onec_ops.lib.runner import RunContext

from .base import Action

logger = logging.getLogger(__name__)

# ibcmd config checksum появился в 8.5.4: на 8.5.1 и 8.3.27 ibcmd отвечает
# «Указана неполная команда» с кодом 2.
_MIN_VERSION = (8, 5, 4)
_HASH_LINE = re.compile(r"^\s*([0-9a-fA-F]{64})\s*$")
_CRASH_HINT = (
    "ibcmd аварийно завершился ({signal}). Так ведёт себя ibcmd config checksum "
    "на файлах .epf/.erf в 8.5.4 под Linux (проверено на 8.5.4.2072): на .cf и .cfe "
    "работает. Это ошибка платформы, а не onec-ops."
)


def _signal_name(returncode: int) -> str:
    try:
        return signal.Signals(-returncode).name
    except ValueError:
        return f"сигнал {-returncode}"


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
        if (
            getattr(ns, "ib", None) is not None
            or getattr(ns, "ib_user", None) is not None
            or getattr(ns, "ib_password", None) is not None
            or getattr(ns, "os_auth", False)
        ):
            raise OneCOpsError(
                "--ib / --ib-user / --ib-password / --os-auth неприменимы к checksum: "
                "команда работает с файлом, без информационной базы."
            )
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
        config = load_config(getattr(ns, "config", None))
        platform = resolve_platform(getattr(ns, "platform", None), config)
        version = platform_version(platform)
        if version is not None and version[:3] < _MIN_VERSION:
            shown = ".".join(map(str, version))
            raise OneCOpsError(
                f"ibcmd config checksum появился в платформе 8.5.4, выбрана {shown}: "
                "ibcmd ответил бы «Указана неполная команда». Укажите платформу "
                "8.5.4+ через --platform."
            )
        tool = ibcmd_path(platform)
        if not tool.is_file() or (sys.platform != "win32" and not os.access(tool, os.X_OK)):
            raise PlatformNotFound(f"ibcmd не найден или не исполняем рядом с платформой: {tool}")
        command = [str(tool), "config", "checksum", str(Path(ns.file).resolve())]
        logger.info("Команда ibcmd: %s", command)
        if getattr(ns, "dry_run", False):
            logger.info("Dry-run: запуск ibcmd пропущен")
            return
        timeout = getattr(ns, "timeout", None) or self.default_timeout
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
            if result.returncode < 0:
                message = _CRASH_HINT.format(signal=_signal_name(result.returncode))
            details = (result.stderr or result.stdout or "").strip()
            raise OneCFailed(
                f"{message}\n{details}" if details else message,
                returncode=result.returncode,
                command=command,
                stderr=result.stderr,
            )
        for line in result.stdout.splitlines():
            match = _HASH_LINE.match(line)
            if match:
                print(match.group(1))
                return
        raise OneCOpsError(
            f"ibcmd не вернул контрольную сумму. Вывод: {result.stdout.strip() or 'пустой'}"
        )

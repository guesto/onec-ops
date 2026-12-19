"""Пользовательский кэш клиента 1С и список баз (ibases.v8i)."""

from __future__ import annotations

import configparser
import logging
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .infobase import Infobase, ServerInfobase, parse_connection_string

logger = logging.getLogger(__name__)

_GUID_DIR = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE
)


def cache_root() -> Path:
    """Корень пользовательского кэша клиента 1С."""
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else Path.home() / "AppData" / "Local"
        return base / "1C" / "1cv8"
    return Path.home() / ".1cv8" / "1C" / "1cv8"


def ibases_path() -> Path:
    """Файл списка информационных баз клиента (ibases.v8i)."""
    if sys.platform == "win32":
        roaming = os.environ.get("APPDATA")
        base = Path(roaming) if roaming else Path.home() / "AppData" / "Roaming"
        return base / "1C" / "1CEStart" / "ibases.v8i"
    return Path.home() / ".1C" / "1cestart" / "ibases.v8i"


def cache_dirs(root: Path) -> list[Path]:
    """Каталоги кэша (по GUID баз) в корне.

    Всё остальное в корне — не кэш: conf (в т.ч. файлы лицензий),
    standalone-server, настройки *.pfl, служебные каталоги.
    """
    if not root.is_dir():
        return []
    return sorted(
        path for path in root.iterdir() if path.is_dir() and _GUID_DIR.fullmatch(path.name)
    )


@dataclass(frozen=True)
class RegisteredBase:
    """Одна база из ibases.v8i."""

    name: str
    guid: str
    connect: str


def registered_bases(path: Path) -> list[RegisteredBase]:
    """Разбирает ibases.v8i; пустой список, если файла нет."""
    if not path.is_file():
        return []
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # регистр ключей сохраняется: ID, а не id
    parser.read(path, encoding="utf-8-sig")
    bases: list[RegisteredBase] = []
    for section in parser.sections():
        options = {key.lower(): value for key, value in parser.items(section)}
        guid = options.get("id", "")
        if guid:
            bases.append(RegisteredBase(section, guid, options.get("connect", "")))
    return bases


def _matches(ib: Infobase, base: RegisteredBase) -> bool:
    """Совпадает ли --ib с записью из ibases.v8i (по пути или серверу/имени)."""
    try:
        params = parse_connection_string(base.connect)
    except Exception:  # noqa: BLE001 — битая запись списка баз не должна ронять чистку
        return False
    if isinstance(ib, ServerInfobase):
        return (
            params.get("srv", "").casefold() == ib.server.casefold()
            and params.get("ref", "").casefold() == ib.ref.casefold()
        )
    file_value = params.get("file")
    if not file_value:
        return False
    return Path(file_value).resolve() == Path(ib).resolve()


def find_base_guid(ib: Infobase, path: Path) -> str | None:
    """GUID кэша базы из ibases.v8i или None, если база не зарегистрирована."""
    return next((base.guid for base in registered_bases(path) if _matches(ib, base)), None)


def running_1c_processes() -> list[str]:
    """Имена запущенных процессов клиента 1С (1cv8, 1cv8c).

    Если средство проверки недоступно, возвращает пустой список и пишет
    WARNING: честнее продолжить, чем притворяться, что процессов нет.
    """
    try:
        if sys.platform == "win32":
            result = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
            )
            names = {
                line.split(",")[0].strip('"') for line in result.stdout.splitlines() if line.strip()
            }
            return sorted(name for name in names if name.lower() in ("1cv8.exe", "1cv8c.exe"))
        found: list[str] = []
        for name in ("1cv8", "1cv8c"):
            result = subprocess.run(
                ["pgrep", "-x", name],
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                found.append(name)
        return found
    except OSError as error:
        logger.warning("Не удалось проверить запущенные процессы 1С: %s", error)
        return []

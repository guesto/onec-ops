"""Параметр платформы DisableUnsafeActionProtection в conf.cfg.

1С отключает защиту от опасных действий для баз, строка соединения которых
целиком подходит под одно из регулярных выражений параметра (через «;»).
Проверено на 8.5.1.1343: ``.*ib`` для ``File="/x/ib";`` не срабатывает (сравнение
со всей строкой), ``.*ib\\W.*`` срабатывает и не задевает ``/x/ib2``. Кавычки
в выражении 1С разбирает по-своему (``.*File="…";.*`` срабатывает для любой
базы), поэтому в предлагаемой строке их нет. Файл правит
администратор компьютера; onec-ops его только читает.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from onec_ops.lib.infobase import Infobase, ServerInfobase

logger = logging.getLogger(__name__)

PARAMETER = "DisableUnsafeActionProtection"


def conf_files(platform_path: Path) -> list[Path]:
    """Возвращает conf.cfg платформы: каталог версии, ConfLocation и общий каталог 1cv8.

    Linux: /opt/1cv8/x86_64/<версия>/conf и /opt/1cv8/conf.
    Windows: C:\\Program Files\\1cv8\\<версия>\\bin\\conf и C:\\Program Files\\1cv8\\conf.
    Если в conf.cfg версии задан ConfLocation, файл из этого каталога идёт вторым.
    """
    platform_dir = Path(platform_path).parent
    version_conf = platform_dir / "conf" / "conf.cfg"
    candidates = [version_conf]
    location = conf_location(version_conf)
    if location is not None:
        candidates.append(location / "conf.cfg")
    if len(platform_dir.parents) >= 2:
        candidates.append(platform_dir.parents[1] / "conf" / "conf.cfg")
    unique: list[Path] = []
    for path in candidates:
        if path not in unique:
            unique.append(path)
    return unique


def conf_location(version_conf: Path) -> Path | None:
    """Каталог из параметра ConfLocation в conf.cfg версии платформы, иначе None.

    Стандартная установка (Linux и Windows) кладёт в conf.cfg версии только
    ``ConfLocation=<общий каталог conf>``: остальные настройки 1С читает оттуда.
    """
    for value in _values(version_conf, "ConfLocation"):
        if value:
            return Path(value)
    return None


def target_file(platform_path: Path) -> Path:
    """conf.cfg, куда предлагать строку: каталог из ConfLocation, иначе каталог версии."""
    version_conf = Path(platform_path).parent / "conf" / "conf.cfg"
    location = conf_location(version_conf)
    return location / "conf.cfg" if location is not None else version_conf


def _values(path: Path, name: str) -> list[str]:
    """Значения параметра name из conf.cfg; имя без учёта регистра, нет файла — пусто."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []
    values: list[str] = []
    for line in text.splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip().lower() == name.lower():
            values.append(value.strip())
    return values


def read_patterns(files: list[Path]) -> list[tuple[Path, str]]:
    """Читает регулярные выражения параметра из найденных conf.cfg."""
    patterns: list[tuple[Path, str]] = []
    for path in files:
        for value in _values(path, PARAMETER):
            patterns += [(path, item.strip()) for item in value.split(";") if item.strip()]
    return patterns


def connection_string(ib: Infobase) -> str:
    """Строка соединения ИБ в том виде, в каком её сравнивает 1С."""
    if isinstance(ib, ServerInfobase):
        return ib.connection_string
    return f'File="{ib}";'


def disabled_by(ib: Infobase, platform_path: Path) -> Path | None:
    """Возвращает conf.cfg, где защита для базы уже отключена, иначе None.

    Регулярные выражения 1С близки к Python, но не совпадают полностью:
    результат — подсказка, а не гарантия.
    """
    target = connection_string(ib)
    for path, pattern in read_patterns(conf_files(platform_path)):
        try:
            if re.fullmatch(pattern, target, re.IGNORECASE):
                return path
        except re.error:
            logger.debug("Не разобрано выражение %s в %s", pattern, path)
    return None


def suggested_line(ib: Infobase) -> str:
    """Строка conf.cfg, которая отключает защиту только для этой базы.

    Для серверной ИБ кавычку вокруг имени заменяет «.»: кавычки 1С разбирает по-своему.
    """
    if isinstance(ib, ServerInfobase):
        return f"{PARAMETER}=.*Ref=.{_escape(ib.ref)}\\W.*"
    return f"{PARAMETER}=.*{_escape(str(ib))}\\W.*"


def _escape(value: str) -> str:
    return re.sub(r"([\\.^$|?*+()\[\]{}])", r"\\\1", value)

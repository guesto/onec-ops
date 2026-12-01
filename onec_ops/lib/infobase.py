"""Адрес информационной базы: файловая (каталог) или клиент-серверная (сервер/имя)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from onec_ops.lib.exceptions import OneCOpsError

IB_HELP = (
    "Файловая ИБ (каталог) или серверная ИБ: сервер/имя (localhost/base, "
    "srv:1541/base) или строка соединения Srvr=…;Ref=…;"
)
_SERVER_RE = re.compile(r"^(?P<server>[^/\\\s\"';=]+)/(?P<ref>[^/\\\s\"';=]+)$")
_DRIVE_RE = re.compile(r"^[A-Za-z]:$")
_PARAM_RE = re.compile(r'\s*([^=;]+?)\s*=\s*("(?:[^"]|"")*"|[^;]*)\s*(?:;|$)')


@dataclass(frozen=True)
class ServerInfobase:
    """Клиент-серверная ИБ: кластер 1С и имя базы в нём."""

    server: str
    ref: str

    def __str__(self) -> str:
        return f"{self.server}/{self.ref}"

    @property
    def connection_string(self) -> str:
        """Строка соединения в том виде, в каком её сравнивает 1С."""
        return f'Srvr="{self.server}";Ref="{self.ref}";'


Infobase = Path | ServerInfobase


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1].replace('""', '"')
    return value


def parse_connection_string(value: str) -> dict[str, str]:
    """Разбирает строку соединения 1С «Ключ=Значение;…»; ключи в нижнем регистре."""
    params: dict[str, str] = {}
    position = 0
    text = value.strip()
    while position < len(text):
        match = _PARAM_RE.match(text, position)
        if match is None or match.end() == position:
            raise OneCOpsError(f"Не удалось разобрать строку соединения --ib: {value}")
        params[match.group(1).lower()] = _unquote(match.group(2))
        position = match.end()
    return params


def _check_part(value: str, what: str, source: str) -> str:
    if not value:
        raise OneCOpsError(f"В --ib не указан {what}: {source}")
    if '"' in value:
        raise OneCOpsError(
            f"{what[0].upper()}{what[1:]} в --ib не может содержать двойную кавычку: {source}"
        )
    return value


def server_infobase(server: str, ref: str, source: str | None = None) -> ServerInfobase:
    """Проверяет сервер и имя ИБ и возвращает ServerInfobase."""
    source = source if source is not None else f"{server}/{ref}"
    return ServerInfobase(
        _check_part(server.strip(), "сервер 1С", source),
        _check_part(ref.strip(), "имя ИБ на сервере", source),
    )


def ib_arg(value: str) -> Infobase:
    """Тип argparse для --ib.

    Строка соединения Srvr=…;Ref=…; и запись сервер/имя дают серверную ИБ,
    File=…; и любой другой путь — файловую. Запись сервер/имя считается путём,
    если такой каталог уже существует: явная строка Srvr=… однозначна всегда.
    """
    text = value.strip()
    if "=" in text:
        params = parse_connection_string(text)
        if "file" in params:
            return Path(params["file"])
        if "srvr" in params or "ref" in params:
            return server_infobase(params.get("srvr", ""), params.get("ref", ""), value)
        raise OneCOpsError(
            f"Строка соединения --ib должна содержать File=… или Srvr=…;Ref=…;: {value}"
        )
    match = _SERVER_RE.match(text)
    if (
        match
        and not text.startswith((".", "~"))
        and not _DRIVE_RE.match(match["server"])
        and not Path(text).exists()
    ):
        return server_infobase(match["server"], match["ref"], value)
    return Path(value)


def is_server_ib(ib: object) -> bool:
    """True для клиент-серверной ИБ."""
    return isinstance(ib, ServerInfobase)


def ib_args(ib: Infobase) -> list[str]:
    """Ключ подключения к ИБ для командной строки 1С: /F <каталог> или /S <сервер>/<имя>."""
    if isinstance(ib, ServerInfobase):
        return ["/S", str(ib)]
    return ["/F", str(ib)]

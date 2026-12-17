"""Опции запуска клиента без расширений (/DisableExtensions)."""

from __future__ import annotations

import argparse


def add_disable_extension_arguments(parser: argparse.ArgumentParser) -> None:
    """Добавляет --disable-extension и --disable-all-extensions (взаимно исключают друг друга)."""
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--disable-extension",
        action="append",
        metavar="NAME",
        help="Отключить расширение NAME при запуске (/DisableExtensions); можно повторять",
    )
    group.add_argument(
        "--disable-all-extensions",
        action="store_true",
        help="Отключить все расширения при запуске (/DisableExtensions -AllExtensions)",
    )


def disable_extension_args(ns: argparse.Namespace) -> list[str]:
    """Ключ /DisableExtensions для команды запуска клиента.

    Проверено на 8.3.27, 8.5.1 и 8.5.4: клиент принимает ключ на всех трёх.
    Имена расширений, которых в базе нет, 1С молча пропускает.
    """
    if getattr(ns, "disable_all_extensions", False):
        return ["/DisableExtensions", "-AllExtensions"]
    names = getattr(ns, "disable_extension", None)
    if names:
        return ["/DisableExtensions", ",".join(names)]
    return []

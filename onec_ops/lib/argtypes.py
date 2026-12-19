"""Типы argparse, общие для команд onec-ops."""

from __future__ import annotations

import argparse


def positive_int(value: str) -> int:
    """Тип argparse для чисел ≥ 1 (иначе ошибка использования, код 2)."""
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"ожидается целое число: {value}") from None
    if number < 1:
        raise argparse.ArgumentTypeError(f"ожидается целое число ≥ 1: {value}")
    return number

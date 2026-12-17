"""Natural sorting (Episode 2 before Episode 10).

The legacy ``custom_sort`` compared digit runs as *negative* numbers, so the
highest episode came first. The desktop app sorts ascending by default (what a
file list expects); ``descending_numbers=True`` reproduces the legacy order.
Text is compared case-insensitively in both cases, as in the original.
"""

from __future__ import annotations

import re
from typing import Any, Callable, Iterable, TypeVar

T = TypeVar("T")
_SPLIT = re.compile(r"(\d+)")


def natural_key(text: str, descending_numbers: bool = False) -> list[Any]:
    key: list[Any] = []
    for index, part in enumerate(_SPLIT.split(text)):  # alternates text / number
        if index % 2:
            number = int(part)
            key.append(-number if descending_numbers else number)
        else:
            key.append(part.lower())
    return key


def natural_sorted(
    items: Iterable[T],
    key: Callable[[T], str] = str,  # type: ignore[assignment]
    descending_numbers: bool = False,
) -> list[T]:
    return sorted(items, key=lambda item: natural_key(key(item), descending_numbers))

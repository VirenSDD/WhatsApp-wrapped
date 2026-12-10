from __future__ import annotations

from dataclasses import dataclass

Point = tuple[float, float]


@dataclass(frozen=True)
class LogoPath:
    subpaths: tuple[tuple[Point, ...], ...]
    even_odd: bool

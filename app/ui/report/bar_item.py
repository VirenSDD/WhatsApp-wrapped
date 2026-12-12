from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass


@dataclass(frozen=True)
class BarItem:
    label: str
    value: int
    share_of_total: float
    share_of_largest: float

    @property
    def formatted_value(self) -> str:
        return f"{self.value:,}"

    @property
    def formatted_share(self) -> str:
        return f"{self.share_of_total:.0%}"

    @classmethod
    def series(cls, values: Iterable[tuple[str, int]]) -> list[BarItem]:
        pairs = list(values)
        total = sum(value for _, value in pairs)
        largest = max((value for _, value in pairs), default=0)
        return [
            cls(
                label=label,
                value=value,
                share_of_total=value / total if total else 0.0,
                share_of_largest=value / largest if largest else 0.0,
            )
            for label, value in pairs
        ]

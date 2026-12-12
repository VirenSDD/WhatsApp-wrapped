from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReportFigure:
    label: str
    value: int

    @property
    def formatted(self) -> str:
        return f"{self.value:,}"

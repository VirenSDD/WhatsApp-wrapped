from __future__ import annotations

from typing import Protocol


class ReportSection(Protocol):
    def render(self) -> None: ...

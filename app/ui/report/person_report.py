from __future__ import annotations

from dataclasses import dataclass

from app.ui.report.report_figure import ReportFigure


@dataclass(frozen=True)
class PersonReport:
    name: str
    messages: int
    share_of_chat: float
    text_messages: int
    characters: int
    longest_text: str
    media: tuple[ReportFigure, ...]

    @property
    def average_length(self) -> int:
        if not self.text_messages:
            return 0
        return round(self.characters / self.text_messages)

    @property
    def longest_length(self) -> int:
        return len(self.longest_text)

    @property
    def formatted_share(self) -> str:
        return f"{self.share_of_chat:.0%}"

    @property
    def figures(self) -> tuple[ReportFigure, ...]:
        return (
            ReportFigure("Messages", self.messages),
            ReportFigure("Text messages", self.text_messages),
            ReportFigure("Characters", self.characters),
            ReportFigure("Average length", self.average_length),
            *self.media,
        )

from __future__ import annotations

from dataclasses import dataclass

from app.application.services import SummaryStats
from app.ui.report.bar_item import BarItem
from app.ui.report.highlight import Highlight
from app.ui.report.media_counter import MEDIA_COUNTERS, MediaCounter
from app.ui.report.person_report import PersonReport
from app.ui.report.report_figure import ReportFigure
from app.wrapped_card.wrapped_payload import WrappedPayload


@dataclass(frozen=True)
class ChatReport:
    chat_name: str
    messaging_app: str
    period: str
    totals: tuple[ReportFigure, ...]
    leader: Highlight
    card_highlights: tuple[Highlight, ...]
    years: tuple[BarItem, ...]
    people: tuple[PersonReport, ...]
    words: tuple[BarItem, ...]

    @property
    def highlights(self) -> tuple[Highlight, ...]:
        return (self.leader, *self.card_highlights)

    @property
    def busiest_year(self) -> BarItem | None:
        return max(self.years, key=lambda year: year.value, default=None)

    @property
    def share_payload(self) -> WrappedPayload:
        return {
            "messaging_app": self.messaging_app,
            "chat_name": self.chat_name,
            "period": self.period,
            "stats": [highlight.to_card_stat() for highlight in self.card_highlights],
        }

    @classmethod
    def from_stats(cls, stats: SummaryStats, chat_name: str) -> ChatReport:
        present_media = tuple(counter for counter in MEDIA_COUNTERS if counter.is_present(stats))
        return cls(
            chat_name=chat_name,
            messaging_app=stats["messaging_app"],
            period=cls._period(stats),
            totals=cls._totals(stats, present_media),
            leader=Highlight.leader("Chatterbox", stats["messages_by_person"], "{value} messages"),
            card_highlights=(
                Highlight.leader("Yapper", stats["voice_by_person"], "{value} voice notes"),
                Highlight.leader(
                    "Writer",
                    stats["longest_text_by_person"],
                    "Longest message: {value} characters",
                ),
                Highlight.leader("Sticky", stats["sticker_by_person"], "{value} stickers"),
                Highlight.leader("Photographer", stats["photo_by_person"], "{value} photos"),
                Highlight.leader("Texter", stats["char_by_person"], "{value} characters typed"),
            ),
            years=tuple(
                BarItem.series(
                    (str(year), count) for year, count in sorted(stats["messages_by_year"].items())
                )
            ),
            people=cls._people(stats, present_media),
            words=tuple(BarItem.series(stats["top_words"])),
        )

    @staticmethod
    def _period(stats: SummaryStats) -> str:
        years = sorted(stats["messages_by_year"])
        if not years:
            return ""
        if years[0] == years[-1]:
            return str(years[0])
        return f"{years[0]}–{years[-1]}"

    @staticmethod
    def _totals(
        stats: SummaryStats, present_media: tuple[MediaCounter, ...]
    ) -> tuple[ReportFigure, ...]:
        text_messages = stats["total_text_messages"]
        average_length = round(stats["total_characters"] / text_messages) if text_messages else 0
        return (
            ReportFigure("Messages", stats["total_messages"]),
            ReportFigure("Participants", len(stats["messages_by_person"])),
            ReportFigure("Text messages", text_messages),
            ReportFigure("Characters", stats["total_characters"]),
            ReportFigure("Average length", average_length),
            *(counter.total_figure(stats) for counter in present_media),
        )

    @staticmethod
    def _people(
        stats: SummaryStats, present_media: tuple[MediaCounter, ...]
    ) -> tuple[PersonReport, ...]:
        total = stats["total_messages"]
        people = [
            PersonReport(
                name=name,
                messages=count,
                share_of_chat=count / total if total else 0.0,
                text_messages=stats["text_messages_by_person"].get(name, 0),
                characters=stats["char_by_person"].get(name, 0),
                longest_text=stats["longest_text_content"].get(name, ""),
                media=tuple(counter.person_figure(stats, name) for counter in present_media),
            )
            for name, count in stats["messages_by_person"].items()
        ]
        return tuple(sorted(people, key=lambda person: (-person.messages, person.name)))

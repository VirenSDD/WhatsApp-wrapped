from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from app.application.services import SummaryStats
from app.ui.report.report_figure import ReportFigure


@dataclass(frozen=True)
class MediaCounter:
    label: str
    total: Callable[[SummaryStats], int]
    by_person: Callable[[SummaryStats], dict[str, int]]

    def is_present(self, stats: SummaryStats) -> bool:
        return self.total(stats) > 0

    def total_figure(self, stats: SummaryStats) -> ReportFigure:
        return ReportFigure(self.label, self.total(stats))

    def person_figure(self, stats: SummaryStats, name: str) -> ReportFigure:
        return ReportFigure(self.label, self.by_person(stats).get(name, 0))


MEDIA_COUNTERS = (
    MediaCounter("Voice notes", lambda s: s["voice_total"], lambda s: s["voice_by_person"]),
    MediaCounter("Videos", lambda s: s["video_total"], lambda s: s["video_by_person"]),
    MediaCounter(
        "Video notes", lambda s: s["video_note_total"], lambda s: s["video_note_by_person"]
    ),
    MediaCounter("Photos", lambda s: s["photo_total"], lambda s: s["photo_by_person"]),
    MediaCounter("Stickers", lambda s: s["sticker_total"], lambda s: s["sticker_by_person"]),
)

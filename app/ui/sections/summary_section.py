from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from app.ui.components.figure_grid import FigureGrid
from app.ui.components.section_heading import SectionHeading
from app.ui.components.text_block import TextBlock
from app.ui.report.chat_report import ChatReport
from app.ui.report.highlight import Highlight


class SummarySection:
    def __init__(self, report: ChatReport, on_download: Callable[[], Awaitable[None]]) -> None:
        self._report = report
        self._on_download = on_download

    def render(self) -> None:
        report = self._report
        SectionHeading(
            f"{report.messaging_app} · {report.period}",
            report.chat_name,
            "Every figure and highlight covers the whole export, from the first message to the "
            "last.",
        ).render()
        FigureGrid(report.totals).render()
        with ui.element("section").classes("block").props('aria-labelledby="highlights-title"'):
            TextBlock("Highlights", tag="h3").props('id="highlights-title"')
            with ui.element("dl").classes("highlight-list"):
                for highlight in report.highlights:
                    self._render_highlight(highlight)
        with ui.element("div").classes("share-row"):
            ui.button("Download share card", on_click=self._on_download).props(
                "unelevated no-caps"
            ).classes("brand-button")
            TextBlock(
                "A 1080×1920 PNG with the five card highlights, ready for stories.",
                tag="span",
            ).classes("muted")

    @staticmethod
    def _render_highlight(highlight: Highlight) -> None:
        with ui.element("div").classes("highlight"):
            TextBlock(highlight.label, tag="dt").classes("eyebrow")
            with ui.element("dd"):
                TextBlock(highlight.holder, tag="span").classes("highlight__holder")
                if highlight.detail:
                    TextBlock(highlight.detail, tag="span").classes("highlight__detail")

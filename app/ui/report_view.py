from __future__ import annotations

from collections.abc import Awaitable, Callable

from nicegui import ui

from app.ui.report.chat_report import ChatReport
from app.ui.sections.people_section import PeopleSection
from app.ui.sections.report_section import ReportSection
from app.ui.sections.summary_section import SummarySection
from app.ui.sections.words_section import WordsSection
from app.ui.sections.years_section import YearsSection


class ReportView:
    def __init__(self, report: ChatReport, on_download: Callable[[], Awaitable[None]]) -> None:
        self._sections: tuple[tuple[str, ReportSection], ...] = (
            ("Summary", SummarySection(report, on_download)),
            ("By year", YearsSection(report)),
            ("By person", PeopleSection(report)),
            ("Words", WordsSection(report)),
        )

    def render(self) -> None:
        with ui.tabs().props("no-caps inline-label align=left").classes("report-tabs") as tabs:
            tab_items = [ui.tab(label) for label, _ in self._sections]
        with ui.tab_panels(tabs, value=tab_items[0], animated=False).classes("report-panels"):
            for tab, (_, section) in zip(tab_items, self._sections, strict=True):
                with ui.tab_panel(tab).classes("report-panel"):
                    section.render()

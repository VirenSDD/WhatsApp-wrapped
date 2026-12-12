from __future__ import annotations

from nicegui import ui

from app.ui.components.bar_list import BarList
from app.ui.components.figure_grid import FigureGrid
from app.ui.components.section_heading import SectionHeading
from app.ui.components.text_block import TextBlock
from app.ui.report.bar_item import BarItem
from app.ui.report.chat_report import ChatReport
from app.ui.report.person_report import PersonReport


class PeopleSection:
    def __init__(self, report: ChatReport) -> None:
        self._report = report

    def render(self) -> None:
        people = self._report.people
        SectionHeading(
            "By person",
            "Who said what",
            "Average length counts characters per text message; media are not included.",
        ).render()
        BarList(
            BarItem.series((person.name, person.messages) for person in people),
            caption="Messages per person",
        ).render()
        with ui.element("div").classes("person-list"):
            for person in people:
                self._render_person(person)

    @staticmethod
    def _render_person(person: PersonReport) -> None:
        with ui.element("article").classes("person"):
            with ui.element("header").classes("person__header"):
                TextBlock(person.name, tag="h3")
                TextBlock(f"{person.formatted_share} of messages", tag="span").classes("eyebrow")
            FigureGrid(person.figures, compact=True).render()
            if not person.longest_text:
                return
            with ui.element("details").classes("longest"):
                TextBlock(f"Longest message · {person.longest_length:,} characters", tag="summary")
                TextBlock(person.longest_text, tag="blockquote").classes("longest__text")

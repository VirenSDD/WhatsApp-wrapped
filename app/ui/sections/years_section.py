from __future__ import annotations

from app.ui.components.bar_list import BarList
from app.ui.components.section_heading import SectionHeading
from app.ui.components.text_block import TextBlock
from app.ui.report.chat_report import ChatReport


class YearsSection:
    def __init__(self, report: ChatReport) -> None:
        self._report = report

    def render(self) -> None:
        busiest = self._report.busiest_year
        lede = ""
        if busiest is not None and len(self._report.years) > 1:
            lede = (
                f"{busiest.label} was the busiest year, with {busiest.formatted_value} messages "
                f"({busiest.formatted_share} of the chat)."
            )
        SectionHeading("By year", "Messages per year", lede).render()
        if not self._report.years:
            TextBlock("No dated messages found.").classes("muted")
            return
        BarList(self._report.years, caption="Messages per year").render()

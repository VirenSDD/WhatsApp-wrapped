from __future__ import annotations

from app.ui.components.bar_list import BarList
from app.ui.components.section_heading import SectionHeading
from app.ui.components.text_block import TextBlock
from app.ui.report.chat_report import ChatReport


class WordsSection:
    def __init__(self, report: ChatReport) -> None:
        self._report = report

    def render(self) -> None:
        SectionHeading(
            "Vocabulary",
            "Most frequent words",
            "Common Spanish and English stopwords and words shorter than three letters are "
            "skipped.",
        ).render()
        if not self._report.words:
            TextBlock("No words to count.").classes("muted")
            return
        BarList(self._report.words, caption="Most frequent words", show_share=False).render()

from __future__ import annotations

from nicegui import ui

from app.ui.components.text_block import TextBlock


class SectionHeading:
    def __init__(self, eyebrow: str, title: str, lede: str = "") -> None:
        self._eyebrow = eyebrow
        self._title = title
        self._lede = lede

    def render(self) -> None:
        with ui.element("header").classes("section-heading"):
            TextBlock(self._eyebrow).classes("eyebrow")
            TextBlock(self._title, tag="h2")
            if self._lede:
                TextBlock(self._lede).classes("lede")

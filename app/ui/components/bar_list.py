from __future__ import annotations

from collections.abc import Iterable

from nicegui import ui

from app.ui.components.text_block import TextBlock
from app.ui.report.bar_item import BarItem

MIN_LABEL_WIDTH = 6
MAX_LABEL_WIDTH = 22


class BarList:
    def __init__(self, items: Iterable[BarItem], *, caption: str, show_share: bool = True) -> None:
        self._items = tuple(items)
        self._caption = caption
        self._show_share = show_share

    def render(self) -> None:
        with (
            ui.element("ol")
            .classes("bar-list")
            .props(f'aria-label="{self._caption}"')
            .style(f"--label-width: {self._label_width()}ch")
        ):
            for item in self._items:
                self._render_item(item)

    def _label_width(self) -> int:
        longest = max((len(item.label) for item in self._items), default=0)
        return min(max(longest + 2, MIN_LABEL_WIDTH), MAX_LABEL_WIDTH)

    def _render_item(self, item: BarItem) -> None:
        tooltip = f"{item.label}: {item.formatted_value} ({item.formatted_share} of total)"
        with (
            ui.element("li")
            .classes("bar-list__item")
            .style(f"--bar-share: {item.share_of_largest:.4f}")
            .tooltip(tooltip)
        ):
            TextBlock(item.label, tag="span").classes("bar-list__label")
            with ui.element("span").classes("bar-list__track").props('aria-hidden="true"'):
                ui.element("span").classes("bar-list__bar")
            value_text = item.formatted_value
            if self._show_share:
                value_text = f"{value_text} · {item.formatted_share}"
            TextBlock(value_text, tag="span").classes("bar-list__value")

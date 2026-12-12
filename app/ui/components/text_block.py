from __future__ import annotations

from nicegui.elements.mixins.text_element import TextElement


class TextBlock(TextElement):
    def __init__(self, text: str, *, tag: str = "p") -> None:
        super().__init__(text=text, tag=tag)

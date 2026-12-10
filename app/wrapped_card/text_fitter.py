from __future__ import annotations

from PIL import ImageFont

from app.wrapped_card.font_book import FontBook
from app.wrapped_card.font_face import FontFace


class TextFitter:
    ELLIPSIS = "…"

    def __init__(self, fonts: FontBook) -> None:
        self._fonts = fonts

    def fit_size(
        self, face: FontFace, text: str, max_width: int, size: int, min_size: int
    ) -> ImageFont.FreeTypeFont:
        while size > min_size and self._fonts.get(face, size, text).getlength(text) > max_width:
            size -= 2
        return self._fonts.get(face, size, text)

    def truncate(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> str:
        if font.getlength(text) <= max_width:
            return text
        trimmed = text
        while trimmed and font.getlength(trimmed + self.ELLIPSIS) > max_width:
            trimmed = trimmed[:-1]
        return trimmed.rstrip() + self.ELLIPSIS

    def wrap(
        self, text: str, font: ImageFont.FreeTypeFont, max_width: int, max_lines: int
    ) -> list[str]:
        lines: list[str] = []
        current = ""
        words = text.split()
        for index, word in enumerate(words):
            candidate = f"{current} {word}".strip()
            if font.getlength(candidate) <= max_width or not current:
                current = candidate
                continue
            if len(lines) == max_lines - 1:
                rest = " ".join([current, *words[index:]])
                return [*lines, self.truncate(rest, font, max_width)]
            lines.append(current)
            current = word
        if current:
            lines.append(self.truncate(current, font, max_width))
        return lines or [""]

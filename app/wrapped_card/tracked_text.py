from __future__ import annotations

from PIL import ImageDraw, ImageFont

from app.wrapped_card.brand_palette import Color


class TrackedText:
    def __init__(self, font: ImageFont.FreeTypeFont, tracking: float) -> None:
        self._font = font
        self._spacing = font.size * tracking

    def width(self, text: str) -> int:
        if not text:
            return 0
        advances = sum(self._font.getlength(character) for character in text)
        return round(advances + self._spacing * (len(text) - 1))

    def draw(
        self, draw: ImageDraw.ImageDraw, position: tuple[int, int], text: str, color: Color
    ) -> None:
        ascent = self._font.getmetrics()[0]
        self.draw_on_baseline(draw, (position[0], position[1] + ascent), text, color)

    def draw_on_baseline(
        self, draw: ImageDraw.ImageDraw, position: tuple[int, int], text: str, color: Color
    ) -> None:
        x, baseline = float(position[0]), position[1]
        for character in text:
            draw.text((x, baseline), character, font=self._font, fill=color, anchor="ls")
            x += self._font.getlength(character) + self._spacing

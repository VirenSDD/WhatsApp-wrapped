from __future__ import annotations

from PIL import ImageFont

MISSING_GLYPH_PROBE = "\U0010fffd"


class GlyphCoverage:
    def __init__(self, font: ImageFont.FreeTypeFont) -> None:
        self._font = font
        self._missing_signature = self._signature(MISSING_GLYPH_PROBE)
        self._known: dict[str, bool] = {}

    def covers(self, text: str) -> bool:
        return all(self._has_glyph(character) for character in text if not character.isspace())

    def _has_glyph(self, character: str) -> bool:
        if character not in self._known:
            self._known[character] = self._signature(character) != self._missing_signature
        return self._known[character]

    def _signature(self, character: str) -> tuple[tuple[int, int], bytes]:
        mask = self._font.getmask(character)
        return mask.size, bytes(mask)

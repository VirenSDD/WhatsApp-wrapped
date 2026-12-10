from __future__ import annotations

from PIL import ImageFont

from app.wrapped_card.font_face import FontFace
from app.wrapped_card.glyph_coverage import GlyphCoverage


class FontBook:
    def __init__(self, scale: int) -> None:
        self._scale = scale
        self._fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
        self._coverage: dict[FontFace, GlyphCoverage] = {}

    def get(self, face: FontFace, size: int, text: str = "") -> ImageFont.FreeTypeFont:
        brand_font = self._load(str(face.path), size, face.weight)
        if self._coverage_of(face).covers(text):
            return brand_font
        return self._load(str(face.fallback_path), size, None)

    def _coverage_of(self, face: FontFace) -> GlyphCoverage:
        if face not in self._coverage:
            self._coverage[face] = GlyphCoverage(self._load(str(face.path), 48, face.weight))
        return self._coverage[face]

    def _load(self, path: str, size: int, weight: int | None) -> ImageFont.FreeTypeFont:
        key = (f"{path}@{weight}", size)
        if key not in self._fonts:
            font = ImageFont.truetype(path, size=size * self._scale)
            if weight is not None:
                font.set_variation_by_axes([weight])
            self._fonts[key] = font
        return self._fonts[key]

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"


@dataclass(frozen=True)
class FontFace:
    path: Path
    weight: int | None
    fallback_path: Path

    @classmethod
    def display(cls) -> FontFace:
        return cls(
            FONTS_DIR / "Fraunces-Variable-Latin.woff2", 600, FONTS_DIR / "NotoSans-Bold.ttf"
        )

    @classmethod
    def body(cls) -> FontFace:
        return cls(
            FONTS_DIR / "Inter-Variable-Latin.woff2", 400, FONTS_DIR / "NotoSans-Regular.ttf"
        )

    @classmethod
    def body_medium(cls) -> FontFace:
        return cls(FONTS_DIR / "Inter-Variable-Latin.woff2", 500, FONTS_DIR / "NotoSans-Bold.ttf")

    @classmethod
    def label(cls) -> FontFace:
        return cls(
            FONTS_DIR / "JetBrainsMono-Variable-Latin.woff2",
            500,
            FONTS_DIR / "NotoSans-Regular.ttf",
        )

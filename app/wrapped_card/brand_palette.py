from __future__ import annotations

from dataclasses import dataclass

Color = tuple[int, int, int]


def hex_color(value: str) -> Color:
    digits = value.removeprefix("#")
    return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16))


@dataclass(frozen=True)
class BrandPalette:
    background: Color
    surface_accent: Color
    text: Color
    muted_text: Color
    border: Color
    brand: Color

    @classmethod
    def dark(cls) -> BrandPalette:
        return cls(
            background=hex_color("#0F0D0E"),
            surface_accent=hex_color("#3A1A1D"),
            text=hex_color("#F3EEEE"),
            muted_text=hex_color("#B8ADB1"),
            border=hex_color("#2E2629"),
            brand=hex_color("#FF6177"),
        )

    @classmethod
    def light(cls) -> BrandPalette:
        return cls(
            background=hex_color("#FBF8F8"),
            surface_accent=hex_color("#FEEFF0"),
            text=hex_color("#141012"),
            muted_text=hex_color("#4A4145"),
            border=hex_color("#E6DEE0"),
            brand=hex_color("#720122"),
        )

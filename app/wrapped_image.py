from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import TypedDict

from PIL import Image, ImageDraw, ImageFont

Color = tuple[int, int, int, int]
Box = tuple[int, int, int, int]

FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"


class WrappedStat(TypedDict):
    label: str
    value: str
    emoji: str


class WrappedPayload(TypedDict):
    messaging_app: str
    chat_name: str
    year: int
    user_initials: str
    stats: list[WrappedStat]


class RenderableText:
    UNRENDERABLE_CATEGORIES = frozenset({"So", "Cf", "Co", "Cs"})
    INVISIBLE_MODIFIERS = (range(0xFE00, 0xFE10), range(0x1F3FB, 0x1F400))
    REPEATED_SPACES = re.compile(r"\s{2,}")

    @classmethod
    def clean(cls, text: str) -> str:
        kept = "".join(character for character in text if cls._is_renderable(character))
        return cls.REPEATED_SPACES.sub(" ", kept).strip()

    @classmethod
    def clean_payload(cls, data: WrappedPayload) -> WrappedPayload:
        return {
            "messaging_app": cls.clean(data["messaging_app"]),
            "chat_name": cls.clean(data["chat_name"]),
            "year": data["year"],
            "user_initials": cls.clean(data["user_initials"]),
            "stats": [
                {
                    "label": cls.clean(stat["label"]),
                    "value": cls.clean(stat["value"]),
                    "emoji": stat["emoji"],
                }
                for stat in data["stats"]
            ],
        }

    @classmethod
    def _is_renderable(cls, character: str) -> bool:
        if any(ord(character) in modifiers for modifiers in cls.INVISIBLE_MODIFIERS):
            return False
        return unicodedata.category(character) not in cls.UNRENDERABLE_CATEGORIES


@dataclass(frozen=True)
class WrappedTheme:
    gradient: tuple[tuple[int, int, int], ...] = (
        (95, 33, 245),
        (253, 75, 146),
        (255, 168, 64),
    )
    text: Color = (255, 255, 255, 255)
    muted_text: Color = (255, 255, 255, 215)
    card_fill: Color = (255, 255, 255, 46)
    card_outline: Color = (255, 255, 255, 90)
    avatar_fill: Color = (255, 255, 255, 56)
    avatar_outline: Color = (255, 255, 255, 190)
    badge_fill: Color = (255, 255, 255, 64)
    regular_font: Path = FONTS_DIR / "NotoSans-Regular.ttf"
    bold_font: Path = FONTS_DIR / "NotoSans-Bold.ttf"


@dataclass(frozen=True)
class WrappedLayout:
    width: int = 1080
    height: int = 1920
    scale: int = 2
    margin: int = 64
    top: int = 110
    title_size: int = 84
    min_title_size: int = 40
    subtitle_size: int = 40
    subtitle_gap: int = 28
    avatar_gap: int = 56
    avatar_radius: int = 150
    avatar_outline: int = 6
    initials_size: int = 120
    cards_gap: int = 64
    card_spacing: int = 24
    card_max_height: int = 230
    card_radius: int = 40
    card_padding: int = 36
    badge_size: int = 96
    badge_text_size: int = 46
    label_size: int = 48
    value_size: int = 34
    value_line_gap: int = 8
    label_value_gap: int = 10
    bottom: int = 80


class FontBook:
    def __init__(self, theme: WrappedTheme, scale: int) -> None:
        self._theme = theme
        self._scale = scale
        self._cache: dict[tuple[bool, int], ImageFont.FreeTypeFont] = {}

    def get(self, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        key = (bold, size)
        if key not in self._cache:
            path = self._theme.bold_font if bold else self._theme.regular_font
            self._cache[key] = ImageFont.truetype(str(path), size=size * self._scale)
        return self._cache[key]


class TextFitter:
    ELLIPSIS = "…"

    def fit_size(
        self, fonts: FontBook, text: str, max_width: int, size: int, min_size: int, bold: bool
    ) -> ImageFont.FreeTypeFont:
        while size > min_size and fonts.get(size, bold).getlength(text) > max_width:
            size -= 2
        return fonts.get(size, bold)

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


class WrappedImageRenderer:
    def __init__(
        self, theme: WrappedTheme | None = None, layout: WrappedLayout | None = None
    ) -> None:
        self._theme = theme or WrappedTheme()
        self._layout = layout or WrappedLayout()
        self._fonts = FontBook(self._theme, self._layout.scale)
        self._fitter = TextFitter()

    def render(self, raw_data: WrappedPayload) -> BytesIO:
        data = RenderableText.clean_payload(raw_data)
        layout = self._layout
        size = (self._px(layout.width), self._px(layout.height))
        canvas = self._gradient(size)
        overlay = Image.new("RGBA", size, (0, 0, 0, 0))
        shapes = ImageDraw.Draw(overlay)

        header_bottom = self._header_height(data)
        avatar_center_y = header_bottom + self._px(layout.avatar_gap + layout.avatar_radius)
        self._draw_avatar_shape(shapes, avatar_center_y)
        cards_top = avatar_center_y + self._px(layout.avatar_radius + layout.cards_gap)
        card_boxes = self._card_boxes(cards_top, len(data["stats"]))
        for box in card_boxes:
            self._draw_card_shape(shapes, box)

        canvas = Image.alpha_composite(canvas, overlay)
        text = ImageDraw.Draw(canvas)
        self._draw_header(text, data)
        self._draw_initials(text, data["user_initials"], avatar_center_y)
        for box, stat in zip(card_boxes, data["stats"]):
            self._draw_card_text(text, box, stat)

        final = canvas.convert("RGB").resize(
            (layout.width, layout.height), Image.Resampling.LANCZOS
        )
        output = BytesIO()
        final.save(output, format="PNG")
        output.seek(0)
        return output

    def _px(self, value: int) -> int:
        return value * self._layout.scale

    def _content_width(self) -> int:
        return self._px(self._layout.width - 2 * self._layout.margin)

    def _gradient(self, size: tuple[int, int]) -> Image.Image:
        width, height = size
        colors = self._theme.gradient
        segments = len(colors) - 1
        strip = Image.new("RGBA", (1, height))
        for y in range(height):
            pos = y / max(height - 1, 1)
            idx = min(int(pos * segments), segments - 1)
            start, end = colors[idx], colors[idx + 1]
            t = pos * segments - idx
            strip.putpixel((0, y), tuple(int(s + (e - s) * t) for s, e in zip(start, end)) + (255,))
        return strip.resize((width, height), Image.Resampling.NEAREST)

    @staticmethod
    def _title(data: WrappedPayload) -> str:
        return f"Your {data['messaging_app']} Wrapped"

    def _title_font(self, data: WrappedPayload) -> ImageFont.FreeTypeFont:
        layout = self._layout
        return self._fitter.fit_size(
            self._fonts,
            self._title(data),
            self._content_width(),
            layout.title_size,
            layout.min_title_size,
            bold=True,
        )

    def _subtitle(self, data: WrappedPayload) -> tuple[str, ImageFont.FreeTypeFont]:
        font = self._fonts.get(self._layout.subtitle_size)
        suffix = f" · {data['year']}"
        name = self._fitter.truncate(
            f"Chat: {data['chat_name']}", font, self._content_width() - int(font.getlength(suffix))
        )
        return name + suffix, font

    def _header_height(self, data: WrappedPayload) -> int:
        title_box = self._title_font(data).getbbox(self._title(data), anchor="lt")
        subtitle, font = self._subtitle(data)
        subtitle_box = font.getbbox(subtitle, anchor="lt")
        return int(
            self._px(self._layout.top)
            + title_box[3]
            + self._px(self._layout.subtitle_gap)
            + subtitle_box[3]
        )

    def _draw_header(self, draw: ImageDraw.ImageDraw, data: WrappedPayload) -> None:
        center_x = self._px(self._layout.width) // 2
        top = self._px(self._layout.top)
        title = self._title(data)
        title_font = self._title_font(data)
        draw.text((center_x, top), title, font=title_font, fill=self._theme.text, anchor="mt")
        title_bottom = top + title_font.getbbox(title, anchor="lt")[3]
        subtitle, font = self._subtitle(data)
        draw.text(
            (center_x, title_bottom + self._px(self._layout.subtitle_gap)),
            subtitle,
            font=font,
            fill=self._theme.muted_text,
            anchor="mt",
        )

    def _draw_avatar_shape(self, draw: ImageDraw.ImageDraw, center_y: int) -> None:
        center_x = self._px(self._layout.width) // 2
        radius = self._px(self._layout.avatar_radius)
        draw.ellipse(
            (center_x - radius, center_y - radius, center_x + radius, center_y + radius),
            fill=self._theme.avatar_fill,
            outline=self._theme.avatar_outline,
            width=self._px(self._layout.avatar_outline),
        )

    def _draw_initials(self, draw: ImageDraw.ImageDraw, initials: str, center_y: int) -> None:
        center_x = self._px(self._layout.width) // 2
        max_width = int(self._px(self._layout.avatar_radius) * 1.4)
        font = self._fitter.fit_size(
            self._fonts, initials.upper(), max_width, self._layout.initials_size, 40, bold=True
        )
        draw.text(
            (center_x, center_y), initials.upper(), font=font, fill=self._theme.text, anchor="mm"
        )

    def _card_boxes(self, top: int, count: int) -> list[Box]:
        layout = self._layout
        if count == 0:
            return []
        spacing = self._px(layout.card_spacing)
        available = self._px(layout.height - layout.bottom) - top
        height = min(self._px(layout.card_max_height), (available - spacing * (count - 1)) // count)
        left = self._px(layout.margin)
        right = self._px(layout.width - layout.margin)
        return [
            (left, top + i * (height + spacing), right, top + i * (height + spacing) + height)
            for i in range(count)
        ]

    def _draw_card_shape(self, draw: ImageDraw.ImageDraw, box: Box) -> None:
        layout = self._layout
        draw.rounded_rectangle(
            box,
            radius=self._px(layout.card_radius),
            fill=self._theme.card_fill,
            outline=self._theme.card_outline,
            width=self._px(2),
        )
        badge = self._badge_box(box)
        draw.ellipse(badge, fill=self._theme.badge_fill)

    def _badge_box(self, box: Box) -> Box:
        size = self._px(self._layout.badge_size)
        left = box[0] + self._px(self._layout.card_padding)
        top = (box[1] + box[3] - size) // 2
        return (left, top, left + size, top + size)

    def _draw_card_text(self, draw: ImageDraw.ImageDraw, box: Box, stat: WrappedStat) -> None:
        layout = self._layout
        badge = self._badge_box(box)
        badge_font = self._fonts.get(layout.badge_text_size, bold=True)
        draw.text(
            ((badge[0] + badge[2]) // 2, (badge[1] + badge[3]) // 2),
            stat["label"][:1].upper(),
            font=badge_font,
            fill=self._theme.text,
            anchor="mm",
        )

        text_left = badge[2] + self._px(layout.card_padding) // 2 + self._px(12)
        max_width = box[2] - self._px(layout.card_padding) - text_left
        label_font = self._fonts.get(layout.label_size, bold=True)
        value_font = self._fonts.get(layout.value_size)
        label = self._fitter.truncate(stat["label"], label_font, max_width)
        lines = self._fitter.wrap(stat["value"], value_font, max_width, max_lines=2)

        label_height = label_font.getbbox("Hg", anchor="lt")[3]
        line_height = value_font.getbbox("Hg", anchor="lt")[3]
        line_step = line_height + self._px(layout.value_line_gap)
        block = label_height + self._px(layout.label_value_gap) + line_step * len(lines)
        block -= self._px(layout.value_line_gap)
        y = (box[1] + box[3] - block) // 2

        draw.text((text_left, y), label, font=label_font, fill=self._theme.text, anchor="lt")
        y += label_height + self._px(layout.label_value_gap)
        for line in lines:
            draw.text(
                (text_left, y), line, font=value_font, fill=self._theme.muted_text, anchor="lt"
            )
            y += line_step


def generate_wrapped_image(data: WrappedPayload) -> BytesIO:
    return WrappedImageRenderer().render(data)

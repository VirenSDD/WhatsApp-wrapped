from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from app.wrapped_card.award_icons import AwardIcons
from app.wrapped_card.brand_logo import BrandLogo
from app.wrapped_card.brand_palette import BrandPalette, Color
from app.wrapped_card.card_layout import CardLayout
from app.wrapped_card.font_book import FontBook
from app.wrapped_card.font_face import FontFace
from app.wrapped_card.line_art_painter import LineArtPainter
from app.wrapped_card.renderable_text import RenderableText
from app.wrapped_card.text_fitter import TextFitter
from app.wrapped_card.tracked_text import TrackedText
from app.wrapped_card.wrapped_payload import WrappedPayload, WrappedStat

Box = tuple[int, int, int, int]


class WrappedCardRenderer:
    BRAND_LABEL = "CHAT WRAPPED"
    REPOSITORY_LABEL = "github.com/VirenSDD/chat-wrapped"

    def __init__(
        self,
        palette: BrandPalette | None = None,
        layout: CardLayout | None = None,
        logo: BrandLogo | None = None,
    ) -> None:
        self._palette = palette or BrandPalette.dark()
        self._layout = layout or CardLayout()
        self._logo = logo or BrandLogo()
        self._fonts = FontBook(self._layout.scale)
        self._fitter = TextFitter(self._fonts)
        self._icons = AwardIcons()
        self._painter = LineArtPainter()

    @staticmethod
    def title(data: WrappedPayload) -> str:
        return f"Your {data['messaging_app']} Wrapped"

    def render(self, raw_data: WrappedPayload) -> BytesIO:
        data = RenderableText.clean_payload(raw_data)
        layout = self._layout
        canvas = Image.new(
            "RGB", (self._px(layout.width), self._px(layout.height)), self._palette.background
        )
        draw = ImageDraw.Draw(canvas)

        header_bottom = self._draw_header(draw, data)
        title_bottom = self._draw_title_block(draw, data, header_bottom)
        footer_rule = self._draw_footer(canvas, draw)
        self._draw_highlights(
            canvas,
            draw,
            data["stats"],
            top=title_bottom + self._px(layout.highlights_gap),
            bottom=footer_rule - self._px(layout.footer_rule_gap) // 2,
        )

        final = canvas.resize((layout.width, layout.height), Image.Resampling.LANCZOS)
        output = BytesIO()
        final.save(output, format="PNG")
        output.seek(0)
        return output

    def _px(self, value: float) -> int:
        return round(value * self._layout.scale)

    @property
    def _left(self) -> int:
        return self._px(self._layout.margin)

    @property
    def _right(self) -> int:
        return self._px(self._layout.width - self._layout.margin)

    def _rule(self, draw: ImageDraw.ImageDraw, y: int) -> None:
        draw.rectangle(
            (self._left, y, self._right, y + self._px(self._layout.rule_thickness) - 1),
            fill=self._palette.border,
        )

    def _tracked(self, size: int, text: str) -> TrackedText:
        return TrackedText(self._fonts.get(FontFace.label(), size, text), self._layout.tracking)

    @staticmethod
    def _line_height(font: ImageFont.FreeTypeFont) -> int:
        return int(font.getbbox("Hg", anchor="lt")[3])

    def _draw_header(self, draw: ImageDraw.ImageDraw, data: WrappedPayload) -> int:
        layout = self._layout
        top = self._px(layout.header_top)
        brand = self._tracked(layout.header_label_size, self.BRAND_LABEL)
        brand.draw(draw, (self._left, top), self.BRAND_LABEL, self._palette.muted_text)
        year = str(data["year"])
        year_text = self._tracked(layout.header_label_size, year)
        year_text.draw(
            draw, (self._right - year_text.width(year), top), year, self._palette.muted_text
        )
        label_font = self._fonts.get(FontFace.label(), layout.header_label_size)
        rule_y = top + self._line_height(label_font) + self._px(layout.header_rule_gap)
        self._rule(draw, rule_y)
        return rule_y + self._px(layout.rule_thickness)

    def _draw_title_block(self, draw: ImageDraw.ImageDraw, data: WrappedPayload, top: int) -> int:
        layout = self._layout
        eyebrow_top = top + self._px(layout.eyebrow_gap)
        eyebrow = self.title(data).upper()
        eyebrow_text = self._tracked(layout.eyebrow_size, eyebrow)
        eyebrow_text.draw(draw, (self._left, eyebrow_top), eyebrow, self._palette.brand)

        monogram_size = self._px(layout.monogram_size)
        monogram_box = (
            self._right - monogram_size,
            eyebrow_top,
            self._right,
            eyebrow_top + monogram_size,
        )
        self._draw_monogram(draw, monogram_box, data["user_initials"])

        eyebrow_font = self._fonts.get(FontFace.label(), layout.eyebrow_size, eyebrow)
        headline_top = eyebrow_top + self._line_height(eyebrow_font) + self._px(layout.headline_gap)
        headline_width = monogram_box[0] - self._px(layout.monogram_gap) - self._left
        headline_bottom = self._draw_headline(draw, data["chat_name"], headline_top, headline_width)
        return max(headline_bottom, monogram_box[3])

    def _draw_headline(self, draw: ImageDraw.ImageDraw, text: str, top: int, max_width: int) -> int:
        layout = self._layout
        font, lines = self._fit_headline(text, max_width)
        line_step = self._line_height(font) + self._px(layout.headline_line_gap)
        y = top
        for line in lines:
            draw.text((self._left, y), line, font=font, fill=self._palette.text, anchor="lt")
            y += line_step
        return y - self._px(layout.headline_line_gap)

    def _fit_headline(self, text: str, max_width: int) -> tuple[ImageFont.FreeTypeFont, list[str]]:
        layout = self._layout
        size = layout.headline_size
        while True:
            font = self._fonts.get(FontFace.display(), size, text)
            lines = self._fitter.wrap(text, font, max_width, layout.headline_max_lines)
            fits = not lines[-1].endswith(TextFitter.ELLIPSIS)
            if fits or size <= layout.headline_min_size:
                return font, lines
            size -= 4

    def _draw_monogram(self, draw: ImageDraw.ImageDraw, box: Box, initials: str) -> None:
        layout = self._layout
        draw.rounded_rectangle(
            box, radius=self._px(layout.monogram_radius), fill=self._palette.surface_accent
        )
        letters = initials.upper() or "?"
        max_width = int((box[2] - box[0]) * 0.72)
        font = self._fitter.fit_size(
            FontFace.display(), letters, max_width, layout.initials_size, 40
        )
        center = ((box[0] + box[2]) // 2, (box[1] + box[3]) // 2)
        draw.text(center, letters, font=font, fill=self._palette.brand, anchor="mm")

    def _draw_footer(self, canvas: Image.Image, draw: ImageDraw.ImageDraw) -> int:
        layout = self._layout
        logo_height = self._px(layout.logo_height)
        logo_bottom = self._px(layout.height - layout.footer_bottom)
        logo_top = logo_bottom - logo_height
        logo_left = self._right - self._logo.width_for_height(logo_height)
        self._logo.draw(canvas, (logo_left, logo_top), logo_height, self._palette.brand)

        label = self._tracked(layout.footer_label_size, self.REPOSITORY_LABEL)
        label_font = self._fonts.get(FontFace.label(), layout.footer_label_size)
        label_top = logo_bottom - self._line_height(label_font)
        label.draw(draw, (self._left, label_top), self.REPOSITORY_LABEL, self._palette.muted_text)

        rule_y = logo_top - self._px(layout.footer_rule_gap)
        self._rule(draw, rule_y)
        return rule_y

    def _draw_highlights(
        self,
        canvas: Image.Image,
        draw: ImageDraw.ImageDraw,
        stats: list[WrappedStat],
        top: int,
        bottom: int,
    ) -> None:
        if not stats:
            return
        row_height = min(self._px(self._layout.highlight_max_height), (bottom - top) // len(stats))
        for index, stat in enumerate(stats):
            row_top = top + index * row_height
            self._rule(draw, row_top)
            self._draw_highlight(
                canvas,
                draw,
                index + 1,
                stat,
                (self._left, row_top, self._right, row_top + row_height),
            )

    def _draw_highlight(
        self,
        canvas: Image.Image,
        draw: ImageDraw.ImageDraw,
        number: int,
        stat: WrappedStat,
        box: Box,
    ) -> None:
        layout = self._layout
        palette = self._palette
        text_left = box[0] + self._px(layout.number_column)
        text_right = self._draw_award_icon(canvas, stat["label"], box)
        max_width = text_right - text_left

        award_font = self._fonts.get(FontFace.display(), layout.award_size, stat["label"])
        award = self._fitter.truncate(stat["label"], award_font, max_width)
        holder_font = self._fitter.fit_size(
            FontFace.body_medium(),
            stat["holder"],
            max_width,
            layout.holder_size,
            layout.holder_min_size,
        )
        holder = self._fitter.truncate(stat["holder"], holder_font, max_width)
        detail_font = self._fonts.get(FontFace.body(), layout.detail_size, stat["detail"])
        detail = self._fitter.truncate(stat["detail"], detail_font, max_width)

        award_ascent = award_font.getmetrics()[0]
        award_height = self._line_height(award_font)
        block = award_height + self._px(layout.award_holder_gap) + self._line_height(holder_font)
        if detail:
            block += self._px(layout.holder_detail_gap) + self._line_height(detail_font)
        y = box[1] + self._px(layout.rule_thickness) + (box[3] - box[1] - block) // 2

        baseline = y + award_ascent
        number_label = f"{number:02d}"
        self._tracked(layout.number_size, number_label).draw_on_baseline(
            draw, (box[0], baseline), number_label, palette.brand
        )
        draw.text((text_left, baseline), award, font=award_font, fill=palette.text, anchor="ls")
        y += award_height + self._px(layout.award_holder_gap)
        holder_color: Color = palette.brand if detail else palette.muted_text
        draw.text((text_left, y), holder, font=holder_font, fill=holder_color, anchor="lt")
        if detail:
            y += self._line_height(holder_font) + self._px(layout.holder_detail_gap)
            draw.text(
                (text_left, y), detail, font=detail_font, fill=palette.muted_text, anchor="lt"
            )

    def _draw_award_icon(self, canvas: Image.Image, award: str, box: Box) -> int:
        layout = self._layout
        icon = self._icons.get(award)
        if icon is None:
            return box[2]
        size = self._px(layout.icon_size)
        left = box[2] - size
        top = box[1] + self._px(layout.rule_thickness) + (box[3] - box[1] - size) // 2
        self._painter.draw(
            canvas, icon, (left, top), size, layout.icon_stroke * layout.scale, self._palette.brand
        )
        return left - self._px(layout.icon_gap)


def generate_wrapped_image(data: WrappedPayload) -> BytesIO:
    return WrappedCardRenderer().render(data)

from __future__ import annotations

from collections import Counter

from PIL import Image

from app.wrapped_card.award_icons import AwardIcons
from app.wrapped_card.brand_logo import BrandLogo
from app.wrapped_card.brand_palette import BrandPalette, hex_color
from app.wrapped_card.font_book import FontBook
from app.wrapped_card.font_face import FONTS_DIR, FontFace
from app.wrapped_card.renderable_text import RenderableText
from app.wrapped_card.text_fitter import TextFitter
from app.wrapped_card.wrapped_card_renderer import WrappedCardRenderer, generate_wrapped_image
from app.wrapped_card.wrapped_payload import WrappedPayload


def _payload(
    chat_name: str = "Weekend Crew", holder: str = "Ana Ruiz", detail: str = "12 photos"
) -> WrappedPayload:
    return {
        "messaging_app": "WhatsApp",
        "chat_name": chat_name,
        "period": "2023–2024",
        "stats": [
            {"label": label, "holder": holder, "detail": detail}
            for label in ("Yapper", "Writer", "Sticky", "Photographer", "Texter")
        ],
    }


def _render(payload: WrappedPayload, renderer: WrappedCardRenderer | None = None) -> Image.Image:
    output = (renderer or WrappedCardRenderer()).render(payload)
    return Image.open(output).convert("RGB")


def test_renders_story_sized_png() -> None:
    image = Image.open(generate_wrapped_image(_payload()))

    assert image.format == "PNG"
    assert image.size == (1080, 1920)


def test_uses_the_brand_background_without_gradients() -> None:
    image = _render(_payload())
    background = hex_color("#0F0D0E")

    assert image.getpixel((5, 5)) == background
    assert image.getpixel((5, 1915)) == background
    assert image.getpixel((1075, 960)) == background


def test_draws_the_logo_in_the_brand_colour() -> None:
    image = _render(_payload())
    brand = hex_color("#FF6177")
    logo_corner = image.crop((800, 1720, 1000, 1840))

    brand_pixels = Counter(logo_corner.get_flattened_data())[brand]

    assert brand_pixels > 1000


def test_light_palette_follows_the_light_theme() -> None:
    image = _render(_payload(), WrappedCardRenderer(palette=BrandPalette.light()))

    assert image.getpixel((5, 5)) == hex_color("#FBF8F8")


def test_logo_keeps_its_aspect_ratio() -> None:
    logo = BrandLogo()

    assert 3.2 < logo.width_for_height(100) / 100 < 3.7


def test_bundled_fonts_are_present_with_licenses() -> None:
    for name in ("Fraunces", "Inter", "JetBrainsMono"):
        assert (FONTS_DIR / f"{name}-Variable-Latin.woff2").is_file()
        assert (FONTS_DIR / f"{name}-LICENSE").is_file()
    assert (FONTS_DIR / "NotoSans-Regular.ttf").is_file()


def test_falls_back_for_scripts_the_brand_fonts_lack() -> None:
    fonts = FontBook(scale=1)

    latin = fonts.get(FontFace.body(), 30, "Inés Ruiz")
    cyrillic = fonts.get(FontFace.body(), 30, "Мария")

    assert latin.getname()[0] == "Inter"
    assert cyrillic.getname()[0] == "Noto Sans"


def test_long_and_missing_values_still_render() -> None:
    payload = _payload(chat_name="A" * 300, holder="word " * 200, detail="detail " * 200)
    payload["stats"][0] = {"label": "Yapper", "holder": "No data", "detail": ""}

    image = _render(payload)

    assert image.size == (1080, 1920)


def test_wrap_limits_lines_and_width() -> None:
    fonts = FontBook(scale=1)
    fitter = TextFitter(fonts)
    font = fonts.get(FontFace.body(), 34)
    max_width = 600

    lines = fitter.wrap("lorem ipsum dolor " * 40, font, max_width, max_lines=2)

    assert len(lines) == 2
    assert lines[-1].endswith(TextFitter.ELLIPSIS)
    assert all(font.getlength(line) <= max_width for line in lines)


def test_drops_glyphs_the_fonts_cannot_draw() -> None:
    assert RenderableText.clean("Sam 🎸 Rivera 👍🏽 Cole ❤️") == "Sam Rivera Cole"
    assert RenderableText.clean("Inés 🎨 Ruiz · 12 photos") == "Inés Ruiz · 12 photos"


def test_title_names_the_messaging_app() -> None:
    payload = _payload()
    payload["messaging_app"] = "Telegram"

    assert WrappedCardRenderer.title(payload) == "Your Telegram Wrapped"


def test_every_award_has_an_icon() -> None:
    icons = AwardIcons()

    for award in ("Yapper", "Writer", "Sticky", "Photographer", "Texter"):
        drawing = icons.get(award)
        assert drawing
        assert all(0 <= x <= 100 and 0 <= y <= 100 for s in drawing for x, y in s.points)
    assert icons.get("Unknown") is None


def test_draws_award_icons_beside_the_highlights() -> None:
    image = _render(_payload())
    icon_column = image.crop((860, 560, 1000, 1700))

    brand_like = [
        pixel
        for pixel in icon_column.get_flattened_data()
        if isinstance(pixel, tuple) and pixel[0] > 180 and pixel[1] < 140
    ]

    assert len(brand_like) > 2000

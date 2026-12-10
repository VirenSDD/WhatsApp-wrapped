from __future__ import annotations

from PIL import Image

from app.wrapped_image import (
    FONTS_DIR,
    RenderableText,
    TextFitter,
    WrappedImageRenderer,
    WrappedPayload,
    generate_wrapped_image,
)


def _payload(
    chat_name: str = "WhatsApp Chat with Ana.txt", value: str = "Ana · 12 photos"
) -> WrappedPayload:
    return {
        "messaging_app": "WhatsApp",
        "chat_name": chat_name,
        "year": 2024,
        "user_initials": "AN",
        "stats": [
            {"label": label, "emoji": "💬", "value": value}
            for label in ("Yapper", "Writer", "Sticky", "Photographer", "Texter")
        ],
    }


def _render(payload: WrappedPayload) -> Image.Image:
    return Image.open(generate_wrapped_image(payload))


def test_renders_story_sized_png() -> None:
    image = _render(_payload())

    assert image.format == "PNG"
    assert image.size == (1080, 1920)
    assert image.mode == "RGB"


def test_bundled_fonts_are_present() -> None:
    assert (FONTS_DIR / "NotoSans-Regular.ttf").is_file()
    assert (FONTS_DIR / "NotoSans-Bold.ttf").is_file()


def test_cards_are_translucent_over_gradient() -> None:
    image = _render(_payload())
    pixels = list(image.get_flattened_data())
    pure_white = sum(1 for pixel in pixels if pixel == (255, 255, 255))

    assert pure_white / len(pixels) < 0.05


def test_long_texts_still_render() -> None:
    payload = _payload(chat_name="A" * 300, value="word " * 200)

    image = _render(payload)

    assert image.size == (1080, 1920)


def test_wrap_limits_lines_and_width() -> None:
    fitter = TextFitter()
    font = WrappedImageRenderer()._fonts.get(34)
    max_width = 600

    lines = fitter.wrap("lorem ipsum dolor " * 40, font, max_width, max_lines=2)

    assert len(lines) == 2
    assert lines[-1].endswith(TextFitter.ELLIPSIS)
    assert all(font.getlength(line) <= max_width for line in lines)


def test_drops_glyphs_the_bundled_font_cannot_draw() -> None:
    assert RenderableText.clean("Sam 🎸 Rivera 👍🏽 Cole ❤️") == "Sam Rivera Cole"
    assert RenderableText.clean("Inés 🎨 Ruiz · 12 photos") == "Inés Ruiz · 12 photos"


def test_title_names_the_messaging_app() -> None:
    payload = _payload()
    payload["messaging_app"] = "Telegram"

    assert WrappedImageRenderer._title(payload) == "Your Telegram Wrapped"

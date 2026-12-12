from __future__ import annotations

import hashlib
from pathlib import Path

from nicegui import app, ui

ASSETS_DIRECTORY = Path(__file__).resolve().parents[1] / "assets"
ASSETS_URL = "/brand-assets"
STYLESHEETS = ("tokens.css", "chat-wrapped.css")


class BrandTheme:
    _installed = False

    @classmethod
    def install(cls) -> None:
        if cls._installed:
            return
        app.add_static_files(ASSETS_URL, ASSETS_DIRECTORY)
        for stylesheet in STYLESHEETS:
            ui.add_head_html(
                f'<link rel="stylesheet" href="{cls._versioned_url("styles", stylesheet)}">',
                shared=True,
            )
        ui.add_head_html(
            f'<link rel="icon" type="image/svg+xml" href="{ASSETS_URL}/brand/viren-monogram.svg">',
            shared=True,
        )
        cls._installed = True

    @staticmethod
    def _versioned_url(folder: str, filename: str) -> str:
        content = (ASSETS_DIRECTORY / folder / filename).read_bytes()
        version = hashlib.sha256(content).hexdigest()[:12]
        return f"{ASSETS_URL}/{folder}/{filename}?v={version}"

    @staticmethod
    def logo_markup() -> str:
        return (ASSETS_DIRECTORY / "brand" / "viren-logo.svg").read_text(encoding="utf-8")

    @staticmethod
    def apply_to_page() -> None:
        ui.dark_mode(None)
        ui.query("body").classes("brand-page")

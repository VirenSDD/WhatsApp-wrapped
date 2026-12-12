from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import uvicorn
from fastapi import FastAPI
from nicegui import ui

from app.composition import build_chat_importer
from app.ui.brand_theme import BrandTheme
from app.ui.chat_wrapped_page import ChatWrappedPage

chat_importer = build_chat_importer()

fastapi_app = FastAPI()
app = fastapi_app

BrandTheme.install()


@ui.page("/")
def main_page() -> None:
    ChatWrappedPage(chat_importer).render()


ui.run_with(fastapi_app, title="Chat Wrapped")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

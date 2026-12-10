from __future__ import annotations

from pathlib import Path

import pytest

from app.application.chat_export import ChatExport
from app.composition import build_chat_importer
from app.domain.domain_error import DomainError
from app.domain.export_format import ExportFormat


def test_routes_a_whatsapp_text_export(tmp_path: Path) -> None:
    chat = tmp_path / "WhatsApp Chat with Ana.txt"
    chat.write_text("12/05/2024, 09:15 - Ana: Hola\n", encoding="utf-8")

    conversation = build_chat_importer().import_chat(ChatExport(name=chat.stem, files=(chat,)))

    assert conversation.export_format == ExportFormat.ANDROID
    assert conversation.export_format.messaging_app == "WhatsApp"


def test_routes_a_telegram_html_export(tmp_path: Path) -> None:
    page = tmp_path / "messages.html"
    page.write_text(
        '<div class="message default clearfix" id="message1"><div class="body">'
        '<div class="pull_right date details" title="14 June 2026, 22:37:54">22:37</div>'
        '<div class="from_name">Ana</div><div class="text">Hola</div></div></div>',
        encoding="utf-8",
    )

    conversation = build_chat_importer().import_chat(ChatExport(name="export", files=(page,)))

    assert conversation.export_format == ExportFormat.TELEGRAM
    assert conversation.export_format.messaging_app == "Telegram"


def test_rejects_unknown_exports(tmp_path: Path) -> None:
    archive = tmp_path / "chat.zip"
    archive.write_bytes(b"")

    with pytest.raises(DomainError, match="Unsupported chat export"):
        build_chat_importer().import_chat(ChatExport(name="chat", files=(archive,)))


def test_requires_at_least_one_file() -> None:
    with pytest.raises(DomainError):
        ChatExport(name="empty", files=())

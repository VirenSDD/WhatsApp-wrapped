from __future__ import annotations

from app.application.chat_importer import ChatImporter
from app.infrastructure.telegram_html_reader import TelegramHtmlReader
from app.infrastructure.whatsapp_markdown_reader import WhatsAppMarkdownReader
from app.infrastructure.whatsapp_text_reader import WhatsAppTextReader


def build_chat_importer() -> ChatImporter:
    return ChatImporter([WhatsAppTextReader(), WhatsAppMarkdownReader(), TelegramHtmlReader()])

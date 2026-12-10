from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from app.application.chat_export import ChatExport
from app.composition import build_chat_importer
from app.domain.domain_error import DomainError
from app.domain.export_format import ExportFormat
from app.infrastructure.whatsapp_markdown_reader import WhatsAppMarkdownReader

WEB_EXPORT = """# WhatsApp Chat Export: Weekend Crew 🔥
Export date: December 10, 2026 at 12:52 PM

---

## July 15, 2026

[12:27 PM] **You:** Look at this

[12:41 PM] **Ana Ruiz:**
> _You: Look at this_
Ha, great
and a second line

[12:44 PM] **You:** [Image]

[12:45 PM] **You:** [Image] What a view

[12:46 PM] **You:** [album message]

---

## July 16, 2026

[9:02 PM] **Ana Ruiz:** [Sticker]

[9:03 PM] **Ana Ruiz:** [Voice message]

[9:04 PM] **Ana Ruiz:** [Video]

[9:05 PM] __Ana Ruiz added Leo Gil__

[9:06 PM] **You:** _You deleted this message_

[9:07 PM] **Leo Gil:** Hi all
"""


def _write(tmp_path: Path, content: str, name: str = "chat.md") -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_reads_a_whatsapp_web_markdown_export(tmp_path: Path) -> None:
    conversation = WhatsAppMarkdownReader().parse(_write(tmp_path, WEB_EXPORT))

    assert conversation.chat_name == "Weekend Crew 🔥"
    assert conversation.export_format == ExportFormat.WEB
    assert conversation.year_counts == {2026: 8}
    assert conversation.text_messages == ["Look at this", "Ha, great\nand a second line", "Hi all"]

    you = conversation.participants["You"]
    assert you.message_count == 3
    assert you.photos == 2

    ana = conversation.participants["Ana Ruiz"]
    assert ana.message_count == 4
    assert ana.characters == len("Ha, great\nand a second line")
    assert ana.stickers == 1
    assert ana.voice_notes == 1
    assert ana.videos == 1


def test_uses_the_day_heading_and_the_twelve_hour_clock(tmp_path: Path) -> None:
    content = "# WhatsApp Chat Export: Pair\n\n## December 3, 2026\n\n[12:05 AM] **Ana:** Night\n"

    conversation = WhatsAppMarkdownReader().parse(_write(tmp_path, content))

    assert conversation.participants["Ana"].message_count == 1
    assert conversation.year_counts == {2026: 1}
    assert WhatsAppMarkdownReader._parse_day("December 3, 2026") == datetime(2026, 12, 3).date()


def test_falls_back_to_the_file_name_without_a_title(tmp_path: Path) -> None:
    content = "## July 15, 2026\n\n[9:00 AM] **Ana:** Hello\n"

    conversation = WhatsAppMarkdownReader().parse(_write(tmp_path, content, "family.md"))

    assert conversation.chat_name == "family"


def test_rejects_markdown_without_messages(tmp_path: Path) -> None:
    with pytest.raises(DomainError):
        WhatsAppMarkdownReader().parse(_write(tmp_path, "# Notes\n\nNothing here\n"))


def test_importer_routes_markdown_files_to_the_markdown_reader(tmp_path: Path) -> None:
    path = _write(tmp_path, WEB_EXPORT)

    conversation = build_chat_importer().import_chat(ChatExport("chat", (path,)))

    assert conversation.export_format == ExportFormat.WEB
    assert conversation.chat_name == "Weekend Crew 🔥"

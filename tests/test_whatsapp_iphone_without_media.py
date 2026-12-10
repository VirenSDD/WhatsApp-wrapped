from __future__ import annotations

from pathlib import Path

from app.infrastructure.whatsapp_text_reader import WhatsAppTextReader

LRM = "‎"


def test_counts_iphone_media_exported_without_files(tmp_path: Path) -> None:
    path = tmp_path / "_chat.txt"
    lines = [
        f"[13/12/2023, 13:21:47] Weekend Crew: {LRM}Messages and calls are end-to-end encrypted.",
        f"[13/12/2023, 13:22:00] Ana Ruiz: {LRM}image omitted",
        f"[13/12/2023, 13:23:00] Ana Ruiz: Look at this view {LRM}image omitted",
        f"[13/12/2023, 13:24:00] Ana Ruiz: {LRM}GIF omitted",
        f"[13/12/2023, 13:25:00] Leo Gil: {LRM}video omitted",
        f"[13/12/2023, 13:26:00] Leo Gil: Watch this {LRM}video omitted",
        f"[13/12/2023, 13:27:00] Leo Gil: {LRM}audio omitted",
        f"[13/12/2023, 13:28:00] Leo Gil: {LRM}sticker omitted",
        f"[13/12/2023, 13:29:00] Leo Gil: {LRM}document omitted",
        "[13/12/2023, 13:30:00] Leo Gil: I left the image omitted on purpose",
    ]
    path.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")

    conversation = WhatsAppTextReader().parse(path)

    ana = conversation.participants["Ana Ruiz"]
    assert ana.photos == 3
    assert ana.characters == 0

    leo = conversation.participants["Leo Gil"]
    assert leo.videos == 2
    assert leo.voice_notes == 1
    assert leo.stickers == 1
    assert leo.message_count == 6
    assert conversation.text_messages == ["I left the image omitted on purpose"]


def test_names_the_chat_after_the_group_in_an_iphone_export(tmp_path: Path) -> None:
    path = tmp_path / "_chat.txt"
    lines = [
        f"[13/12/2023, 13:21:47] Weekend Crew 🔥: {LRM}Messages and calls are end-to-end encrypted.",
        f"[13/12/2023, 13:21:47] Weekend Crew 🔥: {LRM}You created this group.",
        "[13/12/2023, 13:22:00] Ana Ruiz: Hello",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    conversation = WhatsAppTextReader().parse(path)

    assert conversation.chat_name == "Weekend Crew 🔥"
    assert set(conversation.participants) == {"Ana Ruiz"}


def test_keeps_a_meaningful_file_name(tmp_path: Path) -> None:
    path = tmp_path / "WhatsApp Chat with Ana.txt"
    path.write_text(
        f"[13/12/2023, 13:21:47] Ana: {LRM}Messages and calls are end-to-end encrypted.\n"
        "[13/12/2023, 13:22:00] Ana: Hello\n",
        encoding="utf-8",
    )

    assert WhatsAppTextReader().parse(path).chat_name == "WhatsApp Chat with Ana"

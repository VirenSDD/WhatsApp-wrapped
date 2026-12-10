from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.domain.export_format import ExportFormat
from app.infrastructure.whatsapp_text_reader import WhatsAppTextReader, parse_timestamp


def _write_chat(tmp_path: Path, filename: str, lines: list[str]) -> Path:
    path = tmp_path / filename
    # Add trailing newline so parser finalizes last message reliably
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_parse_android_chat(tmp_path: Path) -> None:
    path = _write_chat(
        tmp_path,
        "android_chat.txt",
        [
            "12/05/2024, 09:15 - Viren: Hola carlos carlos carlos",
            "12/05/2024, 09:16 - Carlos: <media omitted>",
            "12/05/2024, 09:17 - Viren: sticker omit ;)",
        ],
    )

    conversation = WhatsAppTextReader().parse(path)

    assert conversation.export_format == ExportFormat.ANDROID
    assert conversation.year_counts[2024] == 3
    assert conversation.text_messages == ["Hola carlos carlos carlos"]

    viren_participant = conversation.participants["Viren"]
    assert viren_participant.message_count == 2
    assert viren_participant.characters == 25
    assert viren_participant.longest_text == "Hola carlos carlos carlos"
    assert viren_participant.stickers == 1

    carlos_participant = conversation.participants["Carlos"]
    assert carlos_participant.message_count == 1
    assert carlos_participant.photos == 1
    assert carlos_participant.characters == 0


def test_parse_ios_chat(tmp_path: Path) -> None:
    path = _write_chat(
        tmp_path,
        "ios_chat.txt",
        [
            "[05/12/2024, 09:15:00] Alice: Hola Bob",
            "[05/12/2024, 09:16:00] Bob: <video note omitted>",
            "[05/12/2024, 09:17:00] Alice: Long note start",
            "still going strong",
        ],
    )

    conversation = WhatsAppTextReader().parse(path)

    assert conversation.export_format == ExportFormat.IOS
    assert conversation.year_counts[2024] == 3
    assert conversation.text_messages[1] == "Long note start\nstill going strong"

    alice = conversation.participants["Alice"]
    assert alice.message_count == 2
    assert alice.characters == len("Hola Bob") + len("Long note start\nstill going strong")
    assert alice.videos == 0

    bob = conversation.participants["Bob"]
    assert bob.videos == 1
    assert bob.video_notes == 0


def test_parse_whatsapp_web_chat(tmp_path: Path) -> None:
    path = _write_chat(
        tmp_path,
        "web_chat.txt",
        [
            "Messages and calls are end-to-end encrypted. No one outside of this chat can read them.",
            "[7/15/26, 12:27:30 PM] You: Look at this",
            "[7/15/26, 12:41:58 PM] Ana Ruiz: Ha, great",
            "and a second line",
            "[7/15/26, 12:44:20 PM] You: <image omitted>",
            "[7/16/26, 9:02:51 PM] Ana Ruiz: <sticker omitted>",
            "[7/16/26, 9:03:00 PM] Ana Ruiz: <voice message omitted>",
            "[7/16/26, 9:04:00 PM] Ana Ruiz: <video omitted>",
            "[7/16/26, 9:05:00 PM] You: <image omitted> Look at the view",
            "[7/16/26, 9:06:00 PM] You: <album message>",
            "[7/16/26, 9:07:00 PM] You: You deleted this message",
            "[12/3/26, 12:05:00 AM] Ana Ruiz: Night",
        ],
    )

    conversation = WhatsAppTextReader().parse(path)

    assert conversation.export_format == ExportFormat.IOS
    assert conversation.year_counts[2026] == 8
    assert conversation.text_messages == ["Look at this", "Ha, great\nand a second line", "Night"]

    you = conversation.participants["You"]
    assert you.message_count == 3
    assert you.photos == 2

    ana = conversation.participants["Ana Ruiz"]
    assert ana.message_count == 5
    assert ana.stickers == 1
    assert ana.voice_notes == 1
    assert ana.videos == 1


def test_reads_twelve_hour_times_and_month_first_dates() -> None:
    assert parse_timestamp("7/15/26", "12:27:30 PM", day_first=False) == datetime(
        2026, 7, 15, 12, 27, 30
    )
    assert parse_timestamp("12/3/26", "12:05 AM", day_first=False) == datetime(2026, 12, 3, 0, 5)
    assert parse_timestamp("05/12/2024", "21:15") == datetime(2024, 12, 5, 21, 15)


def test_detects_date_order_from_the_whole_chat(tmp_path: Path) -> None:
    month_first = _write_chat(
        tmp_path,
        "month_first.txt",
        ["[1/2/26, 9:00:00 AM] Ana: first", "[1/20/26, 9:00:00 AM] Ana: second"],
    )
    day_first = _write_chat(
        tmp_path,
        "day_first.txt",
        ["[1/2/2026, 09:00:00] Ana: first", "[20/2/2026, 09:00:00] Ana: second"],
    )

    month_first_chat = WhatsAppTextReader().parse(month_first)
    day_first_chat = WhatsAppTextReader().parse(day_first)

    assert month_first_chat.participants["Ana"].message_count == 2
    assert day_first_chat.participants["Ana"].message_count == 2
    assert month_first_chat.year_counts == {2026: 2}
    assert day_first_chat.year_counts == {2026: 2}

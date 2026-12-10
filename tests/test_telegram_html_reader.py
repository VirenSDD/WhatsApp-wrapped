from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from app.application.chat_export import ChatExport
from app.domain.domain_error import DomainError
from app.domain.export_format import ExportFormat
from app.infrastructure.telegram_html_reader import TelegramHtmlReader, parse_telegram_timestamp

PAGE_HEADER = """
<div class="page_header chat_header"><div class="content bubble"><div class="body">
<div class="name bold">Book club</div>
<div class="subtitle details">3 members</div>
</div></div></div>
"""


def _message(
    message_id: int,
    body: str,
    *,
    sender: str | None = None,
    date: str = "14 June 2026, 22:37:54",
) -> str:
    joined = " joined" if sender is None else ""
    sender_block = f'<div class="from_name">\n{sender}\n</div>' if sender else ""
    return f"""
<div class="message default clearfix{joined}" id="message{message_id}">
<div class="pull_left userpic_wrap"><img class="userpic" src="photos/author_1.jpg"/></div>
<div class="body">
<div class="pull_right date details" title="{date}">22:37</div>
{sender_block}
{body}
</div>
</div>
"""


def _text(content: str) -> str:
    return f'<div class="text">\n{content}\n</div>'


def _page(*messages: str, header: bool = True) -> str:
    return (
        "<html><body><div class='page_wrap'>"
        + (PAGE_HEADER if header else "")
        + '<div class="page_body chat_page"><div class="history">'
        + "".join(messages)
        + "</div></div></div></body></html>"
    )


def _export(tmp_path: Path, pages: dict[str, str]) -> ChatExport:
    files = []
    for name, html in pages.items():
        path = tmp_path / name
        path.write_text(html, encoding="utf-8")
        files.append(path)
    return ChatExport(name="upload", files=tuple(files))


def test_counts_text_and_every_media_kind(tmp_path: Path) -> None:
    export = _export(
        tmp_path,
        {
            "messages.html": _page(
                _message(1, _text("Hola &amp; bienvenidos<br>segunda línea"), sender="Ana"),
                _message(
                    2,
                    '<div class="media_wrap clearfix"><a class="media clearfix pull_left '
                    'block_link media_voice_message" href="voice_messages/a.ogg">'
                    '<div class="body"><div class="title bold">Voice message</div></div>'
                    "</a></div>",
                    sender="Luis",
                ),
                _message(
                    3,
                    '<div class="media_wrap clearfix"><a class="video_file_wrap clearfix '
                    'pull_left round" href="round_video_messages/a.mp4"></a></div>',
                ),
                _message(
                    4,
                    '<div class="media_wrap clearfix"><a class="video_file_wrap clearfix '
                    'pull_left" href="video_files/a.mp4"></a></div>',
                ),
                _message(
                    5,
                    '<div class="media_wrap clearfix"><a class="photo_wrap clearfix pull_left" '
                    'href="photos/a.jpg"><img class="photo" src="photos/a.jpg"/></a></div>'
                    + _text("caption is not counted as text"),
                ),
                _message(
                    6,
                    '<a class="sticker_wrap clearfix pull_left" href="stickers/a.webp">'
                    '<img class="sticker" src="stickers/a.webp"></a>',
                ),
                _message(
                    7,
                    '<div class="media_wrap clearfix"><a class="media clearfix pull_left '
                    'block_link media_location" href="#"></a></div>',
                ),
            )
        },
    )

    conversation = TelegramHtmlReader().read(export)

    assert conversation.export_format == ExportFormat.TELEGRAM
    assert conversation.chat_name == "Book club"
    assert conversation.text_messages == ["Hola & bienvenidos\nsegunda línea"]

    ana = conversation.participants["Ana"]
    assert ana.message_count == 1
    assert ana.characters == len("Hola & bienvenidos\nsegunda línea")

    luis = conversation.participants["Luis"]
    assert luis.message_count == 6
    assert luis.voice_notes == 1
    assert luis.video_notes == 1
    assert luis.videos == 1
    assert luis.photos == 1
    assert luis.stickers == 1
    assert luis.characters == 0


def test_joined_messages_keep_the_previous_sender_across_pages(tmp_path: Path) -> None:
    export = _export(
        tmp_path,
        {
            "messages10.html": _page(_message(30, _text("page ten")), header=False),
            "messages2.html": _page(_message(20, _text("page two")), header=False),
            "messages.html": _page(
                _message(10, _text("first"), sender="Ana"),
                _message(11, _text("second"), sender="Luis"),
            ),
        },
    )

    conversation = TelegramHtmlReader().read(export)

    assert conversation.text_messages == ["first", "second", "page two", "page ten"]
    assert conversation.participants["Luis"].message_count == 3


def test_service_messages_are_ignored(tmp_path: Path) -> None:
    service = (
        '<div class="message service" id="message5"><div class="body details">'
        "Ana pinned a message</div></div>"
    )
    export = _export(
        tmp_path,
        {"messages.html": _page(service, _message(6, _text("hi"), sender="Ana"))},
    )

    conversation = TelegramHtmlReader().read(export)

    assert sum(p.message_count for p in conversation.participants.values()) == 1


def test_forwarded_author_does_not_replace_the_sender(tmp_path: Path) -> None:
    forwarded = (
        '<div class="forwarded body"><div class="from_name">Original Author '
        '<span class="date details" title="01.01.2020 10:00:00">01.01.2020</span></div>'
        + _text("shared news")
        + "</div>"
    )
    export = _export(tmp_path, {"messages.html": _page(_message(1, forwarded, sender="Ana"))})

    conversation = TelegramHtmlReader().read(export)

    assert list(conversation.participants) == ["Ana"]
    assert conversation.year_counts[2026] == 1


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("14 June 2026, 22:37:54", datetime(2026, 6, 14, 22, 37, 54)),
        ("10.12.2025 10:33:12 UTC+01:00", datetime(2025, 12, 10, 10, 33, 12)),
    ],
)
def test_parses_macos_and_desktop_timestamps(title: str, expected: datetime) -> None:
    assert parse_telegram_timestamp(title) == expected


def test_rejects_unknown_timestamps() -> None:
    with pytest.raises(DomainError):
        parse_telegram_timestamp("yesterday")

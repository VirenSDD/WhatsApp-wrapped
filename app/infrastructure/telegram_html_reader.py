from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

from app.application.chat_export import ChatExport
from app.application.chat_export_reader import ChatExportReader
from app.domain.chat_message import ChatMessage
from app.domain.conversation import Conversation
from app.domain.conversation_builder import ConversationBuilder
from app.domain.domain_error import DomainError
from app.domain.export_format import ExportFormat
from app.domain.participant import MessageKind

PAGE_NUMBER_RE = re.compile(r"(\d+)$")
TIMESTAMP_PATTERNS = ("%d %B %Y, %H:%M:%S", "%d.%m.%Y %H:%M:%S")


@dataclass(frozen=True)
class MediaMarker:
    required_classes: frozenset[str]
    kind: MessageKind

    def matches(self, classes: frozenset[str]) -> bool:
        return self.required_classes <= classes


MEDIA_MARKERS = (
    MediaMarker(frozenset({"media_voice_message"}), MessageKind.VOICE),
    MediaMarker(frozenset({"video_file_wrap", "round"}), MessageKind.VIDEO_NOTE),
    MediaMarker(frozenset({"video_file_wrap"}), MessageKind.VIDEO),
    MediaMarker(frozenset({"photo_wrap"}), MessageKind.PHOTO),
    MediaMarker(frozenset({"sticker_wrap"}), MessageKind.STICKER),
    MediaMarker(frozenset({"animated_wrap"}), MessageKind.OTHER_MEDIA),
    MediaMarker(frozenset({"media"}), MessageKind.OTHER_MEDIA),
)


def parse_telegram_timestamp(title: str) -> datetime:
    candidate = title.split(" UTC", 1)[0].strip()
    for pattern in TIMESTAMP_PATTERNS:
        try:
            return datetime.strptime(candidate, pattern)
        except ValueError:
            continue
    raise DomainError(f"Unrecognized Telegram date format: {title}")


@dataclass
class RawTelegramMessage:
    sender: str | None = None
    sent_at: datetime | None = None
    kind: MessageKind | None = None
    text_parts: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "".join(self.text_parts).strip()

    def mark_media(self, classes: frozenset[str]) -> None:
        if self.kind is not None:
            return
        for marker in MEDIA_MARKERS:
            if marker.matches(classes):
                self.kind = marker.kind
                return


class TelegramPageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.chat_title: str | None = None
        self.messages: list[RawTelegramMessage] = []
        self._depth = 0
        self._message: RawTelegramMessage | None = None
        self._message_depth = 0
        self._capture: list[str] | None = None
        self._capture_depth = 0
        self._capturing_title = False
        self._sender_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = frozenset((attributes.get("class") or "").split())
        if tag == "br" and self._capture is not None:
            self._capture.append("\n")
            return
        if tag != "div":
            if self._message is not None:
                self._message.mark_media(classes)
            return
        self._depth += 1
        if self._message is None:
            self._open_outside_message(classes)
            return
        self._open_inside_message(classes, attributes)

    def handle_endtag(self, tag: str) -> None:
        if tag != "div":
            return
        if self._capture is not None and self._depth == self._capture_depth:
            self._close_capture()
        if self._message is not None and self._depth == self._message_depth:
            self.messages.append(self._message)
            self._message = None
        self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._capture is not None:
            self._capture.append(data)

    def _open_outside_message(self, classes: frozenset[str]) -> None:
        if {"message", "default"} <= classes:
            self._message = RawTelegramMessage()
            self._message_depth = self._depth
        elif {"name", "bold"} <= classes and self.chat_title is None:
            self._start_capture([], title=True)

    def _open_inside_message(
        self, classes: frozenset[str], attributes: dict[str, str | None]
    ) -> None:
        assert self._message is not None
        if "date" in classes and attributes.get("title"):
            if self._message.sent_at is None:
                self._message.sent_at = parse_telegram_timestamp(attributes["title"] or "")
        elif "from_name" in classes and self._message.sender is None:
            self._sender_parts = []
            self._start_capture(self._sender_parts)
        elif "text" in classes:
            self._start_capture(self._message.text_parts)
        else:
            self._message.mark_media(classes)

    def _start_capture(self, target: list[str], *, title: bool = False) -> None:
        self._capture = target
        self._capture_depth = self._depth
        self._capturing_title = title

    def _close_capture(self) -> None:
        captured = "".join(self._capture or []).strip()
        if self._capturing_title:
            self.chat_title = captured
        elif self._message is not None and self._capture is self._sender_parts:
            self._message.sender = captured
        self._capture = None
        self._capturing_title = False


class TelegramHtmlReader(ChatExportReader):
    def supports(self, export: ChatExport) -> bool:
        return export.all_have_suffix(".html")

    def read(self, export: ChatExport) -> Conversation:
        builder = ConversationBuilder()
        chat_title: str | None = None
        last_sender: str | None = None
        for page in self._pages_in_order(export.files):
            chat_title = chat_title or page.chat_title
            for raw in page.messages:
                last_sender = raw.sender or last_sender
                builder.add(self._to_message(raw, last_sender))
        return builder.build(
            chat_name=chat_title or export.name, export_format=ExportFormat.TELEGRAM
        )

    def _pages_in_order(self, files: tuple[Path, ...]) -> Iterator[TelegramPageParser]:
        for path in sorted(files, key=self._page_number):
            parser = TelegramPageParser()
            parser.feed(path.read_text(encoding="utf-8"))
            parser.close()
            yield parser

    @staticmethod
    def _to_message(raw: RawTelegramMessage, sender: str | None) -> ChatMessage:
        if sender is None or raw.sent_at is None:
            raise DomainError("Telegram message without sender or date")
        return ChatMessage(
            sender=sender,
            sent_at=raw.sent_at,
            kind=raw.kind or MessageKind.TEXT,
            text=raw.text,
        )

    @staticmethod
    def _page_number(path: Path) -> int:
        match = PAGE_NUMBER_RE.search(path.stem)
        return int(match.group(1)) if match else 1

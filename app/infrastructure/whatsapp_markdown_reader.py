from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from app.application.chat_export import ChatExport
from app.application.chat_export_reader import ChatExportReader
from app.domain.chat_message import ChatMessage
from app.domain.conversation import Conversation
from app.domain.conversation_builder import ConversationBuilder
from app.domain.domain_error import DomainError
from app.domain.export_format import ExportFormat
from app.domain.participant import MessageKind
from app.infrastructure.whatsapp_clock import TIME_PATTERN, WhatsAppClock

TITLE_RE = re.compile(r"^#\s+WhatsApp Chat Export:\s*(.+?)\s*$")
DAY_RE = re.compile(r"^##\s+(.+?)\s*$")
MESSAGE_RE = re.compile(rf"^\[{TIME_PATTERN}\]\s+\*\*(.+?):\*\*\s?(.*)$")
NOTICE_RE = re.compile(rf"^\[{TIME_PATTERN}\]\s+(?!\*\*)\S.*$")
PLACEHOLDER_RE = re.compile(r"^\[([^\]]+)\]")
DAY_FORMATS = ("%B %d, %Y", "%d %B %Y", "%B %d %Y", "%Y-%m-%d")
PLACEHOLDER_KINDS = {
    "image": MessageKind.PHOTO,
    "gif": MessageKind.PHOTO,
    "video": MessageKind.VIDEO,
    "video note": MessageKind.VIDEO_NOTE,
    "voice message": MessageKind.VOICE,
    "audio": MessageKind.VOICE,
    "sticker": MessageKind.STICKER,
    "document": MessageKind.OTHER_MEDIA,
    "contact card": MessageKind.OTHER_MEDIA,
    "location": MessageKind.OTHER_MEDIA,
}
SKIPPED_PLACEHOLDERS = frozenset({"album", "album message"})
DELETED_TEXTS = frozenset({"you deleted this message", "this message was deleted"})


@dataclass
class MarkdownMessage:
    sender: str
    sent_at: datetime
    lines: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(self.lines).strip()


class WhatsAppMarkdownReader(ChatExportReader):
    def supports(self, export: ChatExport) -> bool:
        return len(export.files) == 1 and export.all_have_suffix(".md")

    def read(self, export: ChatExport) -> Conversation:
        return self.parse(export.files[0], chat_name=export.name)

    def parse(self, path: Path, chat_name: str | None = None) -> Conversation:
        builder = ConversationBuilder()
        title: str | None = None
        day: date | None = None
        current: MarkdownMessage | None = None
        found_message = False

        with path.open("r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.rstrip("\r\n").lstrip("﻿")
                stripped = line.strip()

                title_match = TITLE_RE.match(stripped)
                if title_match and title is None and not found_message:
                    title = title_match.group(1)
                    continue

                day_match = DAY_RE.match(stripped)
                if day_match:
                    parsed_day = self._parse_day(day_match.group(1))
                    if parsed_day is not None:
                        self._flush(builder, current)
                        current = None
                        day = parsed_day
                        continue

                message_match = MESSAGE_RE.match(stripped)
                if message_match:
                    if day is None:
                        raise DomainError("WhatsApp Markdown export has a message before any date")
                    self._flush(builder, current)
                    clock = WhatsAppClock.parse(message_match.group(1))
                    current = MarkdownMessage(
                        sender=message_match.group(2).strip(),
                        sent_at=datetime.combine(day, clock),
                        lines=[message_match.group(3)],
                    )
                    found_message = True
                    continue

                if NOTICE_RE.match(stripped):
                    self._flush(builder, current)
                    current = None
                    continue

                if current is None or not stripped or stripped == "---":
                    continue
                if stripped.startswith(">"):
                    continue
                current.lines.append(stripped)

        self._flush(builder, current)
        if not found_message:
            raise DomainError("No messages found in the WhatsApp Markdown export")
        return builder.build(
            chat_name=title or chat_name or path.stem, export_format=ExportFormat.WEB
        )

    def _flush(self, builder: ConversationBuilder, pending: MarkdownMessage | None) -> None:
        if pending is None:
            return
        text = pending.text
        if self._is_deleted(text):
            return
        placeholder = PLACEHOLDER_RE.match(text)
        name = placeholder.group(1).strip().lower() if placeholder else ""
        if name in SKIPPED_PLACEHOLDERS:
            return
        kind = PLACEHOLDER_KINDS.get(name, MessageKind.TEXT)
        builder.add(
            ChatMessage(sender=pending.sender, sent_at=pending.sent_at, kind=kind, text=text)
        )

    @staticmethod
    def _is_deleted(text: str) -> bool:
        return text.strip("_*‎ ").lower() in DELETED_TEXTS

    @staticmethod
    def _parse_day(text: str) -> date | None:
        for pattern in DAY_FORMATS:
            try:
                return datetime.strptime(text, pattern).date()
            except ValueError:
                continue
        return None

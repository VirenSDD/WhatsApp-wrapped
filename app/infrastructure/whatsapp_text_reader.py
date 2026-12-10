from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from re import Match

from app.application.chat_export import ChatExport
from app.application.chat_export_reader import ChatExportReader
from app.domain.chat_message import ChatMessage
from app.domain.conversation import Conversation
from app.domain.conversation_builder import ConversationBuilder
from app.domain.domain_error import DomainError
from app.domain.participant import MessageKind
from app.infrastructure.whatsapp_clock import TIME_PATTERN, WhatsAppClock

DATE_PATTERN = r"(\d{1,2}/\d{1,2}/\d{2,4})"
IOS_TIMESTAMP_RE = re.compile(rf"^\s*\[{DATE_PATTERN},\s+{TIME_PATTERN}\]\s+(.*)")
ANDROID_TIMESTAMP_RE = re.compile(rf"^\s*{DATE_PATTERN},\s+{TIME_PATTERN}\s+-\s+(.*)")

MEDIA_PLACEHOLDER = "<media omitted>"
PLACEHOLDER_KINDS = (
    ("image", MessageKind.PHOTO),
    ("gif", MessageKind.PHOTO),
    ("video", MessageKind.VIDEO),
    ("voice message", MessageKind.VOICE),
    ("sticker", MessageKind.STICKER),
    ("document", MessageKind.OTHER_MEDIA),
    ("contact card", MessageKind.OTHER_MEDIA),
)
VIDEO_NOTE_PLACEHOLDER = "video note omitted"
VOICE_ONCE_PLACEHOLDER = "<view once voice message omitted>"
FILE_ATTACHMENT_RE = re.compile(
    r"([A-Za-z0-9_-]+)\.([A-Za-z0-9]+)\s+\(file attached\)", re.IGNORECASE
)
ATTACHED_TAG_RE = re.compile(r"<attached:\s*[^>]+\.(\w+)>", re.IGNORECASE)
GENERIC_CHAT_NAMES = frozenset({"chat"})
ENCRYPTION_NOTICE = "messages and calls are end-to-end encrypted"
SYSTEM_TEXT_MARKERS = (
    "messages and calls are end-to-end encrypted",
    "created this group",
    "added you",
    "changed this group's icon",
    "changed this group's description",
    "changed the subject",
    "changed this group's subject",
    "joined using this group's invite link",
    "pinned a message",
    "you deleted this message",
    "this message was deleted",
    "<album message>",
)
ATTACHMENT_KINDS_BY_EXTENSION = {
    "opus": MessageKind.VOICE,
    "mp4": MessageKind.VIDEO,
    "mov": MessageKind.VIDEO,
    "m4v": MessageKind.VIDEO,
    "jpg": MessageKind.PHOTO,
    "jpeg": MessageKind.PHOTO,
    "png": MessageKind.PHOTO,
    "gif": MessageKind.PHOTO,
    "webp": MessageKind.STICKER,
    "sticker": MessageKind.STICKER,
}


def parse_timestamp(date_str: str, time_str: str, day_first: bool = True) -> datetime:
    first, second, year = (int(part) for part in date_str.split("/"))
    day, month = (first, second) if day_first else (second, first)
    if year < 100:
        year += 2000
    try:
        clock = WhatsAppClock.parse(time_str)
        return datetime(year, month, day, clock.hour, clock.minute, clock.second)
    except ValueError as error:
        raise ValueError(f"Unrecognized date format: {date_str} {time_str}") from error


@dataclass
class PendingMessage:
    sender: str
    text: str
    sent_at: datetime
    export_format: str | None

    def append_line(self, line: str) -> None:
        self.text = f"{self.text}\n{line}"


class WhatsAppTextReader(ChatExportReader):
    def supports(self, export: ChatExport) -> bool:
        return len(export.files) == 1 and export.all_have_suffix(".txt")

    def read(self, export: ChatExport) -> Conversation:
        return self.parse(export.files[0], chat_name=export.name)

    def parse(self, path: Path, chat_name: str | None = None) -> Conversation:
        builder = ConversationBuilder()
        current: PendingMessage | None = None
        export_format: str | None = None
        last_timestamp: datetime | None = None

        with path.open("r", encoding="utf-8") as handle:
            lines = [
                raw_line.rstrip("\n").lstrip("\ufeff\u200e").strip("\ufeff") for raw_line in handle
            ]
        day_first = self._detect_day_first(lines)

        for normalized in lines:
            match, matched_format = self._match_timestamp(normalized, export_format)

            if match:
                timestamp = parse_timestamp(match.group(1), match.group(2), day_first)
                start_new = self._should_start_new(
                    timestamp, matched_format, export_format, last_timestamp
                )
                rest = match.group(3)
                if start_new:
                    if current:
                        builder.add(self._to_message(current, export_format))
                    if matched_format and not export_format:
                        export_format = matched_format
                    last_timestamp = timestamp
                    current = self._start_message(rest, timestamp, matched_format or export_format)
                    continue
            if current:
                addition = normalized.strip()
                if addition:
                    current.append_line(addition)

        if current:
            builder.add(self._to_message(current, export_format))

        if not export_format:
            raise DomainError("Unable to determine export format from chat transcript")

        name = chat_name or path.stem
        if name.strip("_ ").lower() in GENERIC_CHAT_NAMES:
            name = self._name_from_encryption_notice(lines) or name
        return builder.build(chat_name=name, export_format=export_format)

    def _name_from_encryption_notice(self, lines: list[str]) -> str | None:
        for line in lines:
            match, _ = self._match_timestamp(line, None)
            if match is None or ":" not in match.group(3):
                continue
            sender, text = match.group(3).split(":", 1)
            if ENCRYPTION_NOTICE in text.lower():
                return sender.strip() or None
            return None
        return None

    def _start_message(
        self, rest: str, timestamp: datetime, export_format: str | None
    ) -> PendingMessage | None:
        if ":" not in rest:
            return None
        sender_part, message_part = rest.split(":", 1)
        text = message_part.strip()
        if self._is_system_text(text):
            return None
        return PendingMessage(
            sender=sender_part.strip(), text=text, sent_at=timestamp, export_format=export_format
        )

    def _to_message(self, pending: PendingMessage, export_format: str | None) -> ChatMessage:
        format_hint = pending.export_format or export_format
        return ChatMessage(
            sender=pending.sender,
            sent_at=pending.sent_at,
            kind=self._classify_message(pending.text, format_hint),
            text=pending.text,
        )

    def _match_timestamp(
        self, line: str, export_format: str | None
    ) -> tuple[Match[str] | None, str | None]:
        match: Match[str] | None = None
        matched_format: str | None = None
        if export_format in (None, "ios"):
            match = IOS_TIMESTAMP_RE.match(line)
            if match:
                matched_format = "ios"
        if match is None and export_format in (None, "android"):
            match = ANDROID_TIMESTAMP_RE.match(line)
            if match:
                matched_format = "android"
        return match, matched_format

    def _detect_day_first(self, lines: list[str]) -> bool:
        twelve_hour = False
        for line in lines:
            match, _ = self._match_timestamp(line, None)
            if match is None:
                continue
            first, second, _year = (int(part) for part in match.group(1).split("/"))
            if first > 12:
                return True
            if second > 12:
                return False
            twelve_hour = twelve_hour or WhatsAppClock.is_twelve_hour(match.group(2))
        return not twelve_hour

    def _should_start_new(
        self,
        timestamp: datetime,
        matched_format: str | None,
        export_format: str | None,
        last_timestamp: datetime | None,
    ) -> bool:
        if matched_format is None:
            return False
        if last_timestamp and timestamp < last_timestamp:
            return False
        return not (export_format and matched_format != export_format and matched_format == "ios")

    def _classify_message(self, text: str, export_format: str | None) -> MessageKind:
        lowered = text.lower()
        if "audio omit" in lowered or "nota de voz" in lowered:
            return MessageKind.VOICE
        if VOICE_ONCE_PLACEHOLDER in lowered:
            return MessageKind.VOICE
        if VIDEO_NOTE_PLACEHOLDER in lowered:
            return MessageKind.VIDEO if export_format == "ios" else MessageKind.VIDEO_NOTE
        if MEDIA_PLACEHOLDER in lowered:
            return MessageKind.PHOTO
        placeholder_kind = self._placeholder_kind(lowered)
        if placeholder_kind is not None:
            return placeholder_kind
        attachment = self._detect_attachment(text)
        if attachment is not None:
            return attachment
        if "sticker omit" in lowered:
            return MessageKind.STICKER
        return MessageKind.TEXT

    @staticmethod
    def _placeholder_kind(lowered: str) -> MessageKind | None:
        normalized = lowered.strip("\u200e\u200f ")
        for name, kind in PLACEHOLDER_KINDS:
            placeholder = f"{name} omitted"
            if (
                normalized == placeholder
                or normalized.startswith(f"<{placeholder}>")
                or normalized.endswith(f"\u200e{placeholder}")
            ):
                return kind
        return None

    def _detect_attachment(self, text: str) -> MessageKind | None:
        match = ATTACHED_TAG_RE.search(text)
        if match:
            return ATTACHMENT_KINDS_BY_EXTENSION.get(match.group(1).lower())
        match = FILE_ATTACHMENT_RE.search(text)
        if match:
            return ATTACHMENT_KINDS_BY_EXTENSION.get(match.group(2).lower())
        return None

    @staticmethod
    def _is_system_text(text: str) -> bool:
        normalized = text.strip("\u200e\u200f ").lower()
        return any(marker in normalized for marker in SYSTEM_TEXT_MARKERS)

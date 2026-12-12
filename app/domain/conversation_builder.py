from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from app.domain.chat_message import ChatMessage
from app.domain.conversation import Conversation
from app.domain.export_format import ExportFormat
from app.domain.participant import MessageKind, Participant


@dataclass
class ParticipantTally:
    message_count: int = 0
    text_messages: int = 0
    characters: int = 0
    longest_text: str = ""
    media: Counter[MessageKind] = field(default_factory=Counter)

    def record(self, message: ChatMessage) -> None:
        self.message_count += 1
        if message.kind is MessageKind.TEXT:
            self._record_text(message.text)
        else:
            self.media[message.kind] += 1

    def to_participant(self, name: str) -> Participant:
        return Participant.create(
            name,
            message_count=self.message_count,
            text_messages=self.text_messages,
            characters=self.characters,
            longest_text=self.longest_text,
            voice_notes=self.media[MessageKind.VOICE],
            videos=self.media[MessageKind.VIDEO],
            video_notes=self.media[MessageKind.VIDEO_NOTE],
            photos=self.media[MessageKind.PHOTO],
            stickers=self.media[MessageKind.STICKER],
        )

    def _record_text(self, text: str) -> None:
        self.text_messages += 1
        self.characters += len(text)
        if len(text) > len(self.longest_text):
            self.longest_text = text


class ConversationBuilder:
    def __init__(self) -> None:
        self._tallies: dict[str, ParticipantTally] = {}
        self._year_counts: Counter[int] = Counter()
        self._text_messages: list[str] = []

    def add(self, message: ChatMessage) -> None:
        self._tallies.setdefault(message.sender, ParticipantTally()).record(message)
        self._year_counts[message.sent_at.year] += 1
        if message.kind is MessageKind.TEXT:
            self._text_messages.append(message.text)

    def build(self, *, chat_name: str, export_format: ExportFormat | str | None) -> Conversation:
        return Conversation.create(
            chat_name=chat_name,
            participants={
                name: tally.to_participant(name) for name, tally in self._tallies.items()
            },
            year_counts=self._year_counts,
            text_messages=self._text_messages,
            export_format=export_format,
        )

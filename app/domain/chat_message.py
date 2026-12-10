from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.domain.participant import MessageKind


@dataclass(frozen=True)
class ChatMessage:
    sender: str
    sent_at: datetime
    kind: MessageKind
    text: str = ""

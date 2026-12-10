from __future__ import annotations

from abc import ABC, abstractmethod

from app.application.chat_export import ChatExport
from app.domain.conversation import Conversation


class ChatExportReader(ABC):
    @abstractmethod
    def supports(self, export: ChatExport) -> bool: ...

    @abstractmethod
    def read(self, export: ChatExport) -> Conversation: ...

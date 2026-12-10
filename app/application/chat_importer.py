from __future__ import annotations

from collections.abc import Sequence

from app.application.chat_export import ChatExport
from app.application.chat_export_reader import ChatExportReader
from app.domain.conversation import Conversation
from app.domain.domain_error import DomainError


class ChatImporter:
    def __init__(self, readers: Sequence[ChatExportReader]) -> None:
        self._readers = tuple(readers)

    def import_chat(self, export: ChatExport) -> Conversation:
        for reader in self._readers:
            if reader.supports(export):
                return reader.read(export)
        file_names = ", ".join(path.name for path in export.files)
        raise DomainError(f"Unsupported chat export: {file_names}")

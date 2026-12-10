from __future__ import annotations

from enum import Enum


class ExportFormat(Enum):
    ANDROID = "android"
    IOS = "ios"
    TELEGRAM = "telegram"

    @property
    def messaging_app(self) -> str:
        if self is ExportFormat.TELEGRAM:
            return "Telegram"
        return "WhatsApp"

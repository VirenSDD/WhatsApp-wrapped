from __future__ import annotations

import re
import unicodedata

from app.wrapped_card.wrapped_payload import WrappedPayload


class RenderableText:
    UNRENDERABLE_CATEGORIES = frozenset({"So", "Cf", "Co", "Cs"})
    INVISIBLE_MODIFIERS = (range(0xFE00, 0xFE10), range(0x1F3FB, 0x1F400))
    REPEATED_SPACES = re.compile(r"\s{2,}")

    @classmethod
    def clean(cls, text: str) -> str:
        kept = "".join(character for character in text if cls._is_renderable(character))
        return cls.REPEATED_SPACES.sub(" ", kept).strip()

    @classmethod
    def clean_payload(cls, data: WrappedPayload) -> WrappedPayload:
        return {
            "messaging_app": cls.clean(data["messaging_app"]),
            "chat_name": cls.clean(data["chat_name"]),
            "year": data["year"],
            "user_initials": cls.clean(data["user_initials"]),
            "stats": [
                {
                    "label": cls.clean(stat["label"]),
                    "holder": cls.clean(stat["holder"]),
                    "detail": cls.clean(stat["detail"]),
                }
                for stat in data["stats"]
            ],
        }

    @classmethod
    def _is_renderable(cls, character: str) -> bool:
        if any(ord(character) in modifiers for modifiers in cls.INVISIBLE_MODIFIERS):
            return False
        return unicodedata.category(character) not in cls.UNRENDERABLE_CATEGORIES

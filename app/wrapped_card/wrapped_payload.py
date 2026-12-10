from __future__ import annotations

from typing import TypedDict


class WrappedStat(TypedDict):
    label: str
    holder: str
    detail: str


class WrappedPayload(TypedDict):
    messaging_app: str
    chat_name: str
    year: int
    user_initials: str
    stats: list[WrappedStat]

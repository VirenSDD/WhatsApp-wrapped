from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from app.wrapped_card.wrapped_payload import WrappedStat

NO_DATA = "No data"


@dataclass(frozen=True)
class Highlight:
    label: str
    holder: str
    detail: str

    @property
    def has_data(self) -> bool:
        return self.holder != NO_DATA

    @classmethod
    def leader(cls, label: str, counter: Mapping[str, int], detail_template: str) -> Highlight:
        if not counter:
            return cls(label=label, holder=NO_DATA, detail="")
        holder, value = min(counter.items(), key=lambda item: (-item[1], item[0]))
        if value <= 0:
            return cls(label=label, holder=NO_DATA, detail="")
        return cls(label=label, holder=holder, detail=detail_template.format(value=f"{value:,}"))

    def to_card_stat(self) -> WrappedStat:
        return {"label": self.label, "holder": self.holder, "detail": self.detail}

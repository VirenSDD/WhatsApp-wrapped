from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.domain.domain_error import DomainError


@dataclass(frozen=True)
class ChatExport:
    name: str
    files: tuple[Path, ...]

    def __post_init__(self) -> None:
        if not self.files:
            raise DomainError("A chat export needs at least one file")

    def all_have_suffix(self, suffix: str) -> bool:
        return all(path.suffix.lower() == suffix for path in self.files)

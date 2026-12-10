from __future__ import annotations

import re
from datetime import time

TIME_PATTERN = r"(\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AaPp]\.?\s?[Mm]\.?)?)"
TWELVE_HOUR_SUFFIX_RE = re.compile(r"\s*([AaPp])\.?\s?[Mm]\.?$")


class WhatsAppClock:
    @staticmethod
    def is_twelve_hour(text: str) -> bool:
        return TWELVE_HOUR_SUFFIX_RE.search(text.strip()) is not None

    @staticmethod
    def parse(text: str) -> time:
        clock = text.strip()
        suffix = TWELVE_HOUR_SUFFIX_RE.search(clock)
        if suffix:
            clock = clock[: suffix.start()]
        hour, minute, *rest = (int(part) for part in clock.split(":"))
        if suffix:
            hour = hour % 12 + (12 if suffix.group(1).lower() == "p" else 0)
        return time(hour, minute, rest[0] if rest else 0)

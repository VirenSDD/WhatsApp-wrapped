from __future__ import annotations

from app.wrapped_card.stroke import Stroke

LineArt = tuple[Stroke, ...]


class AwardIcons:
    def get(self, award: str) -> LineArt | None:
        drawings = {
            "yapper": self.microphone,
            "writer": self.quill_and_paper,
            "sticky": self.sticker,
            "photographer": self.camera,
            "texter": self.phone_with_messages,
        }
        drawing = drawings.get(award.strip().lower())
        return drawing() if drawing else None

    @staticmethod
    def microphone() -> LineArt:
        return (
            Stroke.rounded_rect((38, 12, 62, 56), 12),
            Stroke.line((44, 28), (56, 28)),
            Stroke.line((44, 37), (56, 37)),
            Stroke.arc((50, 42), 21, 0, 180),
            Stroke.line((50, 63), (50, 80)),
            Stroke.line((38, 80), (62, 80)),
            Stroke.arc((50, 36), 33, -32, 32),
            Stroke.arc((50, 36), 43, -36, 36),
            Stroke.arc((50, 36), 33, 148, 212),
            Stroke.arc((50, 36), 43, 144, 216),
        )

    @staticmethod
    def quill_and_paper() -> LineArt:
        return (
            Stroke.line((42, 20), (8, 20), (8, 88), (52, 88), (52, 30)),
            Stroke.line((42, 20), (52, 30)),
            Stroke.line((42, 20), (42, 30), (52, 30)),
            Stroke.line((16, 38), (36, 38)),
            Stroke.line((16, 48), (40, 48)),
            Stroke.line((16, 58), (34, 58)),
            Stroke.line((16, 68), (28, 68)),
            Stroke.path((53, 68), [((54, 44), (68, 24), (90, 14)), ((88, 42), (72, 64), (53, 68))]),
            Stroke.line((42, 84), (82, 26)),
        )

    @staticmethod
    def sticker() -> LineArt:
        return (
            Stroke.path(
                (30, 14),
                [
                    ((70, 14),),
                    ((86, 14), (86, 30)),
                    ((86, 56),),
                    ((56, 86),),
                    ((30, 86),),
                    ((14, 86), (14, 70)),
                    ((14, 30),),
                    ((14, 14), (30, 14)),
                ],
                closed=True,
            ),
            Stroke.path((86, 56), [((60, 60), (56, 86))]),
            Stroke.circle((37, 40), 2.5),
            Stroke.circle((61, 40), 2.5),
            Stroke.path((32, 56), [((42, 68), (54, 62))]),
        )

    @staticmethod
    def camera() -> LineArt:
        return (
            Stroke.rounded_rect((10, 30, 90, 82), 10),
            Stroke.line((34, 30), (40, 20), (60, 20), (66, 30)),
            Stroke.circle((50, 56), 17),
            Stroke.circle((50, 56), 8),
            Stroke.circle((77, 42), 2.5),
            Stroke.line((18, 30), (18, 25), (26, 25), (26, 30)),
        )

    @staticmethod
    def phone_with_messages() -> LineArt:
        return (
            Stroke.rounded_rect((26, 6, 74, 94), 9),
            Stroke.line((44, 14), (56, 14)),
            Stroke.rounded_rect((33, 24, 57, 36), 6),
            Stroke.rounded_rect((43, 42, 67, 54), 6),
            Stroke.rounded_rect((33, 60, 59, 72), 6),
            Stroke.circle((40, 66), 0.6),
            Stroke.circle((46, 66), 0.6),
            Stroke.circle((52, 66), 0.6),
            Stroke.line((44, 84), (56, 84)),
        )

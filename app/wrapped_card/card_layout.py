from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CardLayout:
    width: int = 1080
    height: int = 1920
    scale: int = 2
    margin: int = 88
    header_top: int = 96
    header_label_size: int = 26
    header_rule_gap: int = 40
    rule_thickness: int = 2
    eyebrow_gap: int = 64
    eyebrow_size: int = 28
    headline_gap: int = 34
    headline_size: int = 112
    headline_min_size: int = 64
    headline_line_gap: int = 6
    headline_max_lines: int = 2
    monogram_size: int = 196
    monogram_radius: int = 20
    monogram_gap: int = 40
    initials_size: int = 92
    highlights_gap: int = 64
    highlight_max_height: int = 232
    number_column: int = 92
    number_size: int = 26
    award_size: int = 60
    holder_size: int = 36
    holder_min_size: int = 26
    detail_size: int = 28
    award_holder_gap: int = 30
    holder_detail_gap: int = 12
    icon_size: int = 128
    icon_stroke: float = 3.6
    icon_gap: int = 32
    footer_bottom: int = 96
    footer_label_size: int = 22
    footer_rule_gap: int = 44
    logo_height: int = 44
    tracking: float = 0.08

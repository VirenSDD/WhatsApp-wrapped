from __future__ import annotations

from collections.abc import Iterable

from nicegui import ui

from app.ui.components.text_block import TextBlock
from app.ui.report.report_figure import ReportFigure


class FigureGrid:
    def __init__(self, figures: Iterable[ReportFigure], *, compact: bool = False) -> None:
        self._figures = tuple(figures)
        self._compact = compact

    def render(self) -> None:
        grid_class = "figure-grid figure-grid--compact" if self._compact else "figure-grid"
        with ui.element("dl").classes(grid_class):
            for figure in self._figures:
                with ui.element("div").classes("figure"):
                    TextBlock(figure.label, tag="dt").classes("figure__label")
                    TextBlock(figure.formatted, tag="dd").classes("figure__value")

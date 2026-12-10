from __future__ import annotations

from PIL import Image, ImageDraw

from app.wrapped_card.brand_palette import Color
from app.wrapped_card.stroke import Stroke

SUPERSAMPLING = 4
ART_SIZE = 100


class LineArtPainter:
    def draw(
        self,
        canvas: Image.Image,
        strokes: tuple[Stroke, ...],
        top_left: tuple[int, int],
        size: int,
        stroke_width: float,
        color: Color,
    ) -> None:
        scaled_size = size * SUPERSAMPLING
        factor = scaled_size / ART_SIZE
        width = max(1, round(stroke_width * SUPERSAMPLING))
        mask = Image.new("L", (scaled_size, scaled_size), 0)
        draw = ImageDraw.Draw(mask)
        for stroke in strokes:
            points = [(x * factor, y * factor) for x, y in stroke.points]
            if stroke.closed:
                points = [*points, points[0], points[1]]
            draw.line(points, fill=255, width=width, joint="curve")
            if not stroke.closed:
                for x, y in (points[0], points[-1]):
                    radius = width / 2
                    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)
        smooth_mask = mask.resize((size, size), Image.Resampling.LANCZOS)
        canvas.paste(Image.new("RGB", (size, size), color), top_left, smooth_mask)

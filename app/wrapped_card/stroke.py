from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

Point = tuple[float, float]
CURVE_STEPS = 24


@dataclass(frozen=True)
class Stroke:
    points: tuple[Point, ...]
    closed: bool = False

    @classmethod
    def line(cls, *points: Point) -> Stroke:
        return cls(tuple(points))

    @classmethod
    def circle(cls, center: Point, radius: float) -> Stroke:
        return cls(cls._arc_points(center, radius, 0, 360), closed=True)

    @classmethod
    def arc(cls, center: Point, radius: float, start: float, end: float) -> Stroke:
        return cls(cls._arc_points(center, radius, start, end))

    @classmethod
    def rounded_rect(cls, box: tuple[float, float, float, float], radius: float) -> Stroke:
        left, top, right, bottom = box
        corners = (
            ((right - radius, top + radius), 270),
            ((right - radius, bottom - radius), 0),
            ((left + radius, bottom - radius), 90),
            ((left + radius, top + radius), 180),
        )
        points: list[Point] = []
        for center, start in corners:
            points.extend(cls._arc_points(center, radius, start, start + 90))
        return cls(tuple(points), closed=True)

    @classmethod
    def path(
        cls, start: Point, segments: Sequence[tuple[Point, ...]], closed: bool = False
    ) -> Stroke:
        points: list[Point] = [start]
        for segment in segments:
            if len(segment) == 1:
                points.append(segment[0])
            elif len(segment) == 2:
                points.extend(cls._quadratic(points[-1], segment[0], segment[1]))
            else:
                points.extend(cls._cubic(points[-1], segment[0], segment[1], segment[2]))
        return cls(tuple(points), closed)

    @staticmethod
    def _arc_points(center: Point, radius: float, start: float, end: float) -> tuple[Point, ...]:
        steps = max(4, math.ceil(abs(end - start) / 360 * CURVE_STEPS * 3))
        return tuple(
            (
                center[0] + radius * math.cos(math.radians(start + (end - start) * step / steps)),
                center[1] + radius * math.sin(math.radians(start + (end - start) * step / steps)),
            )
            for step in range(steps + 1)
        )

    @staticmethod
    def _quadratic(start: Point, control: Point, end: Point) -> list[Point]:
        points: list[Point] = []
        for step in range(1, CURVE_STEPS + 1):
            t = step / CURVE_STEPS
            u = 1 - t
            points.append(
                (
                    u * u * start[0] + 2 * u * t * control[0] + t * t * end[0],
                    u * u * start[1] + 2 * u * t * control[1] + t * t * end[1],
                )
            )
        return points

    @staticmethod
    def _cubic(start: Point, first: Point, second: Point, end: Point) -> list[Point]:
        points: list[Point] = []
        for step in range(1, CURVE_STEPS + 1):
            t = step / CURVE_STEPS
            u = 1 - t
            points.append(
                (
                    u**3 * start[0]
                    + 3 * u * u * t * first[0]
                    + 3 * u * t * t * second[0]
                    + t**3 * end[0],
                    u**3 * start[1]
                    + 3 * u * u * t * first[1]
                    + 3 * u * t * t * second[1]
                    + t**3 * end[1],
                )
            )
        return points

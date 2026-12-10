from __future__ import annotations

import math
import re
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageChops, ImageDraw

from app.wrapped_card.brand_palette import Color
from app.wrapped_card.logo_path import LogoPath, Point

LOGO_PATH = Path(__file__).resolve().parents[1] / "assets" / "brand" / "viren-logo.svg"
SVG_NAMESPACE = "{http://www.w3.org/2000/svg}"
PATH_TOKEN = re.compile(r"[MHVLZ]|-?\d+(?:\.\d+)?")
ROTATION = re.compile(r"rotate\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s*\)")
SUPERSAMPLING = 4


class BrandLogo:
    def __init__(self, svg_path: Path = LOGO_PATH) -> None:
        self._paths = tuple(self._read_paths(ElementTree.parse(svg_path).getroot()))
        points = [point for path in self._paths for sub in path.subpaths for point in sub]
        self._left = min(x for x, _ in points)
        self._top = min(y for _, y in points)
        self._width = max(x for x, _ in points) - self._left
        self._height = max(y for _, y in points) - self._top

    def width_for_height(self, height: int) -> int:
        return math.ceil(self._width * height / self._height)

    def draw(
        self, canvas: Image.Image, top_left: tuple[int, int], height: int, color: Color
    ) -> None:
        width = self.width_for_height(height)
        mask = self._mask(width * SUPERSAMPLING, height * SUPERSAMPLING)
        smooth_mask = mask.convert("L").resize((width, height), Image.Resampling.LANCZOS)
        canvas.paste(Image.new("RGB", (width, height), color), top_left, smooth_mask)

    def _mask(self, width: int, height: int) -> Image.Image:
        factor = height / self._height
        logo_mask = Image.new("1", (width, height), 0)
        for path in self._paths:
            path_mask = Image.new("1", (width, height), 0)
            for subpath in path.subpaths:
                shape = Image.new("1", (width, height), 0)
                scaled = [((x - self._left) * factor, (y - self._top) * factor) for x, y in subpath]
                ImageDraw.Draw(shape).polygon(scaled, fill=1)
                combine = ImageChops.logical_xor if path.even_odd else ImageChops.logical_or
                path_mask = combine(path_mask, shape)
            logo_mask = ImageChops.logical_or(logo_mask, path_mask)
        return logo_mask

    def _read_paths(self, root: ElementTree.Element) -> list[LogoPath]:
        paths: list[LogoPath] = []
        for group in root.iter(f"{SVG_NAMESPACE}g"):
            rotation = ROTATION.search(group.get("transform", ""))
            angle, center_x, center_y = (
                (float(value) for value in rotation.groups()) if rotation else (0.0, 0.0, 0.0)
            )
            for element in group.iter(f"{SVG_NAMESPACE}path"):
                subpaths = tuple(
                    tuple(self._rotate(point, angle, center_x, center_y) for point in subpath)
                    for subpath in self._parse_subpaths(element.get("d", ""))
                )
                paths.append(LogoPath(subpaths, element.get("fill-rule") == "evenodd"))
        return paths

    @staticmethod
    def _parse_subpaths(data: str) -> list[list[Point]]:
        tokens = PATH_TOKEN.findall(data)
        subpaths: list[list[Point]] = []
        current: list[Point] = []
        x = y = 0.0
        index = 0
        while index < len(tokens):
            command = tokens[index]
            if command == "Z":
                subpaths.append(current)
                current = []
                index += 1
            elif command in ("M", "L"):
                x, y = float(tokens[index + 1]), float(tokens[index + 2])
                current.append((x, y))
                index += 3
            elif command == "H":
                x = float(tokens[index + 1])
                current.append((x, y))
                index += 2
            elif command == "V":
                y = float(tokens[index + 1])
                current.append((x, y))
                index += 2
            else:
                raise ValueError(f"Unsupported SVG path command: {command}")
        if current:
            subpaths.append(current)
        return subpaths

    @staticmethod
    def _rotate(point: Point, angle: float, center_x: float, center_y: float) -> Point:
        radians = math.radians(angle)
        dx, dy = point[0] - center_x, point[1] - center_y
        return (
            center_x + dx * math.cos(radians) - dy * math.sin(radians),
            center_y + dx * math.sin(radians) + dy * math.cos(radians),
        )

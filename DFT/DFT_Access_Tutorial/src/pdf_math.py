"""Render tutorial mathematics to high-resolution images with point dimensions."""
from __future__ import annotations

from hashlib import sha256
import json
from math import ceil, isfinite
from pathlib import Path
import re

from matplotlib import rc_context
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import MathTextParser
from PIL import Image

DPI = 360
PADDING_POINTS = 1.5
RENDER_VERSION = "mathtext-stix-360-v1"


def _normalize(tex: str) -> str:
    expression = str(tex).strip()
    if expression.startswith("$$") and expression.endswith("$$"):
        expression = expression[2:-2].strip()
    elif expression.startswith("$") and expression.endswith("$"):
        expression = expression[1:-1].strip()
    expression = re.sub(r"\s+", " ", expression)
    expression = re.sub(r"\\land\b", r"\\wedge", expression)
    expression = re.sub(r"\\lor\b", r"\\vee", expression)
    if not expression:
        raise ValueError("A nonempty mathematical expression is required")
    return expression


def render_math(tex: str, cache_dir: Path, font_size: float = 12.0) -> dict:
    """Return a PNG path, width, height and baseline depth in PDF points.

    ``tex`` contains one mathematical expression, with optional dollar delimiters.
    The image uses a transparent background and a dark foreground. Dimensions
    include a small margin around the rendered expression. ``depth`` measures
    the distance from the image's lower edge to the mathematical baseline.
    """
    font_size = float(font_size)
    if not isfinite(font_size) or font_size <= 0:
        raise ValueError("font_size must be a finite positive number")
    expression = _normalize(tex)
    cache_dir = Path(cache_dir).resolve()
    cache_dir.mkdir(parents=True, exist_ok=True)
    digest = sha256(
        f"{RENDER_VERSION}|{font_size:.8g}|{expression}".encode("utf-8")
    ).hexdigest()[:24]
    image_path = cache_dir / f"math_{digest}.png"
    info_path = cache_dir / f"math_{digest}.json"
    if image_path.is_file() and info_path.is_file():
        info = json.loads(info_path.read_text(encoding="utf-8"))
        return {"path": str(image_path), **info}

    math_expression = f"${expression}$"
    with rc_context({"mathtext.fontset": "stix", "font.family": "STIXGeneral"}):
        properties = FontProperties(family="STIXGeneral", size=font_size)
        metrics = MathTextParser("path").parse(
            math_expression, dpi=72, prop=properties
        )
        width_points = float(metrics.width)
        height_points = float(metrics.height)
        depth_points = float(metrics.depth)
        pixel_width = max(1, ceil((width_points + 2 * PADDING_POINTS) * DPI / 72))
        pixel_height = max(1, ceil((height_points + 2 * PADDING_POINTS) * DPI / 72))
        actual_width = pixel_width * 72 / DPI
        actual_height = pixel_height * 72 / DPI
        baseline = depth_points + PADDING_POINTS

        figure = Figure(
            figsize=(pixel_width / DPI, pixel_height / DPI),
            dpi=DPI,
            facecolor=(1, 1, 1, 0),
            frameon=False,
        )
        canvas = FigureCanvasAgg(figure)
        figure.text(
            PADDING_POINTS / actual_width,
            baseline / actual_height,
            math_expression,
            fontproperties=properties,
            color="#17324D",
            horizontalalignment="left",
            verticalalignment="baseline",
        )
        canvas.draw()
        image = Image.frombuffer(
            "RGBA", canvas.get_width_height(), canvas.buffer_rgba(), "raw", "RGBA", 0, 1
        ).copy()
        bounds = image.getchannel("A").getbbox()
        if bounds is None:
            raise ValueError("The mathematical expression produced an empty image")
        left, top, right, bottom = bounds
        if left <= 0 or top <= 0 or right >= image.width or bottom >= image.height:
            raise ValueError("Mathematical glyphs extend beyond the rendering margin")
        image.save(image_path, dpi=(DPI, DPI))
        figure.clear()

    info = {
        "width": image.width * 72 / DPI,
        "height": image.height * 72 / DPI,
        "depth": baseline,
    }
    info_path.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return {"path": str(image_path), **info}

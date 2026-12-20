"""使い方の図を描く（matplotlib）。"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from matplotlib import rc_context
from matplotlib.figure import Figure as Canvas
from matplotlib.patches import Polygon

from karakuri.domain.figure import Figure, Tone

BACKGROUND: Final = "#eef0f3"
INK: Final = "#2b2f36"
LINE: Final = "#7a8594"
MUTED: Final = "#5b6470"
TONES: Final = {
    Tone.GROUND: ("#d9dce1", "none"),
    Tone.STAND: ("#c4c8ce", "none"),
    Tone.HINGE: ("#b3b8bf", "none"),
    Tone.SCREEN: ("#9aa0a8", "none"),
    Tone.DEVICE: ("#3a3d42", "none"),
    Tone.PART: ("#ffffff", "#8a9099"),
}
FONT: Final = "Hiragino Sans"
SIZE: Final = 17
QUALITY: Final = 90


def draw(fig_spec: Figure, out: Path) -> None:
    """図を JPEG に書く。"""
    with rc_context({"font.family": FONT}):
        _draw(fig_spec, out)


def _draw(fig_spec: Figure, out: Path) -> None:
    fig = Canvas(figsize=(16, 10))
    ax = fig.subplots()
    fig.patch.set_facecolor(BACKGROUND)
    ax.set_facecolor(BACKGROUND)
    for z, s in enumerate(fig_spec.shapes, start=1):
        face, edge = TONES[s.tone]
        ax.add_patch(Polygon(s.points, closed=True, fc=face, ec=edge, lw=1.2, zorder=z))
    top = len(fig_spec.shapes) + 1
    if fig_spec.sight is not None:
        for start, end in fig_spec.sight.rays:
            ax.annotate(
                "",
                xy=end,
                xytext=start,
                arrowprops={"arrowstyle": "-|>", "color": LINE, "lw": 1.4, "ls": (0, (4, 3))},
                zorder=top,
            )
        ax.text(
            *fig_spec.sight.text_at, fig_spec.sight.text, ha="center", fontsize=SIZE, color=INK
        )
    for lab in fig_spec.labels:
        ax.annotate(
            lab.text,
            xy=lab.at,
            xytext=lab.text_at,
            ha=lab.align,
            fontsize=SIZE,
            color=INK,
            arrowprops={"arrowstyle": "-", "color": LINE, "lw": 1, "relpos": lab.anchor},
            zorder=top,
        )
    left, right, low, high = fig_spec.bounds
    ax.text(left + 10, high - 15, fig_spec.caption, fontsize=15, color=MUTED)
    ax.set_xlim(left, right)
    ax.set_ylim(low, high)
    ax.set_aspect("equal")
    ax.axis("off")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out, dpi=100, bbox_inches="tight", facecolor=BACKGROUND, pil_kwargs={"quality": QUALITY}
    )

"""Colours and layout shared by all report figures (issue #143).

Every figure has the same frame: title in the upper left, the plot, an optional legend strip
and an optional source line at the bottom. Axes are drawn without spines, with a light
horizontal grid and labels in the secondary text colour.
"""

from __future__ import annotations

from matplotlib.axes import Axes
from matplotlib.figure import Figure

# Categorical colours in fixed order (slot 1 blue, slot 2 orange, slot 3 aqua), assigned by
# series position, never by value. The three pass the colour-vision checks of the palette
# for any pair; orange and aqua lie below 3:1 contrast on white, so every bar carries its
# value as a label. Text and grid in neutral inks, never in a series colour.
SERIES_COLORS = ("#257de0", "#f47230", "#00b894")
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e5e5e5"
LEGEND_STRIP = 0.07  # share of the figure height for the legend
SOURCE_STRIP = 0.04  # share of the figure height for the source line


def style_axes(ax: Axes) -> None:
    """Small tick labels in the secondary colour, horizontal grid behind the data, no spines."""
    ax.tick_params(axis="both", labelsize=8, colors=TEXT_SECONDARY, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)


def frame_figure(
    fig: Figure,
    title: str,
    source: str | None,
    handles: list,
    labels: list[str],
    *,
    legend_strip: float = LEGEND_STRIP,
    ncols: int = 2,
    fontsize: float = 8,
) -> None:
    """Title, optional legend strip and optional source line around the plot area.

    Legend and source line sit in fixed strips at the bottom; the layout engine only uses
    the rest of the figure. Without handles there is no legend strip.

    Args:
        fig: Figure with layout ``"constrained"``.
        title: Title in the upper left.
        source: Source line in the lower left, or None.
        handles, labels: Legend entries; empty lists for no legend.
        legend_strip: Share of the figure height for the legend.
        ncols, fontsize: Columns and font size of the legend.
    """
    source_strip = SOURCE_STRIP if source is not None else 0.0
    legend_strip = legend_strip if handles else 0.0
    fig.get_layout_engine().set(rect=(0, source_strip + legend_strip, 1, 1 - source_strip - legend_strip))
    if handles:
        fig.legend(
            handles,
            labels,
            loc="center",
            bbox_to_anchor=(0.5, source_strip + legend_strip / 2),
            ncols=ncols,
            frameon=False,
            fontsize=fontsize,
        )
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, color=TEXT_PRIMARY)
    if source is not None:
        fig.text(0.01, source_strip / 2, source, ha="left", va="center", fontsize=8, color=TEXT_SECONDARY)

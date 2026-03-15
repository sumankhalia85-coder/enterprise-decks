"""
Cognitive Chart Engine
Generates brand-compliant, executive-readable charts via matplotlib.
Deterministic resolution, precise brand palette enforcement.
Outputs PNG files embeddable in PPTX slides.
"""
import os
import io
import json
import hashlib
from pathlib import Path
from typing import Optional


_CHART_DIR = Path(os.environ.get("DECK_CHART_DIR", "/tmp/deck_charts"))
_CHART_DIR.mkdir(parents=True, exist_ok=True)

# Default executive chart style
EXEC_STYLE = {
    "figure.facecolor":   "#FFFFFF",
    "axes.facecolor":     "#FAFAFA",
    "axes.edgecolor":     "#DDDDDD",
    "axes.linewidth":     0.8,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "axes.grid":          True,
    "axes.grid.axis":     "y",
    "grid.color":         "#EEEEEE",
    "grid.linewidth":     0.6,
    "font.family":        "sans-serif",
    "font.size":          10,
    "xtick.bottom":       False,
    "ytick.left":         False,
    "legend.frameon":     False,
    "figure.dpi":         150,
}

DEFAULT_PALETTE = [
    "#1B4F8A","#2E86AB","#F4A623","#E74C3C",
    "#27AE60","#8E44AD","#16A085","#D35400"
]


def _get_palette(brand_schema: dict = None) -> list:
    if not brand_schema:
        return DEFAULT_PALETTE
    # Support multiple key names from different schema sources
    palette = (
        brand_schema.get("chart_palette") or
        brand_schema.get("chart_colors") or
        brand_schema.get("chartPalette") or
        []
    )
    if isinstance(palette, str):
        try:
            import json as _j
            palette = _j.loads(palette)
        except Exception:
            palette = DEFAULT_PALETTE
    if isinstance(palette, list) and palette:
        return [f"#{c.lstrip('#')}" for c in palette]
    # Build from individual colors if available
    singles = [
        brand_schema.get("primary") or brand_schema.get("primary_color",""),
        brand_schema.get("accent")  or brand_schema.get("accent_color",""),
        brand_schema.get("secondary") or brand_schema.get("secondary_color",""),
    ]
    singles = [f"#{c.lstrip('#')}" for c in singles if c and len(c.lstrip('#')) == 6]
    return singles + DEFAULT_PALETTE[:max(0, 7-len(singles))] if singles else DEFAULT_PALETTE


def _apply_exec_style(brand_schema: dict = None):
    """Apply executive chart style with optional brand overrides."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    style = EXEC_STYLE.copy()
    if brand_schema:
        bg = (brand_schema.get("background_color") or
              brand_schema.get("background") or "FFFFFF")
        if bg and len(bg.lstrip('#')) == 6:
            style["figure.facecolor"] = f"#{bg.lstrip('#')}"

    for k, v in style.items():
        try:
            plt.rcParams[k] = v
        except Exception:
            pass

    return plt


def render_column_chart(
    categories: list, series: list,
    title: str = "", subtitle: str = "",
    brand_schema: dict = None, palette_key: str = "",
    width_in: float = 8.5, height_in: float = 4.5,
) -> Optional[str]:
    """Render grouped column chart. Returns PNG path."""
    try:
        plt = _apply_exec_style(brand_schema)
        palette = _get_palette(brand_schema)

        fig, ax = plt.subplots(figsize=(width_in, height_in))

        import numpy as np
        x     = np.arange(len(categories))
        n_ser = len(series)
        width = min(0.7, 0.7 / max(n_ser, 1))
        offsets = np.linspace(-(n_ser-1)*width/2, (n_ser-1)*width/2, n_ser)

        for i, (s, offset) in enumerate(zip(series, offsets)):
            values = [float(v) for v in s.get("values", [])][:len(categories)]
            color  = palette[i % len(palette)]
            bars   = ax.bar(x + offset, values, width, label=s.get("name",""), color=color, alpha=0.88)

            # Value labels on bars
            for bar in bars:
                h = bar.get_height()
                if h > 0:
                    ax.annotate(
                        _fmt_value(h),
                        xy=(bar.get_x() + bar.get_width()/2, h),
                        xytext=(0, 3), textcoords="offset points",
                        ha="center", va="bottom", fontsize=8, color="#444"
                    )

        ax.set_xticks(x)
        ax.set_xticklabels(categories, fontsize=9)
        ax.yaxis.set_visible(False)

        if n_ser > 1:
            ax.legend(fontsize=9, ncol=min(n_ser, 4), loc="upper right")

        _apply_titles(ax, title, subtitle)
        fig.tight_layout(pad=0.5)

        return _save_chart(fig, plt, f"col_{_hash(title+str(categories)+palette_key)}")

    except Exception as e:
        print(f"[ChartEngine] Column chart error: {e}")
        return None


def render_line_chart(
    categories: list, series: list,
    title: str = "", subtitle: str = "",
    brand_schema: dict = None, palette_key: str = "",
    width_in: float = 8.5, height_in: float = 4.5,
) -> Optional[str]:
    """Render multi-line chart. Returns PNG path."""
    try:
        plt = _apply_exec_style(brand_schema)
        palette = _get_palette(brand_schema)

        fig, ax = plt.subplots(figsize=(width_in, height_in))

        for i, s in enumerate(series):
            values = [float(v) for v in s.get("values", [])][:len(categories)]
            color  = palette[i % len(palette)]
            ax.plot(categories, values, color=color, linewidth=2.5,
                    label=s.get("name",""), marker="o", markersize=5)
            # End point annotation
            if values:
                ax.annotate(
                    _fmt_value(values[-1]),
                    xy=(len(categories)-1, values[-1]),
                    xytext=(5, 0), textcoords="offset points",
                    fontsize=8, color=color, va="center"
                )

        ax.set_xticklabels(categories, fontsize=9, rotation=15 if len(categories)>6 else 0)
        ax.yaxis.set_visible(False)

        if len(series) > 1:
            ax.legend(fontsize=9, loc="upper left")

        _apply_titles(ax, title, subtitle)
        fig.tight_layout(pad=0.5)

        return _save_chart(fig, plt, f"line_{_hash(title+str(categories)+palette_key)}")

    except Exception as e:
        print(f"[ChartEngine] Line chart error: {e}")
        return None


def render_bar_chart(
    categories: list, series: list,
    title: str = "", subtitle: str = "",
    brand_schema: dict = None, palette_key: str = "",
    width_in: float = 8.0, height_in: float = 4.5,
) -> Optional[str]:
    """Render horizontal bar chart. Returns PNG path."""
    try:
        plt = _apply_exec_style(brand_schema)
        palette = _get_palette(brand_schema)

        fig, ax = plt.subplots(figsize=(width_in, height_in))

        values = [float(v) for v in series[0].get("values", [])][:len(categories)]
        colors = [palette[i % len(palette)] for i in range(len(categories))]

        bars = ax.barh(categories, values, color=colors, alpha=0.88, height=0.6)

        for bar in bars:
            w = bar.get_width()
            ax.text(w + max(values)*0.01, bar.get_y() + bar.get_height()/2,
                    _fmt_value(w), va="center", fontsize=9, color="#444")

        ax.xaxis.set_visible(False)
        ax.invert_yaxis()

        _apply_titles(ax, title, subtitle)
        fig.tight_layout(pad=0.5)

        return _save_chart(fig, plt, f"bar_{_hash(title+str(categories)+palette_key)}")

    except Exception as e:
        print(f"[ChartEngine] Bar chart error: {e}")
        return None


def render_pie_chart(
    categories: list, series: list,
    title: str = "", subtitle: str = "",
    brand_schema: dict = None, palette_key: str = "",
    width_in: float = 6.5, height_in: float = 4.5,
) -> Optional[str]:
    """Render pie/donut chart. Returns PNG path."""
    try:
        plt = _apply_exec_style(brand_schema)
        palette = _get_palette(brand_schema)

        fig, ax = plt.subplots(figsize=(width_in, height_in))

        values = [abs(float(v)) for v in series[0].get("values", [])][:len(categories)]

        wedges, texts, autotexts = ax.pie(
            values,
            labels=None,
            colors=palette[:len(values)],
            autopct="%1.1f%%",
            pctdistance=0.75,
            startangle=90,
            wedgeprops={"linewidth": 2, "edgecolor": "white"},
        )

        for at in autotexts:
            at.set_fontsize(9)
            at.set_color("white")
            at.set_fontweight("bold")

        # Draw donut hole
        centre = plt.Circle((0,0), 0.5, fc="white")
        ax.add_artist(centre)

        ax.legend(wedges, categories, loc="center left",
                  bbox_to_anchor=(0.85, 0, 0.5, 1), fontsize=9, frameon=False)

        _apply_titles(ax, title, subtitle)
        fig.tight_layout(pad=0.5)

        return _save_chart(fig, plt, f"pie_{_hash(title+str(categories)+palette_key)}")

    except Exception as e:
        print(f"[ChartEngine] Pie chart error: {e}")
        return None


def render_area_chart(
    categories: list, series: list,
    title: str = "", subtitle: str = "",
    brand_schema: dict = None, palette_key: str = "",
    width_in: float = 8.5, height_in: float = 4.5,
) -> Optional[str]:
    """Render stacked area chart. Returns PNG path."""
    try:
        plt = _apply_exec_style(brand_schema)
        palette = _get_palette(brand_schema)

        fig, ax = plt.subplots(figsize=(width_in, height_in))

        for i, s in enumerate(series):
            values = [float(v) for v in s.get("values", [])][:len(categories)]
            color  = palette[i % len(palette)]
            ax.fill_between(range(len(categories)), values, alpha=0.35, color=color)
            ax.plot(range(len(categories)), values, color=color, linewidth=2, label=s.get("name",""))

        ax.set_xticks(range(len(categories)))
        ax.set_xticklabels(categories, fontsize=9)
        ax.yaxis.set_visible(False)

        if len(series) > 1:
            ax.legend(fontsize=9)

        _apply_titles(ax, title, subtitle)
        fig.tight_layout(pad=0.5)

        return _save_chart(fig, plt, f"area_{_hash(title+str(categories)+palette_key)}")

    except Exception as e:
        print(f"[ChartEngine] Area chart error: {e}")
        return None


def render_chart_from_config(chart_config: dict, brand_schema: dict = None) -> Optional[str]:
    """
    Main dispatcher: render any chart type from a config dict.
    chart_config: {type, title, subtitle, categories, series}
    """
    chart_type  = chart_config.get("type", "column").lower()
    categories  = chart_config.get("categories", [])[:10]
    series      = chart_config.get("series", [])[:4]
    title       = chart_config.get("title", "")
    subtitle    = chart_config.get("subtitle", "")

    if not categories or not series:
        return None

    # Include palette in cache key so different themes produce different charts
    palette_key = str(_get_palette(brand_schema))

    dispatch = {
        "column":  render_column_chart,
        "bar":     render_bar_chart,
        "line":    render_line_chart,
        "pie":     render_pie_chart,
        "donut":   render_pie_chart,
        "area":    render_area_chart,
        "stacked": render_area_chart,
    }

    fn = dispatch.get(chart_type, render_column_chart)
    return fn(categories, series, title, subtitle, brand_schema, palette_key=palette_key)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _fmt_value(v: float) -> str:
    if v >= 1_000_000_000:
        return f"${v/1_000_000_000:.1f}B"
    if v >= 1_000_000:
        return f"${v/1_000_000:.1f}M"
    if v >= 1_000:
        return f"{v/1_000:.0f}K"
    if v != int(v):
        return f"{v:.1f}"
    return str(int(v))


def _apply_titles(ax, title: str, subtitle: str):
    if title:
        ax.set_title(title, fontsize=11, fontweight="bold", pad=8, color="#1A1A2E", loc="left")
    if subtitle:
        ax.text(0, 1.01, subtitle, transform=ax.transAxes, fontsize=8.5, color="#666", ha="left")


def _hash(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()[:8]


def _save_chart(fig, plt, name: str) -> str:
    path = str(_CHART_DIR / f"{name}.png")
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path

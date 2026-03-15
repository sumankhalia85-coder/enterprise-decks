"""
Plotly Chart Engine
Generates presentation-grade charts as high-resolution PNG images.
Falls back to matplotlib if plotly/kaleido not available.
Brand palette compliant, executive readability optimized.
"""
import os
import json
import hashlib
from pathlib import Path
from typing import Optional

_CHART_DIR = Path(os.environ.get("DECK_CHART_DIR", "/tmp/deck_charts"))
_CHART_DIR.mkdir(parents=True, exist_ok=True)

_PLOTLY_AVAILABLE = False
try:
    import plotly.graph_objects as go
    import plotly.io as pio
    _PLOTLY_AVAILABLE = True
except ImportError:
    pass


def _hash(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()[:10]


def _palette(brand: dict) -> list:
    """Resolve brand palette to hex list."""
    p = (brand.get("chart_palette") or brand.get("chart_colors") or [])
    if isinstance(p, str):
        try: p = json.loads(p)
        except: p = []
    if p:
        return [f"#{c.lstrip('#')}" for c in p]
    # Derive from brand singles
    singles = [brand.get("primary","") or brand.get("primary_color",""),
               brand.get("accent","")  or brand.get("accent_color",""),
               brand.get("secondary","") or brand.get("secondary_color","")]
    singles = [f"#{c.lstrip('#')}" for c in singles if c and len(c.lstrip('#')) == 6]
    defaults = ["#1B4F8A","#F4A623","#2ECC71","#E74C3C","#8E44AD","#16A085","#D35400"]
    return singles + [d for d in defaults if d not in singles]


def _bg_color(brand: dict) -> str:
    bg = brand.get("background_color","") or brand.get("background","") or "FFFFFF"
    return f"#{bg.lstrip('#')}"


def _font(brand: dict) -> str:
    return brand.get("heading_font","Calibri") or "Calibri"


def _base_layout(title: str, subtitle: str, brand: dict) -> dict:
    """Base Plotly layout config."""
    bg = _bg_color(brand)
    fg = "#1A1A2E" if bg in ("#FFFFFF","#FAFAFA","#F5F5F5") else "#FFFFFF"
    return dict(
        title=dict(
            text=f"<b>{title}</b>" + (f"<br><sup>{subtitle}</sup>" if subtitle else ""),
            x=0.01, xanchor="left",
            font=dict(size=18, color=fg, family=_font(brand)),
        ),
        plot_bgcolor=bg,
        paper_bgcolor=bg,
        font=dict(family=_font(brand), size=12, color=fg),
        margin=dict(l=40, r=30, t=70, b=40),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1,
            bgcolor="rgba(0,0,0,0)", font=dict(size=11),
        ),
        xaxis=dict(showgrid=False, zeroline=False, tickfont=dict(size=11)),
        yaxis=dict(showgrid=True, gridcolor="rgba(150,150,150,0.2)",
                   zeroline=False, tickfont=dict(size=11), showticklabels=False),
        hoverlabel=dict(font_size=12),
    )


def render_column_chart_plotly(categories, series, title="", subtitle="",
                                brand=None, width=1280, height=600) -> Optional[str]:
    brand = brand or {}
    key   = _hash(f"plcol_{title}{categories}{series}{str(_palette(brand))}")
    path  = _CHART_DIR / f"{key}.png"
    if path.exists():
        return str(path)

    if not _PLOTLY_AVAILABLE:
        return _fallback_matplotlib("column", categories, series, title, subtitle, brand, path)

    try:
        pal = _palette(brand)
        fig = go.Figure()
        for i, s in enumerate(series[:4]):
            vals = [float(v) for v in s.get("values",[])[:len(categories)]]
            fig.add_trace(go.Bar(
                name=s.get("name",""),
                x=categories, y=vals,
                marker_color=pal[i % len(pal)],
                marker_line_width=0,
                text=[_fmt(v) for v in vals],
                textposition="outside",
                textfont=dict(size=11),
            ))
            fig.update_layout(**_base_layout(title, subtitle, brand))
            fig.update_layout(barmode="group", bargap=0.2, bargroupgap=0.06)

        fig.write_image(str(path), width=width, height=height, scale=2)
        print(f"[PlotlyChart] Column → {path.name}")
        return str(path)
    except Exception as e:
        print(f"[PlotlyChart] Column error: {e}")
        return _fallback_matplotlib("column", categories, series, title, subtitle, brand, path)


def render_line_chart_plotly(categories, series, title="", subtitle="",
                              brand=None, width=1280, height=600) -> Optional[str]:
    brand = brand or {}
    key   = _hash(f"plline_{title}{categories}{series}{str(_palette(brand))}")
    path  = _CHART_DIR / f"{key}.png"
    if path.exists():
        return str(path)

    if not _PLOTLY_AVAILABLE:
        return _fallback_matplotlib("line", categories, series, title, subtitle, brand, path)

    try:
        pal = _palette(brand)
        fig = go.Figure()
        for i, s in enumerate(series[:4]):
            vals = [float(v) for v in s.get("values",[])[:len(categories)]]
            fig.add_trace(go.Scatter(
                name=s.get("name",""),
                x=categories, y=vals,
                mode="lines+markers+text",
                line=dict(color=pal[i % len(pal)], width=3),
                marker=dict(size=8, color=pal[i % len(pal)]),
                text=[_fmt(v) for v in vals],
                textposition="top center",
                textfont=dict(size=10),
            ))
        fig.update_layout(**_base_layout(title, subtitle, brand))
        fig.write_image(str(path), width=width, height=height, scale=2)
        print(f"[PlotlyChart] Line → {path.name}")
        return str(path)
    except Exception as e:
        print(f"[PlotlyChart] Line error: {e}")
        return _fallback_matplotlib("line", categories, series, title, subtitle, brand, path)


def render_bar_chart_plotly(categories, series, title="", subtitle="",
                             brand=None, width=1280, height=600) -> Optional[str]:
    brand = brand or {}
    key   = _hash(f"plbar_{title}{categories}{series}{str(_palette(brand))}")
    path  = _CHART_DIR / f"{key}.png"
    if path.exists():
        return str(path)

    if not _PLOTLY_AVAILABLE:
        return _fallback_matplotlib("bar", categories, series, title, subtitle, brand, path)

    try:
        pal = _palette(brand)
        vals = [float(v) for v in series[0].get("values",[])[:len(categories)]]
        fig  = go.Figure(go.Bar(
            x=vals, y=categories, orientation="h",
            marker_color=pal[:len(categories)],
            text=[_fmt(v) for v in vals],
            textposition="outside",
            textfont=dict(size=11),
        ))
        layout = _base_layout(title, subtitle, brand)
        layout["xaxis"]["showticklabels"] = False
        layout["yaxis"]["showticklabels"] = True
        layout["yaxis"]["autorange"]      = "reversed"
        fig.update_layout(**layout)
        fig.write_image(str(path), width=width, height=height, scale=2)
        print(f"[PlotlyChart] Bar → {path.name}")
        return str(path)
    except Exception as e:
        print(f"[PlotlyChart] Bar error: {e}")
        return _fallback_matplotlib("bar", categories, series, title, subtitle, brand, path)


def render_pie_chart_plotly(categories, series, title="", subtitle="",
                             brand=None, width=900, height=600) -> Optional[str]:
    brand = brand or {}
    key   = _hash(f"plpie_{title}{categories}{series}{str(_palette(brand))}")
    path  = _CHART_DIR / f"{key}.png"
    if path.exists():
        return str(path)

    if not _PLOTLY_AVAILABLE:
        return _fallback_matplotlib("pie", categories, series, title, subtitle, brand, path)

    try:
        pal  = _palette(brand)
        vals = [abs(float(v)) for v in series[0].get("values",[])[:len(categories)]]
        fig  = go.Figure(go.Pie(
            labels=categories, values=vals,
            hole=0.42,
            marker=dict(colors=pal[:len(categories)],
                        line=dict(color="white", width=2)),
            textinfo="percent+label",
            textfont=dict(size=12),
            insidetextorientation="radial",
        ))
        fig.update_layout(**_base_layout(title, subtitle, brand))
        fig.update_layout(showlegend=True)
        fig.write_image(str(path), width=width, height=height, scale=2)
        print(f"[PlotlyChart] Pie → {path.name}")
        return str(path)
    except Exception as e:
        print(f"[PlotlyChart] Pie error: {e}")
        return _fallback_matplotlib("pie", categories, series, title, subtitle, brand, path)


def render_area_chart_plotly(categories, series, title="", subtitle="",
                              brand=None, width=1280, height=600) -> Optional[str]:
    brand = brand or {}
    key   = _hash(f"plarea_{title}{categories}{series}{str(_palette(brand))}")
    path  = _CHART_DIR / f"{key}.png"
    if path.exists():
        return str(path)

    if not _PLOTLY_AVAILABLE:
        return _fallback_matplotlib("area", categories, series, title, subtitle, brand, path)

    try:
        pal = _palette(brand)
        fig = go.Figure()
        for i, s in enumerate(series[:4]):
            vals = [float(v) for v in s.get("values",[])[:len(categories)]]
            c    = pal[i % len(pal)]
            fig.add_trace(go.Scatter(
                name=s.get("name",""),
                x=categories, y=vals,
                mode="lines",
                line=dict(color=c, width=2.5),
                fill="tozeroy",
                fillcolor=f"rgba({int(c[1:3],16)},{int(c[3:5],16)},{int(c[5:7],16)},0.18)",
            ))
        fig.update_layout(**_base_layout(title, subtitle, brand))
        fig.write_image(str(path), width=width, height=height, scale=2)
        print(f"[PlotlyChart] Area → {path.name}")
        return str(path)
    except Exception as e:
        print(f"[PlotlyChart] Area error: {e}")
        return _fallback_matplotlib("area", categories, series, title, subtitle, brand, path)


def render_chart_from_config(chart_config: dict, brand: dict = None) -> Optional[str]:
    """
    Main dispatcher. Validates data first, then renders.
    Falls back gracefully at every stage.
    """
    brand  = brand or {}
    errors = validate_chart_data(chart_config)
    if errors:
        print(f"[PlotlyChart] Validation errors: {errors}")
        chart_config = repair_chart_data(chart_config)

    ct         = chart_config.get("type","column").lower()
    cats       = chart_config.get("categories",[])[:10]
    series     = chart_config.get("series",[])[:4]
    title      = chart_config.get("title","")
    subtitle   = chart_config.get("subtitle","")

    if not cats or not series:
        print(f"[PlotlyChart] Empty data after repair — skipping")
        return None

    dispatch = {
        "column":  render_column_chart_plotly,
        "bar":     render_bar_chart_plotly,
        "line":    render_line_chart_plotly,
        "pie":     render_pie_chart_plotly,
        "donut":   render_pie_chart_plotly,
        "area":    render_area_chart_plotly,
        "stacked": render_area_chart_plotly,
    }
    fn = dispatch.get(ct, render_column_chart_plotly)
    return fn(cats, series, title, subtitle, brand)


def validate_chart_data(config: dict) -> list:
    """Returns list of error strings, empty if valid."""
    errors = []
    cats   = config.get("categories", [])
    series = config.get("series", [])

    if not cats:
        errors.append("Empty categories")
    if not series:
        errors.append("Empty series")
        return errors

    n = len(cats)
    for i, s in enumerate(series):
        vals = s.get("values", [])
        if len(vals) != n:
            errors.append(f"Series {i} length mismatch: {len(vals)} != {n}")
        if not vals:
            errors.append(f"Series {i} has no values")
        try:
            [float(v) for v in vals]
        except (TypeError, ValueError) as e:
            errors.append(f"Series {i} non-numeric: {e}")

    if config.get("type") in ("pie","donut") and n > 8:
        errors.append("Pie chart has too many segments (>8)")

    return errors


def repair_chart_data(config: dict) -> dict:
    """Attempt to fix common chart data issues."""
    config = dict(config)
    cats   = config.get("categories", [])
    series = config.get("series", [])

    if not cats:
        config["categories"] = ["Q1","Q2","Q3","Q4"]
        cats = config["categories"]

    n = len(cats)

    fixed_series = []
    for s in series:
        vals = s.get("values", [])
        # Fix length mismatch
        if len(vals) < n:
            vals = list(vals) + [0] * (n - len(vals))
        elif len(vals) > n:
            vals = vals[:n]
        # Fix non-numeric
        clean = []
        for v in vals:
            try:
                clean.append(float(v))
            except (TypeError, ValueError):
                clean.append(0.0)
        fixed_series.append({**s, "values": clean})

    if not fixed_series:
        fixed_series = [{"name": "Value", "values": [10, 20, 30, 40][:n]}]

    # Trim pie charts
    if config.get("type") in ("pie","donut") and n > 8:
        config["categories"] = cats[:8]
        fixed_series = [{**s, "values": s["values"][:8]} for s in fixed_series]

    config["series"] = fixed_series
    return config


# ── Fallback to matplotlib ────────────────────────────────────────────────────

def _fallback_matplotlib(chart_type, categories, series, title, subtitle, brand, path):
    """Use matplotlib when plotly/kaleido unavailable."""
    try:
        from engines.cognitive_chart_engine import render_chart_from_config as mpl_render
        result = mpl_render(
            {"type": chart_type, "categories": categories,
             "series": series, "title": title, "subtitle": subtitle},
            brand
        )
        return result
    except Exception as e:
        print(f"[PlotlyChart] Matplotlib fallback failed: {e}")
        return None


def _fmt(v: float) -> str:
    if v >= 1_000_000_000: return f"${v/1e9:.1f}B"
    if v >= 1_000_000:     return f"${v/1e6:.1f}M"
    if v >= 1_000:         return f"{v/1000:.0f}K"
    if v != int(v):        return f"{v:.1f}"
    return str(int(v))

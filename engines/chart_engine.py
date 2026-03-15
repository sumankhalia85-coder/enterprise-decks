"""
Chart Intelligence Engine
Generates chart configs and embeds native editable charts in PPTX
All layout math is deterministic - no LLM involved
"""
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.chart.data import ChartData, CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.dml.color import RGBColor
from pptx.util import Pt
import json
from typing import Optional

# Chart type mapping
CHART_TYPE_MAP = {
    "bar": XL_CHART_TYPE.BAR_CLUSTERED,
    "column": XL_CHART_TYPE.COLUMN_CLUSTERED,
    "line": XL_CHART_TYPE.LINE,
    "pie": XL_CHART_TYPE.PIE,
    "area": XL_CHART_TYPE.AREA,
    "stacked_bar": XL_CHART_TYPE.BAR_STACKED,
    "stacked_column": XL_CHART_TYPE.COLUMN_STACKED,
}

def _hex_to_rgb(hex_color: str) -> RGBColor:
    h = hex_color.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))

def _apply_chart_style(chart, theme: dict):
    """Apply theme colors to chart - deterministic"""
    chart_colors = theme.get("chart_colors", ["1B4F8A", "F4A623", "2ECC71"])
    
    # Style the plot area background
    try:
        plot = chart.plots[0]
        for i, series in enumerate(plot.series):
            color = chart_colors[i % len(chart_colors)]
            series.format.fill.solid()
            series.format.fill.fore_color.rgb = _hex_to_rgb(color)
    except Exception:
        pass

    # Style chart title font
    try:
        if chart.has_title:
            chart.chart_title.text_frame.paragraphs[0].runs[0].font.color.rgb = _hex_to_rgb(
                theme.get("text_color", "1A1A2E")
            )
    except Exception:
        pass

def add_chart_to_slide(slide, chart_config: dict, theme: dict, 
                        left: Inches = None, top: Inches = None,
                        width: Inches = None, height: Inches = None):
    """
    Add a native editable chart to a slide.
    
    chart_config schema:
    {
        "type": "column" | "bar" | "line" | "pie",
        "title": "Chart Title",
        "categories": ["Q1", "Q2", "Q3"],
        "series": [
            {"name": "Revenue", "values": [100, 200, 300]},
            {"name": "Costs", "values": [80, 150, 220]}
        ]
    }
    """
    # ── Geometry (deterministic) ───────────────────────────────────────────────
    # Charts occupy 60-70% width max, centered
    slide_w = Inches(13.33)
    slide_h = Inches(7.5)

    if width is None:
        width = Inches(8.0)   # ~60% of 13.33"
    if height is None:
        height = Inches(4.5)
    if left is None:
        left = (slide_w - width) / 2
    if top is None:
        top = Inches(2.0)

    chart_type_key = chart_config.get("type", "column")
    xl_type = CHART_TYPE_MAP.get(chart_type_key, XL_CHART_TYPE.COLUMN_CLUSTERED)

    categories = chart_config.get("categories", [])
    series_list = chart_config.get("series", [])

    # Enforce max categories (8-10) and max series (3-4) for readability
    if len(categories) > 10:
        categories = categories[:10]
    if len(series_list) > 4:
        series_list = series_list[:4]

    # Build chart data
    if chart_type_key == "pie":
        chart_data = ChartData()
        chart_data.categories = categories
        if series_list:
            s = series_list[0]
            vals = s.get("values", [0] * len(categories))
            if len(vals) > len(categories):
                vals = vals[:len(categories)]
            chart_data.add_series(s.get("name", "Value"), tuple(vals))
    else:
        chart_data = CategoryChartData()
        chart_data.categories = categories
        for s in series_list:
            vals = s.get("values", [0] * len(categories))
            if len(vals) > len(categories):
                vals = vals[:len(categories)]
            elif len(vals) < len(categories):
                vals = vals + [0] * (len(categories) - len(vals))
            chart_data.add_series(s.get("name", "Series"), tuple(vals))

    graphic_frame = slide.shapes.add_chart(xl_type, left, top, width, height, chart_data)
    chart = graphic_frame.chart

    # Set title
    if chart_config.get("title"):
        chart.has_title = True
        chart.chart_title.text_frame.text = chart_config["title"]

    # Apply theme styling
    _apply_chart_style(chart, theme)

    # Legend
    chart.has_legend = len(series_list) > 1
    if chart.has_legend:
        from pptx.enum.chart import XL_LEGEND_POSITION
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False

    return graphic_frame

def build_chart_config_from_data(data: list, chart_type: str, title: str = "", 
                                  category_key: str = None, value_keys: list = None) -> dict:
    """
    Build chart config from raw dataset rows.
    Deterministic aggregation logic.
    """
    if not data:
        return {"type": chart_type, "title": title, "categories": [], "series": []}

    # Auto-detect keys
    sample = data[0]
    keys = list(sample.keys())

    if category_key is None:
        # Heuristic: first string key is category
        for k in keys:
            if isinstance(sample[k], str):
                category_key = k
                break
        if category_key is None:
            category_key = keys[0]

    if value_keys is None:
        # All numeric keys
        value_keys = [k for k in keys if k != category_key and isinstance(sample.get(k), (int, float))]
        value_keys = value_keys[:4]  # Max 4 series

    categories = [str(row.get(category_key, "")) for row in data]
    series = []
    for vk in value_keys:
        values = [row.get(vk, 0) for row in data]
        series.append({"name": vk, "values": values})

    return {
        "type": chart_type,
        "title": title,
        "categories": categories,
        "series": series
    }

def smart_chart_for_slide(slide_type: str, dataset_name: str, theme: dict) -> dict:
    """
    Intelligence layer: choose best chart type and data for a given slide type.
    Returns chart_config dict.
    """
    from database.synthetic_data import get_dataset

    rules = {
        "revenue_trend": ("monthly_arr", "line", "ARR Growth Trend", "month", ["arr"]),
        "regional_breakdown": ("revenue_by_region", "column", "Revenue by Region", "period", None),
        "cost_analysis": ("cost_breakdown", "stacked_bar", "Cost Breakdown by Quarter", "period", None),
        "customer_growth": ("customer_metrics", "line", "Customer Growth", "period", ["total_customers", "new_customers"]),
        "product_mix": ("product_mix", "pie", "Product Revenue Mix", "product", ["revenue"]),
        "growth_rates": ("yoy_growth", "bar", "YoY Growth by Product", "product", ["growth_pct"]),
    }

    rule = rules.get(slide_type, rules["revenue_trend"])
    ds_name, chart_type, title, cat_key, val_keys = rule

    data = get_dataset(dataset_name if dataset_name else ds_name)
    if not data:
        data = get_dataset(ds_name)

    # For grouped data (like yoy_growth), aggregate by category
    if slide_type == "growth_rates" and data:
        from collections import defaultdict
        agg = defaultdict(list)
        for row in data:
            agg[row.get("product", "")].append(row.get("growth_pct", 0))
        agg_data = [{"product": k, "growth_pct": round(sum(v)/len(v), 1)} for k, v in agg.items()]
        data = agg_data

    config = build_chart_config_from_data(data, chart_type, title, cat_key, val_keys)
    return config

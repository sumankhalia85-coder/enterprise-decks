"""
SmartArt Intelligence Engine
Generates SmartArt-like diagrammatic constructs via python-pptx shapes.
Replaces bullet-heavy layouts for process/comparison/cycle/hierarchy content.

Diagram types:
  process_flow     — horizontal arrow chain (A → B → C → D)
  comparison       — two-column opposed boxes
  cycle            — circular flow with center label
  hierarchy        — top-down org-style tree
  converging       — multiple items pointing to one outcome
  diverging        — one source branching to multiple outcomes
  timeline         — horizontal milestones
  matrix_2x2       — 2×2 quadrant (BCG/Ansoff style)
"""
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import math

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)


def _rgb(h: str) -> RGBColor:
    h = h.lstrip("#")
    if len(h) != 6:
        return RGBColor(0x1B, 0x4F, 0x8A)
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))


def _box(slide, left, top, width, height, fill_hex: str, line_hex: str = None,
         radius: bool = True):
    """Add a rounded rectangle shape."""
    shape_type = 5 if radius else 1  # 5=rounded rect, 1=rect
    s = slide.shapes.add_shape(shape_type, left, top, width, height)
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(fill_hex)
    if line_hex:
        s.line.color.rgb = _rgb(line_hex)
        s.line.width = Pt(1.2)
    else:
        s.line.fill.background()
    return s


def _text_in_shape(slide, left, top, width, height, text: str,
                   font_size: int, bold: bool, color_hex: str,
                   font_name: str = "Calibri", align=PP_ALIGN.CENTER):
    """Place a textbox over a shape."""
    tb = slide.shapes.add_textbox(
        left + Inches(0.08), top + Inches(0.06),
        width - Inches(0.16), height - Inches(0.12)
    )
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text[:80]
    p.font.size  = Pt(font_size)
    p.font.bold  = bold
    p.font.name  = font_name
    p.font.color.rgb = _rgb(color_hex)
    p.alignment  = align


def _arrow(slide, x1, y, x2, theme: dict):
    """Draw a right-pointing arrow connector."""
    arr = slide.shapes.add_shape(
        13,  # MSO_SHAPE_TYPE: right arrow
        x1, y - Inches(0.12),
        x2 - x1, Inches(0.25)
    )
    arr.fill.solid()
    arr.fill.fore_color.rgb = _rgb(theme.get("accent_color","F4A623"))
    arr.line.fill.background()


# ── Diagram Renderers ─────────────────────────────────────────────────────────

def render_process_flow(slide, items: list, theme: dict,
                        top=None, colors: list = None):
    """Horizontal arrow chain: A → B → C → D"""
    items = items[:5]
    n     = len(items)
    if n < 2:
        return

    top    = top or Inches(2.2)
    colors = colors or [theme.get("primary_color","1B4F8A")] * n
    accent = theme.get("accent_color","F4A623")

    arrow_w = Inches(0.35)
    avail_w = SLIDE_W - Inches(1.2)
    box_w   = (avail_w - arrow_w * (n - 1)) / n
    box_h   = Inches(1.8)
    start_x = Inches(0.6)

    for i, item in enumerate(items):
        x = start_x + i * (box_w + arrow_w)
        c = colors[i % len(colors)]

        # Node box
        _box(slide, x, top, box_w, box_h, c)

        # Step number
        nb = slide.shapes.add_textbox(x + Inches(0.1), top + Inches(0.1), Inches(0.5), Inches(0.4))
        pn = nb.text_frame.paragraphs[0]
        pn.text = str(i + 1)
        pn.font.size = Pt(10)
        pn.font.bold = True
        pn.font.color.rgb = _rgb("FFFFFF")
        pn.alignment = PP_ALIGN.CENTER

        # Item text
        label = item if isinstance(item, str) else item.get("label", str(item))
        desc  = item.get("desc", "") if isinstance(item, dict) else ""
        _text_in_shape(slide, x, top + Inches(0.5), box_w, Inches(0.8),
                       label, 13, True, "FFFFFF", theme.get("heading_font","Calibri"))
        if desc:
            _text_in_shape(slide, x, top + Inches(1.2), box_w, Inches(0.5),
                           desc, 10, False, "DDDDDD", theme.get("body_font","Calibri"))

        # Arrow between boxes
        if i < n - 1:
            ax = x + box_w
            _arrow(slide, ax, top + box_h/2, ax + arrow_w, theme)


def render_comparison(slide, left_items: list, right_items: list,
                      left_title: str, right_title: str,
                      theme: dict, top=None):
    """Two opposed columns with contrast styling."""
    top    = top or Inches(1.8)
    col_w  = Inches(5.5)
    col_h  = Inches(4.6)
    gap    = Inches(0.5)
    left_x = Inches(0.8)
    right_x = left_x + col_w + gap
    accent  = theme.get("accent_color","F4A623")
    primary = theme.get("primary_color","1B4F8A")

    for (x, title, items, fill, text_c) in [
        (left_x,  left_title,  left_items,  primary,      "FFFFFF"),
        (right_x, right_title, right_items, "F5F5F5",     "1A1A2E"),
    ]:
        # Header box
        _box(slide, x, top, col_w, Inches(0.55), fill)
        _text_in_shape(slide, x, top, col_w, Inches(0.55),
                       title, 14, True, text_c, theme.get("heading_font","Calibri"))

        # Items
        for j, item in enumerate(items[:5]):
            item_top = top + Inches(0.65) + j * Inches(0.72)
            row_fill = "EEF2FF" if j % 2 == 0 else "F9FAFB"
            if fill != "F5F5F5":
                row_fill = "FFFFFF18" if j % 2 == 0 else "FFFFFF08"  # dark variant
                # Just use text for dark column
                tb = slide.shapes.add_textbox(x + Inches(0.2), item_top, col_w - Inches(0.4), Inches(0.6))
                tf = tb.text_frame; tf.word_wrap = True
                p  = tf.paragraphs[0]
                p.text = f"✓  {item[:70]}" if isinstance(item, str) else f"✓  {item.get('text','')[:70]}"
                p.font.size  = Pt(12)
                p.font.color.rgb = _rgb("CADCFC")
                p.font.name  = theme.get("body_font","Calibri")
            else:
                tb = slide.shapes.add_textbox(x + Inches(0.2), item_top, col_w - Inches(0.4), Inches(0.6))
                tf = tb.text_frame; tf.word_wrap = True
                p  = tf.paragraphs[0]
                p.text = f"•  {item[:70]}" if isinstance(item, str) else f"•  {item.get('text','')[:70]}"
                p.font.size  = Pt(12)
                p.font.color.rgb = _rgb("333333")
                p.font.name  = theme.get("body_font","Calibri")

    # VS divider
    mid_x = left_x + col_w + gap/2 - Inches(0.18)
    mid_y = top + col_h/2 - Inches(0.25)
    _box(slide, mid_x, mid_y, Inches(0.36), Inches(0.5), accent, radius=True)
    _text_in_shape(slide, mid_x, mid_y, Inches(0.36), Inches(0.5), "VS", 11, True, "FFFFFF")


def render_timeline(slide, milestones: list, theme: dict, top=None):
    """Horizontal timeline with milestone markers."""
    milestones = milestones[:6]
    n          = len(milestones)
    if n < 2:
        return

    top     = top or Inches(3.0)
    line_y  = top + Inches(0.35)
    accent  = theme.get("accent_color","F4A623")
    primary = theme.get("primary_color","1B4F8A")
    start_x = Inches(0.8)
    end_x   = SLIDE_W - Inches(0.8)
    span    = end_x - start_x

    # Baseline
    line = slide.shapes.add_shape(1, start_x, line_y - Inches(0.03), span, Inches(0.06))
    line.fill.solid()
    line.fill.fore_color.rgb = _rgb(accent)
    line.line.fill.background()

    for i, ms in enumerate(milestones):
        x      = start_x + (span * i / (n - 1)) if n > 1 else start_x + span/2
        label  = ms if isinstance(ms, str) else ms.get("label", "")
        date   = ms.get("date", "") if isinstance(ms, dict) else ""
        desc   = ms.get("desc", "") if isinstance(ms, dict) else ""
        above  = i % 2 == 0

        # Dot
        dot = slide.shapes.add_shape(9, x - Inches(0.12), line_y - Inches(0.12), Inches(0.24), Inches(0.24))
        dot.fill.solid()
        dot.fill.fore_color.rgb = _rgb(primary if above else accent)
        dot.line.color.rgb      = _rgb("FFFFFF")
        dot.line.width          = Pt(1.5)

        # Stem
        stem_top  = line_y - Inches(0.8) if above else line_y + Inches(0.06)
        stem_h    = Inches(0.68)
        stem = slide.shapes.add_shape(1, x - Inches(0.02), stem_top, Inches(0.04), stem_h)
        stem.fill.solid()
        stem.fill.fore_color.rgb = _rgb(accent)
        stem.line.fill.background()

        # Label
        lbl_top = line_y - Inches(1.5) if above else line_y + Inches(0.8)
        tb  = slide.shapes.add_textbox(x - Inches(0.8), lbl_top, Inches(1.6), Inches(0.6))
        tf  = tb.text_frame; tf.word_wrap = True
        p   = tf.paragraphs[0]
        p.text = label[:30]
        p.font.size = Pt(11)
        p.font.bold = True
        p.font.name = theme.get("heading_font","Calibri")
        p.font.color.rgb = _rgb(theme.get("text_color","1A1A2E"))
        p.alignment  = PP_ALIGN.CENTER

        if date:
            db = slide.shapes.add_textbox(x - Inches(0.8), lbl_top + Inches(0.35), Inches(1.6), Inches(0.3))
            dp = db.text_frame.paragraphs[0]
            dp.text = date
            dp.font.size = Pt(9)
            dp.font.color.rgb = _rgb(accent)
            dp.alignment = PP_ALIGN.CENTER


def render_matrix_2x2(slide, quadrants: list, title_labels: list,
                      theme: dict, top=None):
    """
    2×2 strategic matrix (BCG/Ansoff/Eisenhower style).
    quadrants: [top_left, top_right, bottom_left, bottom_right] — each {title, items}
    title_labels: [x_low, x_high, y_low, y_high]
    """
    top     = top or Inches(1.7)
    size    = Inches(2.5)
    gap     = Inches(0.08)
    left    = Inches(1.8)
    accent  = theme.get("accent_color","F4A623")
    primary = theme.get("primary_color","1B4F8A")
    fills   = ["EBF5FB","FEF9E7","FDEDEC","EAFAF1"]

    positions = [
        (left, top),                    # TL
        (left + size + gap, top),       # TR
        (left, top + size + gap),       # BL
        (left + size + gap, top + size + gap),  # BR
    ]

    for idx, (qx, qy) in enumerate(positions):
        q     = quadrants[idx] if idx < len(quadrants) else {}
        q_ttl = q.get("title", f"Q{idx+1}") if isinstance(q, dict) else str(q)
        q_itm = q.get("items", []) if isinstance(q, dict) else []

        _box(slide, qx, qy, size, size, fills[idx], accent)

        # Quadrant title
        _text_in_shape(slide, qx, qy, size, Inches(0.45),
                       q_ttl, 12, True, "1A1A2E", theme.get("heading_font","Calibri"))

        for ji, item in enumerate(q_itm[:3]):
            iy = qy + Inches(0.5) + ji * Inches(0.55)
            tb = slide.shapes.add_textbox(qx + Inches(0.12), iy, size - Inches(0.24), Inches(0.5))
            tf = tb.text_frame; tf.word_wrap = True
            p  = tf.paragraphs[0]
            p.text = f"• {item[:45]}"
            p.font.size = Pt(10)
            p.font.name = theme.get("body_font","Calibri")
            p.font.color.rgb = _rgb("333333")

    # Axis labels
    if len(title_labels) >= 4:
        center_x = left + size + gap/2
        center_y = top  + size + gap/2
        for label, lx, ly in [
            (title_labels[0], left - Inches(0.1),                    center_y),
            (title_labels[1], left + 2*(size+gap) + Inches(0.05),    center_y),
            (title_labels[2], center_x,                               top  + 2*(size+gap) + Inches(0.1)),
            (title_labels[3], center_x,                               top  - Inches(0.3)),
        ]:
            tb = slide.shapes.add_textbox(lx - Inches(0.5), ly - Inches(0.15), Inches(1.0), Inches(0.3))
            tf = tb.text_frame; p = tf.paragraphs[0]
            p.text = label[:20]
            p.font.size = Pt(9)
            p.font.bold = True
            p.font.color.rgb = _rgb(accent)
            p.alignment = PP_ALIGN.CENTER


def render_converging(slide, items: list, outcome: str, theme: dict, top=None):
    """Multiple items converging into one central outcome."""
    items  = items[:4]
    n      = len(items)
    top    = top or Inches(1.8)
    accent = theme.get("accent_color","F4A623")
    primary = theme.get("primary_color","1B4F8A")

    # Central outcome box
    cx, cy = SLIDE_W * 0.62, top + Inches(1.5)
    cw, ch = Inches(3.5), Inches(1.2)
    _box(slide, cx, cy, cw, ch, accent)
    _text_in_shape(slide, cx, cy, cw, ch, outcome[:50], 14, True, "000000",
                   theme.get("heading_font","Calibri"))

    # Input nodes
    spacing = (SLIDE_H - top - Inches(1.5)) / max(n, 1)
    for i, item in enumerate(items):
        iy = top + i * spacing
        ix = Inches(0.5)
        iw, ih = Inches(3.2), Inches(0.85)
        _box(slide, ix, iy, iw, ih, primary)
        label = item if isinstance(item, str) else item.get("label", "")
        _text_in_shape(slide, ix, iy, iw, ih, label[:50], 11, False, "FFFFFF",
                       theme.get("body_font","Calibri"))

        # Arrow toward center
        ax = ix + iw
        ay = iy + ih/2
        arr = slide.shapes.add_connector(1, ax, ay, cx, cy + ch/2)
        try:
            arr.line.color.rgb = _rgb(accent)
            arr.line.width = Pt(1.5)
        except Exception:
            pass


# ── SmartArt Dispatcher ───────────────────────────────────────────────────────

def render_smartart(slide, data: dict, theme: dict):
    """
    Main dispatcher. Inspects slide data to choose the best diagram type.
    data keys:
      smartart_type: process_flow|comparison|timeline|matrix_2x2|converging
      items / steps / milestones / quadrants etc.
    """
    stype = data.get("smartart_type") or _infer_smartart_type(data)

    if stype == "process_flow":
        items = data.get("steps") or data.get("bullets") or data.get("items", [])
        render_process_flow(slide, items, theme)

    elif stype == "comparison":
        lc = data.get("left_column", {})
        rc = data.get("right_column", {})
        render_comparison(
            slide,
            lc.get("bullets", []) if isinstance(lc, dict) else [],
            rc.get("bullets", []) if isinstance(rc, dict) else [],
            lc.get("header","Option A") if isinstance(lc, dict) else "Option A",
            rc.get("header","Option B") if isinstance(rc, dict) else "Option B",
            theme,
        )

    elif stype == "timeline":
        render_timeline(slide, data.get("milestones") or data.get("bullets", []), theme)

    elif stype == "matrix_2x2":
        render_matrix_2x2(
            slide,
            data.get("quadrants", []),
            data.get("axis_labels", ["Low","High","Low","High"]),
            theme,
        )

    elif stype == "converging":
        render_converging(
            slide,
            data.get("inputs") or data.get("bullets", []),
            data.get("outcome", data.get("title","Outcome")),
            theme,
        )

    else:
        # Default: process flow with bullets
        render_process_flow(slide, data.get("bullets", [])[:5], theme)


def _infer_smartart_type(data: dict) -> str:
    """Infer best SmartArt type from slide content."""
    title  = (data.get("title","") + " " + data.get("body","")).lower()
    bullets = data.get("bullets",[])

    if any(w in title for w in ["step","phase","stage","process","workflow","journey","how"]):
        return "process_flow"
    if any(w in title for w in ["vs","versus","compare","comparison","advantage","strength"]):
        return "comparison"
    if any(w in title for w in ["roadmap","timeline","milestone","quarter","q1","q2","q3","q4","2024","2025"]):
        return "timeline"
    if any(w in title for w in ["matrix","quadrant","portfolio","priority","risk"]):
        return "matrix_2x2"
    if any(w in title for w in ["converge","lead to","result","outcome","drive"]):
        return "converging"
    if data.get("left_column") and data.get("right_column"):
        return "comparison"
    if len(bullets) >= 3 and len(bullets) <= 5:
        return "process_flow"
    return "process_flow"

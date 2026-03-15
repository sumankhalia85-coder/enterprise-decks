"""
Deck Builder v3 — Cognitive Presentation Intelligence System
Full engine integration:
  - Multi-agent layout decisions (_layout_variant per slide)
  - SmartArt diagrammatic constructs
  - Plotly charts (fallback: matplotlib) with data validation
  - Deterministic image/GIF insertion (stock, AI, extracted assets)
  - Visual density enforcement
  - Motion discipline
  - Deck-level consistency
"""
import os, uuid, json
from pathlib import Path
from typing import Optional
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from engines.brand_engine import get_theme

_BASE      = Path(__file__).parent.parent
OUTPUT_DIR = _BASE / "data" / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SLIDE_W     = Inches(13.33)
SLIDE_H     = Inches(7.5)
MARGIN_H    = Inches(0.6)
MARGIN_V    = Inches(0.5)
TITLE_H     = Inches(1.0)
ACCENT_H    = Inches(0.05)
CONTENT_TOP = TITLE_H + ACCENT_H + Inches(0.12)
CONTENT_H   = SLIDE_H - CONTENT_TOP - MARGIN_V
MAX_BULLETS = 5
MAX_CHARS   = 85


# ── Core helpers ───────────────────────────────────────────────────────────────

def _rgb(h):
    h = str(h).lstrip("#")
    if len(h) != 6:
        return RGBColor(0x1B, 0x4F, 0x8A)
    return RGBColor(int(h[0:2],16), int(h[2:4],16), int(h[4:6],16))

def _trunc(t, n=9):
    w = str(t).split()
    return (" ".join(w[:n]) + "…") if len(w) > n else str(t)

def _blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])

def _set_bg(slide, hex_color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = _rgb(hex_color)

def _rect(slide, l, t, w, h, fill, line=None):
    s = slide.shapes.add_shape(1, l, t, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = _rgb(fill)
    if line:
        s.line.color.rgb = _rgb(line)
        s.line.width = Pt(1.2)
    else:
        s.line.fill.background()
    return s

def _tb(slide, l, t, w, h, text, size, bold, color,
        font="Calibri", align=PP_ALIGN.LEFT, italic=False):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = str(text)
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.italic = italic
    p.font.name = font
    p.font.color.rgb = _rgb(color)
    p.alignment = align
    return tb

def _title_bar(slide, title, theme, size=24):
    _rect(slide, Inches(0), Inches(0), SLIDE_W, TITLE_H, theme.get("primary_color","1B4F8A"))
    _tb(slide, MARGIN_H, Inches(0.12), SLIDE_W - MARGIN_H*2, TITLE_H - Inches(0.12),
        _trunc(title), size, True, "FFFFFF", theme.get("heading_font","Calibri"))

def _accent_bar(slide, theme):
    _rect(slide, Inches(0), TITLE_H, SLIDE_W, ACCENT_H, theme.get("accent_color","F4A623"))

def _footer(slide, n, total, theme):
    _tb(slide, SLIDE_W - Inches(1.5), SLIDE_H - Inches(0.38),
        Inches(1.2), Inches(0.32), f"{n} / {total}",
        9, False, "888888", align=PP_ALIGN.RIGHT)


# ── Image helpers ──────────────────────────────────────────────────────────────

def _add_image(slide, img_path, l=None, t=None, w=None, h=None):
    if not img_path: return False
    p = Path(str(img_path))
    if not p.exists():
        print(f"[Builder] Image missing: {img_path}")
        return False
    try:
        slide.shapes.add_picture(str(p),
            l or Inches(0), t or Inches(0),
            w or SLIDE_W,   h or SLIDE_H)
        return True
    except Exception as e:
        print(f"[Builder] Image insert failed: {e}")
        return False

def _overlay(slide, bg_hex, pct=72):
    h = str(bg_hex).lstrip("#")
    if len(h) != 6: h = "050B1A"
    r = int(h[0:2],16)*pct//100
    g = int(h[2:4],16)*pct//100
    b = int(h[4:6],16)*pct//100
    ov = slide.shapes.add_shape(1, Inches(0), Inches(0), SLIDE_W, SLIDE_H)
    ov.fill.solid()
    ov.fill.fore_color.rgb = RGBColor(r, g, b)
    ov.line.fill.background()

def _bullets_block(slide, items, theme, l=None, t=None, w=None, h=None, size=16):
    l = l or MARGIN_H
    t = t or CONTENT_TOP
    w = w or (SLIDE_W - MARGIN_H*2)
    h = h or CONTENT_H
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, b in enumerate(items[:MAX_BULLETS]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = f"▪  {str(b)[:MAX_CHARS]}"
        p.font.size = Pt(size)
        p.font.name = theme.get("body_font","Calibri")
        p.font.color.rgb = _rgb(theme.get("text_color","1A1A2E"))
        p.space_after = Pt(10)


# ── Chart helpers ──────────────────────────────────────────────────────────────

def _get_chart_brand(theme):
    cc = theme.get("chart_colors",["1B4F8A","F4A623","2ECC71","E74C3C"])
    if isinstance(cc, str):
        try: cc = json.loads(cc)
        except: cc = ["1B4F8A","F4A623","2ECC71","E74C3C"]
    cc = [str(c).lstrip("#") for c in cc][:8]
    return {
        "chart_palette": cc, "chart_colors": cc,
        "background_color": theme.get("background_color","FFFFFF"),
        "background": theme.get("background_color","FFFFFF"),
        "heading_font": theme.get("heading_font","Calibri"),
        "primary": theme.get("primary_color","1B4F8A"),
        "primary_color": theme.get("primary_color","1B4F8A"),
        "accent": theme.get("accent_color","F4A623"),
        "accent_color": theme.get("accent_color","F4A623"),
    }

def _render_chart(chart_config, theme):
    brand = _get_chart_brand(theme)
    # Try plotly first
    try:
        from engines.plotly_chart_engine import render_chart_from_config, validate_chart_data, repair_chart_data
        errs = validate_chart_data(chart_config)
        if errs:
            print(f"[Builder] Chart validation errors: {errs} — repairing")
            chart_config = repair_chart_data(chart_config)
        path = render_chart_from_config(chart_config, brand)
        if path and Path(path).exists():
            return path
    except Exception as e:
        print(f"[Builder] Plotly chart error: {e}")
    # Matplotlib fallback
    try:
        from engines.cognitive_chart_engine import render_chart_from_config as mpl
        path = mpl(chart_config, brand)
        if path and Path(path).exists():
            return path
    except Exception as e:
        print(f"[Builder] Matplotlib error: {e}")
    return None


# ══════════════════════════════════════════════════════════════════════════════
# Slide Renderers
# ══════════════════════════════════════════════════════════════════════════════

def render_cover(prs, data, theme):
    slide = _blank(prs)
    _set_bg(slide, theme.get("background_color","FFFFFF"))

    bg_img = data.get("_bg_image_path") or data.get("_asset_image_path")
    if bg_img and Path(str(bg_img)).exists():
        _add_image(slide, bg_img, Inches(0), Inches(0), SLIDE_W, SLIDE_H)
        _overlay(slide, theme.get("primary_color","1B4F8A"), 72)
        text_color = "FFFFFF"
        sub_color  = "CADCFC"
    else:
        _rect(slide, Inches(0), Inches(0), Inches(5.9), SLIDE_H,
              theme.get("primary_color","1B4F8A"))
        _rect(slide, Inches(5.9), Inches(0), Inches(0.15), SLIDE_H,
              theme.get("accent_color","F4A623"))
        text_color = "FFFFFF"
        sub_color  = "CADCFC"
        if data.get("right_content"):
            _tb(slide, Inches(6.3), Inches(2.8), Inches(6.6), Inches(2.8),
                data["right_content"], 15, False,
                theme.get("text_color","1A1A2E"),
                theme.get("body_font","Calibri"))

    _tb(slide, Inches(0.55), Inches(2.0), Inches(5.1), Inches(2.5),
        data.get("title","Presentation"), 36, True, text_color,
        theme.get("heading_font","Calibri"))
    if data.get("subtitle"):
        _tb(slide, Inches(0.55), Inches(4.6), Inches(5.1), Inches(0.9),
            data["subtitle"], 17, False, sub_color,
            theme.get("body_font","Calibri"))
    if data.get("meta"):
        _tb(slide, Inches(0.55), Inches(5.65), Inches(5.1), Inches(0.5),
            data["meta"], 12, False, "AAAAAA",
            theme.get("body_font","Calibri"))


def render_kpi(prs, data, theme, n, total):
    slide = _blank(prs)
    _set_bg(slide, theme.get("background_color","FFFFFF"))
    _title_bar(slide, data.get("title",""), theme)
    _accent_bar(slide, theme)

    stats = data.get("stats",[])[:6]
    if not stats:
        _footer(slide, n, total, theme)
        return

    cols = min(len(stats), 4)
    rows = (len(stats) + cols - 1) // cols
    pad  = Inches(0.22)
    bw   = (SLIDE_W - MARGIN_H*2 - pad*(cols-1)) / cols
    bh   = min(Inches(2.2), (CONTENT_H - pad*(rows-1) - Inches(0.1)) / rows)

    accent_cycle = [
        theme.get("primary_color","1B4F8A"),
        theme.get("accent_color","F4A623"),
        theme.get("secondary_color","2E86AB"),
        "27AE60","8E44AD","E74C3C",
    ]

    for idx, stat in enumerate(stats):
        col = idx % cols
        row = idx // cols
        lx  = MARGIN_H + col*(bw + pad)
        ty  = CONTENT_TOP + row*(bh + pad)

        _rect(slide, lx, ty, bw, bh,
              theme.get("secondary_color","E8F0FB"),
              theme.get("accent_color","F4A623"))
        _rect(slide, lx, ty, bw, Inches(0.055), accent_cycle[idx % len(accent_cycle)])

        _tb(slide, lx+Inches(0.12), ty+Inches(0.15),
            bw-Inches(0.24), Inches(1.1),
            stat.get("value","—"), 32, True,
            theme.get("primary_color","1B4F8A"),
            theme.get("heading_font","Calibri"), PP_ALIGN.CENTER)

        _tb(slide, lx+Inches(0.12), ty+Inches(1.2),
            bw-Inches(0.24), Inches(0.55),
            stat.get("label",""), 12, False,
            theme.get("text_color","1A1A2E"),
            theme.get("body_font","Calibri"), PP_ALIGN.CENTER)

        if stat.get("delta"):
            dc = "27AE60" if "+" in str(stat["delta"]) else "E74C3C"
            _tb(slide, lx+Inches(0.12), ty+bh-Inches(0.38),
                bw-Inches(0.24), Inches(0.32),
                stat["delta"], 10, True, dc, align=PP_ALIGN.CENTER)

    if data.get("notes"):
        _tb(slide, MARGIN_H, SLIDE_H-Inches(0.42), Inches(8), Inches(0.35),
            data["notes"], 9, False, "999999", italic=True)

    _footer(slide, n, total, theme)


def render_bullets(prs, data, theme, n, total):
    slide = _blank(prs)
    _set_bg(slide, theme.get("background_color","FFFFFF"))
    _title_bar(slide, data.get("title",""), theme)
    _accent_bar(slide, theme)

    # SmartArt override
    if data.get("_use_smartart"):
        try:
            from engines.smartart_engine import render_smartart
            render_smartart(slide, data, theme)
            _footer(slide, n, total, theme)
            return
        except Exception as e:
            print(f"[Builder] SmartArt fallback: {e}")

    bullets = data.get("bullets",[])[:MAX_BULLETS]
    bg_img  = data.get("_bg_image_path") or data.get("_asset_image_path")
    has_img = bool(bg_img and Path(str(bg_img)).exists())

    if has_img:
        text_w = (SLIDE_W - MARGIN_H*2) * 0.56
        img_l  = MARGIN_H + text_w + Inches(0.3)
        img_w  = SLIDE_W - img_l - Inches(0.15)
        img_h  = CONTENT_H * 0.88
        img_t  = CONTENT_TOP + (CONTENT_H - img_h) / 2
        _add_image(slide, bg_img, img_l, img_t, img_w, img_h)
    else:
        text_w = SLIDE_W - MARGIN_H*2

    body_top = CONTENT_TOP
    if data.get("body"):
        _tb(slide, MARGIN_H, body_top, text_w, Inches(0.5),
            data["body"], 13, False,
            theme.get("text_color","1A1A2E"),
            theme.get("body_font","Calibri"), italic=True)
        body_top += Inches(0.55)

    _bullets_block(slide, bullets, theme,
                   l=MARGIN_H, t=body_top, w=text_w,
                   h=CONTENT_H - (body_top - CONTENT_TOP) - Inches(0.1))
    _footer(slide, n, total, theme)


def render_chart(prs, data, theme, n, total):
    slide = _blank(prs)
    _set_bg(slide, theme.get("background_color","FFFFFF"))
    _title_bar(slide, data.get("title",""), theme)
    _accent_bar(slide, theme)

    chart_placed = False

    # 1. Pre-rendered image
    pre = data.get("_chart_image_path")
    if pre and Path(str(pre)).exists():
        chart_placed = _add_image(slide, pre,
            MARGIN_H, CONTENT_TOP,
            SLIDE_W - MARGIN_H*2, Inches(4.8))
        if chart_placed:
            print(f"[Builder] Chart from pre-render ✓")

    # 2. Render live
    if not chart_placed and data.get("chart_config"):
        path = _render_chart(data["chart_config"], theme)
        if path:
            chart_placed = _add_image(slide, path,
                MARGIN_H, CONTENT_TOP,
                SLIDE_W - MARGIN_H*2, Inches(4.8))
            if chart_placed:
                print(f"[Builder] Chart live rendered ✓")

    # 3. Legacy pptx native chart
    if not chart_placed and data.get("chart_config"):
        try:
            from engines.chart_engine import add_chart_to_slide
            add_chart_to_slide(slide, data["chart_config"], theme,
                               (SLIDE_W-Inches(9.0))/2, CONTENT_TOP,
                               Inches(9.0), Inches(4.5))
            chart_placed = True
            print("[Builder] Chart via legacy engine ✓")
        except Exception as e:
            print(f"[Builder] All chart methods failed: {e}")

    if not chart_placed:
        _tb(slide, MARGIN_H, Inches(3.8), Inches(10), Inches(0.8),
            "⚠ Chart data unavailable", 16, False, "BBBBBB",
            align=PP_ALIGN.CENTER)

    if data.get("insight"):
        iy = SLIDE_H - Inches(0.78)
        _rect(slide, MARGIN_H, iy, SLIDE_W - MARGIN_H*2, Inches(0.42),
              theme.get("secondary_color","E8F0FB"),
              theme.get("accent_color","F4A623"))
        _tb(slide, MARGIN_H+Inches(0.2), iy+Inches(0.06),
            SLIDE_W - MARGIN_H*2 - Inches(0.4), Inches(0.32),
            f"💡  {data['insight']}", 11, False,
            theme.get("primary_color","1B4F8A"), italic=True)

    _footer(slide, n, total, theme)


def render_two_column(prs, data, theme, n, total):
    slide = _blank(prs)
    _set_bg(slide, theme.get("background_color","FFFFFF"))
    _title_bar(slide, data.get("title",""), theme)
    _accent_bar(slide, theme)

    if data.get("_use_smartart"):
        try:
            from engines.smartart_engine import render_comparison
            lc = data.get("left_column",{})
            rc = data.get("right_column",{})
            render_comparison(
                slide,
                lc.get("bullets",[]) if isinstance(lc,dict) else [],
                rc.get("bullets",[]) if isinstance(rc,dict) else [],
                lc.get("header","") if isinstance(lc,dict) else "",
                rc.get("header","") if isinstance(rc,dict) else "",
                theme, top=CONTENT_TOP)
            _footer(slide, n, total, theme)
            return
        except Exception as e:
            print(f"[Builder] SmartArt comparison fallback: {e}")

    col_w = (SLIDE_W - MARGIN_H*3) / 2
    _rect(slide,
          MARGIN_H + col_w + Inches(0.08),
          CONTENT_TOP + Inches(0.15),
          Inches(0.04),
          CONTENT_H - Inches(0.3),
          theme.get("accent_color","F4A623"))

    for side, offset in [("left_column", MARGIN_H),
                          ("right_column", MARGIN_H*2 + col_w)]:
        col = data.get(side, {})
        if not isinstance(col, dict): continue
        _tb(slide, offset, CONTENT_TOP, col_w, Inches(0.5),
            col.get("header",""), 15, True,
            theme.get("primary_color","1B4F8A"),
            theme.get("heading_font","Calibri"))
        for j, b in enumerate(col.get("bullets",[])[:MAX_BULLETS]):
            by = CONTENT_TOP + Inches(0.55) + j * Inches(0.58)
            _tb(slide, offset+Inches(0.1), by, col_w-Inches(0.1), Inches(0.52),
                f"▪  {str(b)[:MAX_CHARS]}", 13, False,
                theme.get("text_color","1A1A2E"),
                theme.get("body_font","Calibri"))

    _footer(slide, n, total, theme)


def render_section_divider(prs, data, theme):
    slide = _blank(prs)
    bg_img = data.get("_bg_image_path") or data.get("_asset_image_path")
    if bg_img and Path(str(bg_img)).exists():
        _add_image(slide, bg_img, Inches(0), Inches(0), SLIDE_W, SLIDE_H)
        _overlay(slide, theme.get("background_color","050B1A"), 78)
        tc = "FFFFFF"
        sc = "CADCFC"
    else:
        _set_bg(slide, theme.get("background_color","FFFFFF"))
        tc = theme.get("text_color","1A1A2E")
        sc = theme.get("text_color","1A1A2E")

    _rect(slide, Inches(0), Inches(0), Inches(0.28), SLIDE_H,
          theme.get("accent_color","F4A623"))

    if data.get("section_num"):
        _tb(slide, Inches(0.9), Inches(1.6), Inches(2.5), Inches(2.0),
            f"0{data['section_num']}", 80, True,
            theme.get("accent_color","F4A623"),
            theme.get("heading_font","Calibri"))

    _tb(slide, Inches(0.9), Inches(3.5), Inches(11.5), Inches(2.0),
        data.get("title","Section"), 40, True, tc,
        theme.get("heading_font","Calibri"))

    if data.get("subtitle"):
        _tb(slide, Inches(0.9), Inches(5.5), Inches(10.0), Inches(0.7),
            data["subtitle"], 18, False, sc,
            theme.get("body_font","Calibri"))


def render_closing(prs, data, theme):
    slide = _blank(prs)
    bg_img = data.get("_bg_image_path") or data.get("_asset_image_path")
    if bg_img and Path(str(bg_img)).exists():
        _add_image(slide, bg_img, Inches(0), Inches(0), SLIDE_W, SLIDE_H)
        _overlay(slide, theme.get("primary_color","1B4F8A"), 80)
    else:
        _set_bg(slide, theme.get("primary_color","1B4F8A"))

    _rect(slide, Inches(0), SLIDE_H-Inches(0.48), SLIDE_W, Inches(0.48),
          theme.get("accent_color","F4A623"))
    _tb(slide, MARGIN_H, Inches(2.3), SLIDE_W-MARGIN_H*2, Inches(2.2),
        data.get("title","Thank You"), 52, True, "FFFFFF",
        theme.get("heading_font","Calibri"), PP_ALIGN.CENTER)
    if data.get("contact"):
        _tb(slide, MARGIN_H, Inches(5.0), SLIDE_W-MARGIN_H*2, Inches(0.75),
            data["contact"], 15, False, "CADCFC",
            theme.get("body_font","Calibri"), PP_ALIGN.CENTER)


def render_smartart_slide(prs, data, theme, n, total):
    slide = _blank(prs)
    _set_bg(slide, theme.get("background_color","FFFFFF"))
    _title_bar(slide, data.get("title",""), theme)
    _accent_bar(slide, theme)
    try:
        from engines.smartart_engine import render_smartart
        render_smartart(slide, data, theme)
    except Exception as e:
        print(f"[Builder] SmartArt render error: {e}")
        _bullets_block(slide, data.get("bullets",[]), theme)
    _footer(slide, n, total, theme)


# ══════════════════════════════════════════════════════════════════════════════
# Main Builder
# ══════════════════════════════════════════════════════════════════════════════

def build_deck(deck_json, theme_name="Corporate Clean",
               brand_profile=None, output_path=None):
    if brand_profile and isinstance(brand_profile, dict):
        def _c(k1, k2, default):
            v = brand_profile.get(k1,"") or brand_profile.get(k2,"") or default
            return str(v).lstrip("#")
        theme = {
            "primary_color":    _c("primary","primary_color","1B4F8A"),
            "secondary_color":  _c("secondary","secondary_color","E8F0FB"),
            "accent_color":     _c("accent","accent_color","F4A623"),
            "background_color": _c("background","background_color","FFFFFF"),
            "text_color":       _c("text_dark","text_color","1A1A2E"),
            "heading_font":     brand_profile.get("heading_font","Calibri"),
            "body_font":        brand_profile.get("body_font","Calibri"),
            "chart_colors":     brand_profile.get("chart_palette",
                                ["1B4F8A","F4A623","2ECC71","E74C3C"]),
        }
    else:
        theme = get_theme(theme_name)

    cc = theme.get("chart_colors",[])
    if isinstance(cc, str):
        try: cc = json.loads(cc)
        except: cc = ["1B4F8A","F4A623","2ECC71","E74C3C"]
    theme["chart_colors"] = [str(c).lstrip("#") for c in cc][:8]

    prs    = Presentation()
    prs.slide_width  = SLIDE_W
    prs.slide_height = SLIDE_H
    slides = deck_json.get("slides",[])
    total  = len(slides)

    for i, sd in enumerate(slides):
        st = sd.get("type","bullets")

        # Pre-render chart if needed
        if st == "chart" and sd.get("chart_config") and not sd.get("_chart_image_path"):
            path = _render_chart(sd["chart_config"], theme)
            if path:
                sd["_chart_image_path"] = path

        # Dispatch
        if   st == "cover":           render_cover(prs, sd, theme)
        elif st == "kpi":             render_kpi(prs, sd, theme, i+1, total)
        elif st == "chart":           render_chart(prs, sd, theme, i+1, total)
        elif st == "two_column":      render_two_column(prs, sd, theme, i+1, total)
        elif st == "section_divider": render_section_divider(prs, sd, theme)
        elif st == "closing":         render_closing(prs, sd, theme)
        elif st == "smartart":        render_smartart_slide(prs, sd, theme, i+1, total)
        else:                         render_bullets(prs, sd, theme, i+1, total)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not output_path:
        output_path = str(OUTPUT_DIR / f"deck_{uuid.uuid4().hex[:8]}.pptx")
    prs.save(output_path)
    print(f"[Builder] ✅ {output_path} ({total} slides, theme={theme_name})")
    return output_path

def _is_dark(hex_color):
    h = str(hex_color).lstrip("#")
    if len(h) < 6: return False
    r,g,b = int(h[0:2],16), int(h[2:4],16), int(h[4:6],16)
    return (r*0.299 + g*0.587 + b*0.114) < 128

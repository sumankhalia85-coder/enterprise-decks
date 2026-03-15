"""
Brand Intelligence Engine (Enhanced)
Extracts brand schema from PDFs/PPTXs using color analysis, font detection, logo detection.
Builds persistent Brand Schema enforced deterministically via python-pptx.
"""
import os
import json
import hashlib
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, field, asdict


# ── Brand Schema ───────────────────────────────────────────────────────────────

@dataclass
class BrandSchema:
    id:              str = ""
    name:            str = "Custom Brand"

    # Color palette
    primary:         str = "1B4F8A"
    secondary:       str = "2E86AB"
    accent:          str = "F4A623"
    background:      str = "FFFFFF"
    text_dark:       str = "1A1A2E"
    text_light:      str = "FFFFFF"
    neutral:         str = "F5F5F5"
    chart_palette:   list = field(default_factory=lambda: [
        "1B4F8A","2E86AB","F4A623","E74C3C","27AE60","8E44AD","16A085"
    ])

    # Typography
    heading_font:    str = "Calibri"
    body_font:       str = "Calibri"
    mono_font:       str = "Courier New"
    heading_size:    int = 32
    body_size:       int = 18
    caption_size:    int = 12

    # Layout style
    layout_style:    str = "clean"        # clean|bold|minimal|dense
    corner_radius:   int = 4              # px for rounded elements
    border_weight:   float = 1.5          # pt for borders
    use_shadows:     bool = False

    # Spacing
    margin_h:        float = 0.6          # inches horizontal
    margin_v:        float = 0.5          # inches vertical
    element_spacing: float = 0.2          # inches between elements

    # Chart style
    chart_style:     str = "flat"         # flat|outlined|gradient
    chart_gridlines: bool = True
    chart_legend:    bool = True

    # Logo
    logo_path:       Optional[str] = None
    logo_position:   str = "top_right"   # top_right|top_left|bottom_right

    # Metadata
    source_file:     str = ""
    confidence:      float = 0.0          # 0–1 confidence in extraction


def schema_to_dict(schema: BrandSchema) -> dict:
    return asdict(schema)


def dict_to_schema(d: dict) -> BrandSchema:
    return BrandSchema(**{k: v for k, v in d.items() if k in BrandSchema.__dataclass_fields__})


# ── Color Extraction ───────────────────────────────────────────────────────────

def extract_dominant_colors(image_path: str, n: int = 6) -> list:
    """
    Extract dominant colors from an image using Pillow.
    Returns list of hex color strings.
    """
    colors = []
    try:
        from PIL import Image
        import colorsys

        img = Image.open(image_path).convert("RGB")
        img = img.resize((150, 150))  # Fast quantize

        # Quantize to n colors
        quantized = img.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
        palette   = quantized.getpalette()[:n*3]

        for i in range(0, len(palette), 3):
            r, g, b = palette[i], palette[i+1], palette[i+2]
            # Skip near-white and near-black (backgrounds/text)
            brightness = (r + g + b) / 3
            if 30 < brightness < 230:
                colors.append(f"{r:02X}{g:02X}{b:02X}")

        return colors[:n]

    except Exception as e:
        print(f"[BrandIntelligence] Color extraction failed: {e}")
        return []


def extract_brand_from_pdf(pdf_path: str) -> BrandSchema:
    """
    Extract brand schema from a PDF brand guideline document.
    Uses PyMuPDF for image extraction + color analysis + text parsing.
    """
    schema = BrandSchema(
        id=hashlib.md5(pdf_path.encode()).hexdigest()[:10],
        source_file=pdf_path,
    )

    try:
        import fitz
        doc = fitz.open(pdf_path)

        all_colors   = []
        all_fonts    = []
        logo_found   = False
        page_texts   = []

        for page_num, page in enumerate(doc[:5]):  # Scan first 5 pages
            # Extract text and fonts
            blocks = page.get_text("dict").get("blocks", [])
            for block in blocks:
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        font   = span.get("font", "")
                        color  = span.get("color", 0)
                        size   = span.get("size", 0)
                        text   = span.get("text", "").strip()

                        if font and font not in all_fonts:
                            all_fonts.append(font)

                        # Convert pptx color int to hex
                        if color and color != 0:
                            hex_c = f"{color:06X}"
                            if hex_c not in all_colors:
                                all_colors.append(hex_c)

                        if text:
                            page_texts.append((size, text))

            # Extract images for color analysis
            images = page.get_images(full=True)
            for img_ref in images[:3]:
                try:
                    xref      = img_ref[0]
                    base_img  = doc.extract_image(xref)
                    img_bytes = base_img["image"]

                    if len(img_bytes) > 5000:
                        tmp_path = f"/tmp/brand_img_{page_num}.png"
                        with open(tmp_path, "wb") as f:
                            f.write(img_bytes)

                        # First large image might be logo
                        if not logo_found and len(img_bytes) > 20000:
                            schema.logo_path = tmp_path
                            logo_found = True

                        colors = extract_dominant_colors(tmp_path, 5)
                        all_colors.extend(colors)

                except Exception:
                    pass

        doc.close()

        # Apply extracted colors to schema
        unique_colors = list(dict.fromkeys(all_colors))  # Preserve order, dedupe
        if len(unique_colors) >= 1:
            schema.primary   = unique_colors[0]
        if len(unique_colors) >= 2:
            schema.secondary = unique_colors[1]
        if len(unique_colors) >= 3:
            schema.accent    = unique_colors[2]
        if len(unique_colors) >= 4:
            schema.chart_palette = unique_colors[:7]

        # Apply fonts
        if all_fonts:
            schema.heading_font = _clean_font_name(all_fonts[0])
            schema.body_font    = _clean_font_name(all_fonts[min(1, len(all_fonts)-1)])

        # Infer layout style from text density
        total_text_chars = sum(len(t) for _, t in page_texts)
        if total_text_chars > 3000:
            schema.layout_style = "dense"
        elif total_text_chars < 500:
            schema.layout_style = "minimal"
        else:
            schema.layout_style = "clean"

        schema.confidence = min(0.9, 0.3 + len(unique_colors) * 0.1 + len(all_fonts) * 0.05)
        print(f"[BrandIntelligence] Extracted from PDF — {len(unique_colors)} colors, {len(all_fonts)} fonts, confidence={schema.confidence:.2f}")

    except ImportError:
        print("[BrandIntelligence] PyMuPDF not available — using LLM fallback")
        schema = _llm_brand_extraction(pdf_path, schema)
    except Exception as e:
        print(f"[BrandIntelligence] PDF brand extraction error: {e}")

    return schema


def extract_brand_from_pptx(pptx_path: str) -> BrandSchema:
    """
    Extract brand schema from a PPTX template.
    High-confidence extraction via python-pptx.
    """
    schema = BrandSchema(
        id=hashlib.md5(pptx_path.encode()).hexdigest()[:10],
        source_file=pptx_path,
    )

    try:
        from pptx import Presentation
        from pptx.util import Pt
        from pptx.dml.color import RGBColor

        prs = Presentation(pptx_path)
        colors  = []
        fonts   = []
        shapes_count = 0

        for slide in list(prs.slides)[:5]:
            for shape in slide.shapes:
                shapes_count += 1

                # Extract fill colors
                try:
                    if shape.fill.type is not None:
                        fg = shape.fill.fore_color
                        if fg.type is not None:
                            rgb = str(fg.rgb)
                            if rgb not in colors and rgb != "000000" and rgb != "FFFFFF":
                                colors.append(rgb)
                except Exception:
                    pass

                # Extract text/font info
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            font = run.font
                            if font.name and font.name not in fonts:
                                fonts.append(font.name)
                            try:
                                if font.color.rgb:
                                    rgb = str(font.color.rgb)
                                    if rgb not in colors:
                                        colors.append(rgb)
                            except Exception:
                                pass

                # Detect images/logos
                if shape.shape_type == 13:
                    try:
                        img_blob = shape.image.blob
                        if len(img_blob) > 5000 and not schema.logo_path:
                            logo_path = f"/tmp/brand_logo_{schema.id}.png"
                            with open(logo_path, "wb") as f:
                                f.write(img_blob)
                            schema.logo_path = logo_path
                    except Exception:
                        pass

        # Apply to schema
        unique_colors = list(dict.fromkeys(colors))
        if unique_colors:
            schema.primary   = unique_colors[0]
        if len(unique_colors) > 1:
            schema.secondary = unique_colors[1]
        if len(unique_colors) > 2:
            schema.accent    = unique_colors[2]
        if len(unique_colors) > 3:
            schema.chart_palette = unique_colors[:7]

        if fonts:
            schema.heading_font = fonts[0]
            schema.body_font    = fonts[min(1, len(fonts)-1)]

        schema.confidence = min(0.95, 0.5 + len(unique_colors) * 0.06 + len(fonts) * 0.04)
        print(f"[BrandIntelligence] Extracted from PPTX — {len(unique_colors)} colors, {len(fonts)} fonts")

    except Exception as e:
        print(f"[BrandIntelligence] PPTX brand extraction error: {e}")

    return schema


# ── Brand Schema Persistence ───────────────────────────────────────────────────

def save_brand_schema(schema: BrandSchema) -> str:
    """Save brand schema to database. Returns schema ID."""
    from database.schema import get_connection
    conn = get_connection()
    cur  = conn.cursor()

    d = schema_to_dict(schema)
    cur.execute("""
        INSERT OR REPLACE INTO brand_schemas
        (id, name, primary_color, secondary_color, accent_color, background_color,
         text_dark_color, heading_font, body_font, layout_style, chart_palette,
         logo_path, margin_h, margin_v, chart_style, source_file, confidence, raw_json)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        schema.id, schema.name, schema.primary, schema.secondary, schema.accent,
        schema.background, schema.text_dark, schema.heading_font, schema.body_font,
        schema.layout_style, json.dumps(schema.chart_palette), schema.logo_path,
        schema.margin_h, schema.margin_v, schema.chart_style, schema.source_file,
        schema.confidence, json.dumps(d)
    ))
    conn.commit()
    conn.close()
    return schema.id


def load_brand_schema(schema_id: str) -> Optional[BrandSchema]:
    """Load brand schema from database."""
    try:
        from database.schema import get_connection
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("SELECT raw_json FROM brand_schemas WHERE id = ?", (schema_id,))
        row = cur.fetchone()
        conn.close()
        if row:
            d = json.loads(row[0])
            return dict_to_schema(d)
    except Exception as e:
        print(f"[BrandIntelligence] Load schema failed: {e}")
    return None


def apply_brand_to_slide(slide_obj, schema: BrandSchema, slide_type: str):
    """
    Apply brand schema deterministically to a python-pptx slide object.
    Enforces colors, fonts, spacing — no LLM involvement.
    """
    from pptx.util import Pt, Emu
    from pptx.dml.color import RGBColor

    def hex_to_rgb(hex_str: str) -> RGBColor:
        hex_str = hex_str.lstrip("#")
        if len(hex_str) != 6:
            return RGBColor(0x1B, 0x4F, 0x8A)
        return RGBColor(int(hex_str[0:2],16), int(hex_str[2:4],16), int(hex_str[4:6],16))

    for shape in slide_obj.shapes:
        if not shape.has_text_frame:
            continue
        for para in shape.text_frame.paragraphs:
            for run in para.runs:
                try:
                    if shape.name and "title" in shape.name.lower():
                        run.font.name = schema.heading_font
                        run.font.color.rgb = hex_to_rgb(schema.primary)
                    else:
                        run.font.name = schema.body_font
                        run.font.color.rgb = hex_to_rgb(schema.text_dark)
                except Exception:
                    pass


# ── Helpers ────────────────────────────────────────────────────────────────────

def _clean_font_name(font: str) -> str:
    """Clean extracted font name."""
    # Remove style suffixes
    for suffix in ["-Bold", "-Regular", "-Italic", ",Bold", ",Italic"]:
        font = font.replace(suffix, "")
    return font.strip() or "Calibri"


def _llm_brand_extraction(pdf_path: str, schema: BrandSchema) -> BrandSchema:
    """Fallback: use LLM to extract brand info from PDF text."""
    try:
        import fitz
        doc   = fitz.open(pdf_path)
        text  = "\n".join([page.get_text() for page in doc[:3]])
        doc.close()

        import os, json
        from openai import OpenAI
        client  = OpenAI(api_key=os.environ.get("OPENAI_API_KEY",""))
        prompt  = f"""Extract brand information from this brand guideline text.
Return JSON only with keys: primary_color (hex), secondary_color (hex), accent_color (hex), heading_font, body_font, layout_style (clean/bold/minimal/dense).

Text:
{text[:2000]}"""

        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role":"user","content":prompt}],
            temperature=0,
            response_format={"type":"json_object"},
        )
        d = json.loads(resp.choices[0].message.content)
        for k, v in d.items():
            if hasattr(schema, k) and v:
                setattr(schema, k, str(v).lstrip("#"))
        schema.confidence = 0.5

    except Exception as e:
        print(f"[BrandIntelligence] LLM fallback failed: {e}")

    return schema

"""
Brand & Theme Engine
Handles built-in themes, brand profile extraction, and brand compliance
"""
import json
import uuid
import re
from dataclasses import dataclass, asdict
from typing import Optional
from database.schema import get_connection

# ─── Built-in Themes ──────────────────────────────────────────────────────────

BUILT_IN_THEMES = {
    "Corporate Clean": {
        "primary_color": "1B4F8A",
        "secondary_color": "E8F0FB",
        "accent_color": "F4A623",
        "background_color": "FFFFFF",
        "text_color": "1A1A2E",
        "heading_font": "Calibri",
        "body_font": "Calibri",
        "chart_bg": "F5F7FF",
        "chart_colors": ["1B4F8A", "F4A623", "2ECC71", "E74C3C", "9B59B6"],
        "visual_density": "medium",
        "style": "light"
    },
    "Executive Dark": {
        "primary_color": "1E2761",
        "secondary_color": "2A3990",
        "accent_color": "7EC8E3",
        "background_color": "0D1117",
        "text_color": "E8EDF5",
        "heading_font": "Calibri",
        "body_font": "Calibri",
        "chart_bg": "1A2035",
        "chart_colors": ["7EC8E3", "F4A623", "2ECC71", "E74C3C", "BB86FC"],
        "visual_density": "medium",
        "style": "dark"
    },
    "Consulting Minimal": {
        "primary_color": "2C3E50",
        "secondary_color": "ECF0F1",
        "accent_color": "E74C3C",
        "background_color": "FAFAFA",
        "text_color": "2C3E50",
        "heading_font": "Calibri",
        "body_font": "Calibri",
        "chart_bg": "FFFFFF",
        "chart_colors": ["2C3E50", "E74C3C", "3498DB", "27AE60", "F39C12"],
        "visual_density": "low",
        "style": "light"
    },
    "Futuristic": {
        "primary_color": "00D4FF",
        "secondary_color": "7B2FBE",
        "accent_color": "FF6B6B",
        "background_color": "050B1A",
        "text_color": "E0F4FF",
        "heading_font": "Calibri",
        "body_font": "Calibri",
        "chart_bg": "0A1628",
        "chart_colors": ["00D4FF", "7B2FBE", "FF6B6B", "00FF88", "FFD700"],
        "visual_density": "high",
        "style": "dark"
    },
    "Investor Pitch": {
        "primary_color": "034078",
        "secondary_color": "0074D9",
        "accent_color": "00B4D8",
        "background_color": "FFFFFF",
        "text_color": "001F3F",
        "heading_font": "Calibri",
        "body_font": "Calibri",
        "chart_bg": "F0F8FF",
        "chart_colors": ["034078", "0074D9", "00B4D8", "2ECC71", "FF851B"],
        "visual_density": "medium",
        "style": "light"
    }
}

def get_theme(theme_name: str) -> dict:
    """Get theme config by name"""
    return BUILT_IN_THEMES.get(theme_name, BUILT_IN_THEMES["Corporate Clean"])

def list_themes() -> list:
    return list(BUILT_IN_THEMES.keys())

def hex_to_rgb(hex_color: str) -> tuple:
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hex(r, g, b) -> str:
    return f"{r:02X}{g:02X}{b:02X}"

# ─── Brand Profile Persistence ────────────────────────────────────────────────

def save_brand_profile(profile: dict) -> str:
    """Save brand profile to DB, return ID"""
    conn = get_connection()
    cur = conn.cursor()
    profile_id = profile.get("id", str(uuid.uuid4()))
    cur.execute("""
        INSERT OR REPLACE INTO brand_profiles 
        (id, name, primary_color, secondary_color, accent_color, background_color,
         text_color, heading_font, body_font, visual_density, tone_hints, chart_style, raw_metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        profile_id,
        profile.get("name", "Custom Brand"),
        profile.get("primary_color", "1B4F8A"),
        profile.get("secondary_color", "E8F0FB"),
        profile.get("accent_color", "F4A623"),
        profile.get("background_color", "FFFFFF"),
        profile.get("text_color", "1A1A2E"),
        profile.get("heading_font", "Calibri"),
        profile.get("body_font", "Calibri"),
        profile.get("visual_density", "medium"),
        json.dumps(profile.get("tone_hints", [])),
        json.dumps(profile.get("chart_style", {})),
        json.dumps(profile.get("raw_metadata", {}))
    ))
    conn.commit()
    conn.close()
    return profile_id

def load_brand_profile(profile_id: str) -> Optional[dict]:
    """Load brand profile from DB"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM brand_profiles WHERE id = ?", (profile_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        d = dict(row)
        d["tone_hints"] = json.loads(d.get("tone_hints") or "[]")
        d["chart_style"] = json.loads(d.get("chart_style") or "{}")
        return d
    return None

# ─── Brand Compliance Guardian ─────────────────────────────────────────────────

def compliance_check(slide_data: dict, brand: dict) -> dict:
    """
    Check slide data against brand profile and return corrections.
    Fully deterministic - no LLM involved.
    """
    issues = []
    corrections = {}

    slide_bg = slide_data.get("background_color", "")
    if slide_bg and brand.get("background_color"):
        if slide_bg.upper() != brand["background_color"].upper():
            issues.append(f"Background color mismatch: {slide_bg} vs brand {brand['background_color']}")
            corrections["background_color"] = brand["background_color"]

    slide_font = slide_data.get("font", "")
    if slide_font and brand.get("heading_font"):
        if slide_font.lower() != brand["heading_font"].lower():
            issues.append(f"Font mismatch: {slide_font} vs brand {brand['heading_font']}")
            corrections["font"] = brand["heading_font"]

    return {"compliant": len(issues) == 0, "issues": issues, "corrections": corrections}

# ─── PPTX Brand Extractor ──────────────────────────────────────────────────────

def extract_brand_from_pptx(pptx_path: str) -> dict:
    """Extract brand/theme from uploaded PPTX template"""
    try:
        from pptx import Presentation
        from pptx.util import Pt
        from pptx.dml.color import RGBColor

        prs = Presentation(pptx_path)
        colors = []
        fonts = []

        for slide in prs.slides[:3]:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        for run in para.runs:
                            if run.font.name:
                                fonts.append(run.font.name)
                            if run.font.color and run.font.color.type:
                                try:
                                    rgb = run.font.color.rgb
                                    colors.append(str(rgb))
                                except:
                                    pass
                if shape.fill and shape.fill.type:
                    try:
                        fg = shape.fill.fore_color
                        if fg and fg.type:
                            colors.append(str(fg.rgb))
                    except:
                        pass

        # Deduplicate and take top colors
        from collections import Counter
        top_colors = [c for c, _ in Counter(colors).most_common(5)]
        top_fonts = [f for f, _ in Counter(fonts).most_common(2)]

        profile = {
            "primary_color": top_colors[0] if top_colors else "1B4F8A",
            "secondary_color": top_colors[1] if len(top_colors) > 1 else "E8F0FB",
            "accent_color": top_colors[2] if len(top_colors) > 2 else "F4A623",
            "background_color": "FFFFFF",
            "text_color": "1A1A2E",
            "heading_font": top_fonts[0] if top_fonts else "Calibri",
            "body_font": top_fonts[1] if len(top_fonts) > 1 else "Calibri",
            "visual_density": "medium",
            "source": "pptx_extraction"
        }
        return profile
    except Exception as e:
        return {"error": str(e), "primary_color": "1B4F8A", "heading_font": "Calibri", "body_font": "Calibri"}

# ─── AI-Assisted PDF Brand Extraction ─────────────────────────────────────────

def parse_brand_from_ai_response(ai_response: str) -> dict:
    """Parse LLM JSON response for brand extraction"""
    try:
        # Try to find JSON block
        match = re.search(r'\{.*\}', ai_response, re.DOTALL)
        if match:
            return json.loads(match.group())
    except:
        pass
    # Fallback defaults
    return {
        "primary_color": "1B4F8A",
        "secondary_color": "E8F0FB",
        "accent_color": "F4A623",
        "background_color": "FFFFFF",
        "text_color": "1A1A2E",
        "heading_font": "Calibri",
        "body_font": "Calibri",
        "visual_density": "medium",
        "tone_hints": ["professional", "clear"]
    }

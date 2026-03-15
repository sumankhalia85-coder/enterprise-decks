"""
Visual Intent Engine
Determines visual strategy, density, and asset type per slide.
Geometry-aware for 16:9 format (13.33" x 7.5").
"""
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class VisualType(str, Enum):
    ABSTRACT       = "abstract"        # Conceptual, metaphorical
    ANALYTICAL     = "analytical"      # Data, charts, numbers
    HUMAN_CENTRIC  = "human_centric"   # People, teams, customers
    ARCHITECTURAL  = "architectural"   # Systems, structure, process
    ENVIRONMENTAL  = "environmental"   # Markets, geography, landscape
    TYPOGRAPHIC    = "typographic"     # Text-dominant, minimal image
    NONE           = "none"            # No image needed


class ImagePlacement(str, Enum):
    BACKGROUND_FULL  = "background_full"   # Full bleed, low opacity
    BACKGROUND_HALF  = "background_half"   # Right half panel
    INLINE_ACCENT    = "inline_accent"     # Small accent image
    NONE             = "none"


@dataclass
class SlideVisualSpec:
    visual_type:      VisualType
    placement:        ImagePlacement
    opacity:          float           # 0.0–1.0 for background images
    image_query:      str             # Search query for stock/AI image
    ai_prompt:        str             # DALL-E prompt if AI generation used
    use_ai:           bool            # True = DALL-E, False = stock
    whitespace_ratio: float           # Target whitespace (0.3–0.7)
    text_regions:     list            # List of text region descriptors
    chart_size:       Optional[str]   # "small"|"medium"|"large"|None
    image_width_pct:  float           # % of slide width for image
    image_height_pct: float           # % of slide height for image


# ── Slide type → visual strategy ──────────────────────────────────────────────

SLIDE_VISUAL_STRATEGIES = {
    "cover": {
        "visual_type":      VisualType.ABSTRACT,
        "placement":        ImagePlacement.BACKGROUND_HALF,
        "opacity":          0.85,
        "use_ai":           True,
        "whitespace_ratio": 0.45,
        "chart_size":       None,
        "image_width_pct":  0.45,
        "image_height_pct": 1.0,
    },
    "kpi": {
        "visual_type":      VisualType.TYPOGRAPHIC,
        "placement":        ImagePlacement.NONE,
        "opacity":          0.0,
        "use_ai":           False,
        "whitespace_ratio": 0.50,
        "chart_size":       None,
        "image_width_pct":  0.0,
        "image_height_pct": 0.0,
    },
    "chart": {
        "visual_type":      VisualType.ANALYTICAL,
        "placement":        ImagePlacement.NONE,
        "opacity":          0.0,
        "use_ai":           False,
        "whitespace_ratio": 0.25,
        "chart_size":       "large",
        "image_width_pct":  0.0,
        "image_height_pct": 0.0,
    },
    "bullets": {
        "visual_type":      VisualType.ABSTRACT,
        "placement":        ImagePlacement.BACKGROUND_HALF,
        "opacity":          0.12,
        "use_ai":           False,
        "whitespace_ratio": 0.40,
        "chart_size":       None,
        "image_width_pct":  0.35,
        "image_height_pct": 0.75,
    },
    "two_column": {
        "visual_type":      VisualType.TYPOGRAPHIC,
        "placement":        ImagePlacement.NONE,
        "opacity":          0.0,
        "use_ai":           False,
        "whitespace_ratio": 0.35,
        "chart_size":       None,
        "image_width_pct":  0.0,
        "image_height_pct": 0.0,
    },
    "section_divider": {
        "visual_type":      VisualType.ABSTRACT,
        "placement":        ImagePlacement.BACKGROUND_FULL,
        "opacity":          0.15,
        "use_ai":           True,
        "whitespace_ratio": 0.60,
        "chart_size":       None,
        "image_width_pct":  1.0,
        "image_height_pct": 1.0,
    },
    "closing": {
        "visual_type":      VisualType.ABSTRACT,
        "placement":        ImagePlacement.BACKGROUND_FULL,
        "opacity":          0.20,
        "use_ai":           True,
        "whitespace_ratio": 0.55,
        "chart_size":       None,
        "image_width_pct":  1.0,
        "image_height_pct": 1.0,
    },
}

# ── Deck type → visual persona ─────────────────────────────────────────────────

DECK_TYPE_VISUAL_PERSONA = {
    "Executive Review":      {"style": "minimal, corporate, clean lines", "palette_hint": "neutral, professional"},
    "Investor Deck":         {"style": "bold, confident, growth-oriented", "palette_hint": "deep blue, white, gold accents"},
    "Strategy Presentation": {"style": "structured, forward-looking, architectural", "palette_hint": "navy, slate, white"},
    "Sales Pitch":           {"style": "dynamic, human-centric, warm", "palette_hint": "energetic, approachable"},
    "Research Insights":     {"style": "analytical, precise, data-rich", "palette_hint": "cool tones, clinical"},
    "Custom Deck":           {"style": "versatile, balanced", "palette_hint": "neutral"},
}


def infer_visual_spec(slide: dict, deck_type: str, theme: str, brand_schema: dict = None) -> SlideVisualSpec:
    """
    Given a slide dict, infer the complete visual specification.
    """
    slide_type  = slide.get("type", "bullets")
    title       = slide.get("title", "")
    bullets     = slide.get("bullets", [])
    insight     = slide.get("insight", "")

    strategy  = SLIDE_VISUAL_STRATEGIES.get(slide_type, SLIDE_VISUAL_STRATEGIES["bullets"])
    persona   = DECK_TYPE_VISUAL_PERSONA.get(deck_type, DECK_TYPE_VISUAL_PERSONA["Custom Deck"])

    # Infer semantic query from slide content
    content_text = f"{title} {' '.join(bullets[:3])} {insight}".strip()
    image_query  = _build_stock_query(slide_type, title, deck_type)
    ai_prompt    = _build_ai_prompt(slide_type, title, content_text, deck_type, theme, persona)

    return SlideVisualSpec(
        visual_type      = strategy["visual_type"],
        placement        = strategy["placement"],
        opacity          = strategy["opacity"],
        image_query      = image_query,
        ai_prompt        = ai_prompt,
        use_ai           = strategy["use_ai"],
        whitespace_ratio = strategy["whitespace_ratio"],
        text_regions     = _infer_text_regions(slide_type),
        chart_size       = strategy["chart_size"],
        image_width_pct  = strategy["image_width_pct"],
        image_height_pct = strategy["image_height_pct"],
    )


def _build_stock_query(slide_type: str, title: str, deck_type: str) -> str:
    """Build a targeted Unsplash search query."""
    base_queries = {
        "cover":           f"professional business {deck_type.lower()} concept minimal",
        "kpi":             "data metrics dashboard minimal abstract",
        "chart":           "business analytics data visualization",
        "bullets":         f"{title[:30]} business concept minimal",
        "two_column":      "business comparison strategy clean",
        "section_divider": "abstract minimal geometric corporate",
        "closing":         "professional thank you business handshake team",
    }
    query = base_queries.get(slide_type, f"{title[:30]} business minimal")
    # Strip special chars
    return query.replace("&", "and").replace("/", " ").strip()


def _build_ai_prompt(slide_type: str, title: str, content: str, deck_type: str, theme: str, persona: dict) -> str:
    """Build a DALL-E prompt for enterprise-grade image generation."""
    style_suffix = (
        "Minimalist enterprise photography style. "
        "No text, no logos, no people's faces. "
        "Soft lighting, desaturated color palette, presentation-grade. "
        "16:9 aspect ratio composition. Clean, professional, boardroom-appropriate."
    )
    persona_style = persona.get("style", "professional, minimal")

    prompts = {
        "cover": f"Abstract conceptual art representing {deck_type}: {title}. {persona_style} aesthetic. {style_suffix}",
        "section_divider": f"Minimalist geometric abstract background for section: {title}. Subtle depth and texture. {style_suffix}",
        "closing": f"Professional abstract closing visual. Sense of completion and forward momentum. {persona_style}. {style_suffix}",
        "bullets": f"Abstract metaphorical visual concept for: {title[:50]}. {persona_style}. {style_suffix}",
    }
    return prompts.get(slide_type, f"Abstract professional visual for business presentation slide about: {title[:60]}. {style_suffix}")


def _infer_text_regions(slide_type: str) -> list:
    """Describe text layout regions for geometry awareness."""
    regions = {
        "cover":           [{"id": "title", "x_pct": 0.05, "y_pct": 0.3, "w_pct": 0.5, "h_pct": 0.4}],
        "kpi":             [{"id": "stats", "x_pct": 0.1, "y_pct": 0.2, "w_pct": 0.8, "h_pct": 0.6}],
        "chart":           [{"id": "chart", "x_pct": 0.1, "y_pct": 0.15, "w_pct": 0.75, "h_pct": 0.65}],
        "bullets":         [{"id": "text", "x_pct": 0.05, "y_pct": 0.2, "w_pct": 0.58, "h_pct": 0.65}],
        "two_column":      [{"id": "left", "x_pct": 0.05, "y_pct": 0.2, "w_pct": 0.44, "h_pct": 0.65}, {"id": "right", "x_pct": 0.51, "y_pct": 0.2, "w_pct": 0.44, "h_pct": 0.65}],
        "section_divider": [{"id": "title", "x_pct": 0.1, "y_pct": 0.35, "w_pct": 0.8, "h_pct": 0.3}],
        "closing":         [{"id": "title", "x_pct": 0.15, "y_pct": 0.3, "w_pct": 0.7, "h_pct": 0.4}],
    }
    return regions.get(slide_type, [])

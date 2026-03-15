"""
Cognitive Asset Engine
Parses uploaded PDFs/PPTXs to extract images, charts, tables.
Indexes and semantically matches extracted assets to slide topics.
"""
import os
import io
import json
import hashlib
from pathlib import Path
from typing import Optional


_ASSET_DIR = Path(os.environ.get("DECK_ASSET_DIR", "/tmp/deck_assets"))
_ASSET_DIR.mkdir(parents=True, exist_ok=True)

_ASSET_INDEX: dict = {}  # In-memory index: hash → {path, description, tags}


# ── PDF Asset Extraction ───────────────────────────────────────────────────────

def extract_assets_from_pdf(pdf_path: str) -> list:
    """
    Extract images, tables, and text blocks from a PDF.
    Returns list of asset dicts with path, type, page, description.
    """
    assets = []
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(pdf_path)

        for page_num, page in enumerate(doc):
            # Extract images
            image_list = page.get_images(full=True)
            for img_index, img_ref in enumerate(image_list):
                try:
                    xref    = img_ref[0]
                    base_img = doc.extract_image(xref)
                    img_bytes = base_img["image"]
                    ext       = base_img["ext"]

                    # Only keep reasonably sized images (> 10KB)
                    if len(img_bytes) < 10240:
                        continue

                    img_hash = hashlib.md5(img_bytes).hexdigest()[:10]
                    img_path = _ASSET_DIR / f"pdf_img_{img_hash}.{ext}"

                    if not img_path.exists():
                        with open(img_path, "wb") as f:
                            f.write(img_bytes)

                    # Get surrounding text for context
                    context_text = page.get_text("text")[:200]
                    tags = _infer_asset_tags(context_text, "image")

                    asset = {
                        "path":        str(img_path),
                        "type":        "image",
                        "page":        page_num + 1,
                        "description": context_text[:100].strip(),
                        "tags":        tags,
                        "hash":        img_hash,
                        "size_bytes":  len(img_bytes),
                    }
                    assets.append(asset)
                    _ASSET_INDEX[img_hash] = asset

                except Exception as e:
                    print(f"[AssetEngine] Image extract error p{page_num} img{img_index}: {e}")

            # Extract tables (detect via text blocks with tabular structure)
            blocks = page.get_text("blocks")
            for block in blocks:
                text = block[4] if len(block) > 4 else ""
                if _looks_like_table(text):
                    table_hash = hashlib.md5(text.encode()).hexdigest()[:10]
                    asset = {
                        "path":        None,
                        "type":        "table",
                        "page":        page_num + 1,
                        "description": text[:200].strip(),
                        "tags":        _infer_asset_tags(text, "table"),
                        "hash":        table_hash,
                        "raw_text":    text,
                    }
                    assets.append(asset)

        doc.close()
        print(f"[AssetEngine] Extracted {len(assets)} assets from {Path(pdf_path).name}")

    except ImportError:
        print("[AssetEngine] PyMuPDF not installed — skipping PDF asset extraction")
    except Exception as e:
        print(f"[AssetEngine] PDF extraction failed: {e}")

    return assets


def extract_assets_from_pptx(pptx_path: str) -> list:
    """
    Extract images and charts from a PPTX file.
    """
    assets = []
    try:
        from pptx import Presentation
        from pptx.util import Inches

        prs = Presentation(pptx_path)
        for slide_num, slide in enumerate(prs.slides):
            for shape in slide.shapes:
                # Extract images
                if shape.shape_type == 13:  # MSO_SHAPE_TYPE.PICTURE
                    try:
                        img_blob  = shape.image.blob
                        img_ext   = shape.image.ext
                        img_hash  = hashlib.md5(img_blob).hexdigest()[:10]
                        img_path  = _ASSET_DIR / f"pptx_img_{img_hash}.{img_ext}"

                        if not img_path.exists():
                            with open(img_path, "wb") as f:
                                f.write(img_blob)

                        asset = {
                            "path":        str(img_path),
                            "type":        "image",
                            "page":        slide_num + 1,
                            "description": f"Image from slide {slide_num + 1}",
                            "tags":        ["visual", "image"],
                            "hash":        img_hash,
                            "size_bytes":  len(img_blob),
                        }
                        assets.append(asset)
                        _ASSET_INDEX[img_hash] = asset

                    except Exception as e:
                        print(f"[AssetEngine] PPTX image error: {e}")

                # Extract chart data
                if shape.has_chart:
                    try:
                        chart = shape.chart
                        asset = {
                            "path":        None,
                            "type":        "chart",
                            "page":        slide_num + 1,
                            "description": f"Chart: {chart.chart_type}",
                            "tags":        ["chart", "data", "analytics"],
                            "chart_type":  str(chart.chart_type),
                        }
                        assets.append(asset)
                    except Exception as e:
                        print(f"[AssetEngine] PPTX chart error: {e}")

        print(f"[AssetEngine] Extracted {len(assets)} assets from PPTX")

    except ImportError:
        print("[AssetEngine] python-pptx not installed")
    except Exception as e:
        print(f"[AssetEngine] PPTX extraction failed: {e}")

    return assets


# ── Semantic Asset Matching ────────────────────────────────────────────────────

def match_assets_to_slide(slide: dict, assets: list) -> list:
    """
    Semantically match extracted assets to a slide.
    Returns ranked list of relevant assets.
    """
    if not assets:
        return []

    slide_text = " ".join([
        slide.get("title", ""),
        slide.get("body", ""),
        " ".join(slide.get("bullets", [])),
        slide.get("insight", ""),
    ]).lower()

    slide_tokens = set(_tokenize(slide_text))
    scored = []

    for asset in assets:
        desc_tokens = set(_tokenize(asset.get("description", "")))
        tag_tokens  = set(asset.get("tags", []))
        overlap     = slide_tokens & (desc_tokens | tag_tokens)
        score       = len(overlap)

        if score > 0:
            scored.append((score, asset))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [a for _, a in scored[:3]]


def get_best_asset_for_slide(slide: dict, assets: list) -> Optional[dict]:
    """Returns the single best matching asset (image type preferred)."""
    matches = match_assets_to_slide(slide, assets)
    # Prefer image assets
    for a in matches:
        if a["type"] == "image" and a.get("path"):
            return a
    return matches[0] if matches else None


# ── Helpers ────────────────────────────────────────────────────────────────────

def _tokenize(text: str) -> list:
    import re
    words = re.findall(r'\b[a-z]{3,}\b', text.lower())
    stopwords = {"the","and","for","with","this","that","from","are","was","will","our","its","their"}
    return [w for w in words if w not in stopwords]


def _looks_like_table(text: str) -> bool:
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    if len(lines) < 3:
        return False
    tab_lines = sum(1 for l in lines if "\t" in l or "  " in l)
    return tab_lines / len(lines) > 0.5


def _infer_asset_tags(text: str, asset_type: str) -> list:
    tags = [asset_type]
    keywords = {
        "revenue": "financial", "growth": "growth", "market": "market",
        "customer": "customer", "product": "product", "team": "team",
        "strategy": "strategy", "risk": "risk", "data": "data",
        "chart": "analytics", "table": "data", "graph": "analytics",
    }
    text_lower = text.lower()
    for kw, tag in keywords.items():
        if kw in text_lower and tag not in tags:
            tags.append(tag)
    return tags

"""
Stock Image Intelligence Engine
Unsplash (primary) → Pexels (fallback) → DALL-E (AI) → None
"""
import os
import json
import hashlib
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Optional

_CACHE_DIR = Path(os.environ.get("DECK_CACHE_DIR", "/tmp/deck_img_cache"))
_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def _keys():
    """Read keys fresh every call — so .env changes take effect."""
    return (
        os.environ.get("UNSPLASH_ACCESS_KEY", "").strip(),
        os.environ.get("PEXELS_API_KEY", "").strip(),
    )


def _cache_key(query: str, source: str) -> str:
    return hashlib.md5(f"{source}:{query}".encode()).hexdigest()[:12]


def _cached_path(key: str) -> Path:
    return _CACHE_DIR / f"{key}.jpg"


def fetch_stock_image(query: str, orientation: str = "landscape") -> Optional[str]:
    """Fetch stock image. Tries Unsplash → Pexels → None."""
    unsplash_key, pexels_key = _keys()
    cache = _cached_path(_cache_key(query, "stock"))
    if cache.exists():
        return str(cache)

    if unsplash_key:
        path = _fetch_unsplash(query, orientation, cache, unsplash_key)
        if path:
            return path

    if pexels_key:
        path = _fetch_pexels(query, orientation, cache, pexels_key)
        if path:
            return path

    print(f"[StockEngine] No image found for '{query}'. Keys set: unsplash={bool(unsplash_key)}, pexels={bool(pexels_key)}")
    return None


def _fetch_unsplash(query: str, orientation: str, cache_path: Path, key: str) -> Optional[str]:
    """
    Unsplash API v1 — correct endpoint is /search/photos
    Docs: https://unsplash.com/documentation#search-photos
    """
    try:
        params = urllib.parse.urlencode({
            "query":       query,
            "orientation": orientation,   # landscape | portrait | squarish
            "per_page":    1,
            "order_by":    "relevant",
            "content_filter": "high",
        })
        url = f"https://api.unsplash.com/search/photos?{params}"
        req = urllib.request.Request(url, headers={
            "Authorization":  f"Client-ID {key}",
            "Accept-Version": "v1",
        })
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())

        results = data.get("results", [])
        if not results:
            print(f"[StockEngine] Unsplash: 0 results for '{query}'")
            return None

        # Pick highest quality URL: full > regular > small
        urls    = results[0].get("urls", {})
        img_url = urls.get("regular") or urls.get("full") or urls.get("small", "")
        if not img_url:
            return None

        urllib.request.urlretrieve(img_url, cache_path)
        print(f"[StockEngine] Unsplash ✓ '{query}' → {cache_path.name}")
        return str(cache_path)

    except Exception as e:
        print(f"[StockEngine] Unsplash error for '{query}': {e}")
        return None


def _fetch_pexels(query: str, orientation: str, cache_path: Path, key: str) -> Optional[str]:
    """
    Pexels API v1 — search endpoint
    Docs: https://www.pexels.com/api/documentation/#photos-search
    """
    try:
        orient_map = {"landscape": "landscape", "portrait": "portrait", "squarish": "square"}
        params = urllib.parse.urlencode({
            "query":       query,
            "orientation": orient_map.get(orientation, "landscape"),
            "per_page":    1,
            "size":        "large",
        })
        url = f"https://api.pexels.com/v1/search?{params}"
        req = urllib.request.Request(url, headers={"Authorization": key})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())

        photos = data.get("photos", [])
        if not photos:
            print(f"[StockEngine] Pexels: 0 results for '{query}'")
            return None

        src     = photos[0].get("src", {})
        img_url = src.get("large2x") or src.get("large") or src.get("medium", "")
        if not img_url:
            return None

        urllib.request.urlretrieve(img_url, cache_path)
        print(f"[StockEngine] Pexels ✓ '{query}' → {cache_path.name}")
        return str(cache_path)

    except Exception as e:
        print(f"[StockEngine] Pexels error for '{query}': {e}")
        return None


def fetch_ai_image(prompt: str) -> Optional[str]:
    """
    Generate image via DALL-E 3.
    Docs: https://platform.openai.com/docs/api-reference/images/create
    """
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        print("[StockEngine] DALL-E: no OPENAI_API_KEY set")
        return None

    cache = _cached_path(_cache_key(prompt[:80], "dalle3"))
    if cache.exists():
        return str(cache)

    try:
        body = json.dumps({
            "model":   "dall-e-3",
            "prompt":  prompt[:3900],   # DALL-E 3 max 4000 chars
            "n":       1,
            "size":    "1792x1024",     # Best 16:9 option
            "quality": "standard",
            "style":   "natural",
        }).encode()

        req = urllib.request.Request(
            "https://api.openai.com/v1/images/generations",
            data=body,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type":  "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read())

        img_url = data["data"][0]["url"]
        urllib.request.urlretrieve(img_url, cache)
        print(f"[StockEngine] DALL-E 3 ✓ → {cache.name}")
        return str(cache)

    except Exception as e:
        print(f"[StockEngine] DALL-E error: {e}")
        return None


def get_slide_image(visual_spec, enable_ai: bool = False) -> Optional[str]:
    """Main entry: AI → Stock → None"""
    from engines.visual_intent_engine import ImagePlacement

    if visual_spec.placement == ImagePlacement.NONE:
        return None

    if enable_ai and visual_spec.use_ai and visual_spec.ai_prompt:
        path = fetch_ai_image(visual_spec.ai_prompt)
        if path:
            return path

    if visual_spec.image_query:
        path = fetch_stock_image(visual_spec.image_query)
        if path:
            return path

    return None


def clear_cache():
    for f in _CACHE_DIR.glob("*.jpg"):
        f.unlink()
    print(f"[StockEngine] Cache cleared")

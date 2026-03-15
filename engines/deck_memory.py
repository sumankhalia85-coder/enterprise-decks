"""
Deck Memory Engine
Stores and retrieves user preferences, brand schemas, narrative patterns,
visual density tendencies, and organizational intelligence.
Enables adaptive deck generation over time.
"""
import os
import json
import hashlib
from datetime import datetime
from typing import Optional


# ── Memory Schema ──────────────────────────────────────────────────────────────

DEFAULT_MEMORY = {
    "user_id":             "default",
    "created_at":          None,
    "updated_at":          None,

    # Preference scores (0–1 normalized over sessions)
    "tone_preferences":    {},          # e.g. {"Professional": 0.7, "Executive": 0.3}
    "theme_preferences":   {},
    "deck_type_history":   [],          # chronological list
    "audience_types":      {},          # frequency map

    # Visual preferences
    "avg_visual_density":  "medium",
    "prefers_charts":      True,
    "prefers_images":      False,
    "avg_slide_count":     10,

    # Narrative patterns
    "common_topics":       [],          # Top recurring slide topics
    "narrative_structures":[],          # Patterns like [cover, kpi, bullets, chart, closing]

    # Organizational intelligence
    "org_name":            "",
    "org_industry":        "",
    "key_metrics":         [],          # e.g. ["ARR", "NRR", "Churn Rate"]
    "competitor_names":    [],
    "product_names":       [],
    "brand_schema_id":     None,

    # Session history
    "total_sessions":      0,
    "total_slides_built":  0,
    "last_session_at":     None,
}


def _get_memory_path(user_id: str = "default") -> str:
    base = os.environ.get("DECK_MEMORY_DIR", "/tmp/deck_memory")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, f"memory_{user_id}.json")


def load_memory(user_id: str = "default") -> dict:
    path = _get_memory_path(user_id)
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                mem = json.load(f)
            # Merge with defaults for any new keys
            merged = DEFAULT_MEMORY.copy()
            merged.update(mem)
            return merged
        except Exception as e:
            print(f"[Memory] Load failed: {e}")
    mem = DEFAULT_MEMORY.copy()
    mem["user_id"]    = user_id
    mem["created_at"] = datetime.utcnow().isoformat()
    return mem


def save_memory(memory: dict, user_id: str = "default"):
    path = _get_memory_path(user_id)
    memory["updated_at"] = datetime.utcnow().isoformat()
    try:
        with open(path, "w") as f:
            json.dump(memory, f, indent=2)
    except Exception as e:
        print(f"[Memory] Save failed: {e}")


def update_memory_from_session(
    session: dict,
    deck_json: dict,
    user_id: str = "default"
):
    """
    Update memory after a deck generation session.
    Called after successful deck build.
    """
    mem = load_memory(user_id)

    # Update counters
    mem["total_sessions"]    = mem.get("total_sessions", 0) + 1
    mem["total_slides_built"] = mem.get("total_slides_built", 0) + len(deck_json.get("slides", []))
    mem["last_session_at"]   = datetime.utcnow().isoformat()

    # Tone preference
    tone = session.get("tone", "Professional")
    tp   = mem.get("tone_preferences", {})
    tp[tone] = tp.get(tone, 0) + 1
    mem["tone_preferences"] = tp

    # Theme preference
    theme = session.get("theme", "")
    thp   = mem.get("theme_preferences", {})
    thp[theme] = thp.get(theme, 0) + 1
    mem["theme_preferences"] = thp

    # Deck type history
    dth = mem.get("deck_type_history", [])
    dth.append(session.get("deck_type", ""))
    mem["deck_type_history"] = dth[-20:]  # Keep last 20

    # Audience frequency
    audience = session.get("audience", "")
    aud      = mem.get("audience_types", {})
    aud[audience] = aud.get(audience, 0) + 1
    mem["audience_types"] = aud

    # Slide count average
    slide_count = len(deck_json.get("slides", []))
    current_avg = mem.get("avg_slide_count", 10)
    sessions    = mem["total_sessions"]
    mem["avg_slide_count"] = round((current_avg * (sessions-1) + slide_count) / sessions, 1)

    # Extract common topics from slide titles
    titles = [s.get("title","") for s in deck_json.get("slides", [])]
    topics = mem.get("common_topics", [])
    topics.extend(titles)
    # Keep top unique topics by frequency
    from collections import Counter
    topic_counts = Counter(topics)
    mem["common_topics"] = [t for t, _ in topic_counts.most_common(20)]

    # Narrative structure (sequence of slide types)
    structure = [s.get("type","") for s in deck_json.get("slides", [])]
    structures = mem.get("narrative_structures", [])
    structures.append(structure)
    mem["narrative_structures"] = structures[-10:]  # Keep last 10

    # Update chart/visual preferences
    chart_slides = sum(1 for s in deck_json.get("slides",[]) if s.get("type")=="chart")
    mem["prefers_charts"] = chart_slides > 0

    # Extract org intelligence from prompt
    prompt = session.get("user_prompt", "")
    _extract_org_intelligence(prompt, mem)

    save_memory(mem, user_id)
    print(f"[Memory] Updated for user={user_id}, session={mem['total_sessions']}")


def _extract_org_intelligence(prompt: str, mem: dict):
    """Simple NLP-free extraction of org intelligence from prompt."""
    import re

    # Extract metrics (patterns like "$75M ARR", "200% growth")
    metric_patterns = [
        r'\$[\d.]+[BMK]?\s+\w+',
        r'[\d.]+%\s+\w+',
        r'\b(ARR|MRR|NRR|CAC|LTV|EBITDA|CAGR|ROI|NPS)\b',
    ]
    metrics = mem.get("key_metrics", [])
    for pattern in metric_patterns:
        found = re.findall(pattern, prompt, re.IGNORECASE)
        for f in found:
            if f not in metrics:
                metrics.append(f)
    mem["key_metrics"] = metrics[:15]

    # Extract company/product names (capitalized sequences)
    cap_names = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', prompt)
    # Filter generic words
    generic = {"The","Our","This","That","These","Board","Executive","Management","Team","Company"}
    products = [n for n in cap_names if n not in generic and len(n) > 3]
    existing = mem.get("product_names", [])
    for p in products[:5]:
        if p not in existing:
            existing.append(p)
    mem["product_names"] = existing[:10]


def get_adaptive_context(user_id: str = "default") -> dict:
    """
    Returns adaptive context dict to inject into deck generation.
    Helps AI generate more personalized, org-aware content.
    """
    mem = load_memory(user_id)

    # Preferred tone
    tp = mem.get("tone_preferences", {})
    preferred_tone = max(tp, key=tp.get) if tp else "Professional"

    # Preferred theme
    thp = mem.get("theme_preferences", {})
    preferred_theme = max(thp, key=thp.get) if thp else "Executive Dark"

    # Most common audience
    aud = mem.get("audience_types", {})
    common_audience = max(aud, key=aud.get) if aud else "Business Executives"

    return {
        "preferred_tone":      preferred_tone,
        "preferred_theme":     preferred_theme,
        "common_audience":     common_audience,
        "avg_slide_count":     mem.get("avg_slide_count", 10),
        "common_topics":       mem.get("common_topics", [])[:5],
        "key_metrics":         mem.get("key_metrics", [])[:5],
        "product_names":       mem.get("product_names", [])[:3],
        "org_name":            mem.get("org_name", ""),
        "total_sessions":      mem.get("total_sessions", 0),
        "brand_schema_id":     mem.get("brand_schema_id"),
    }


def set_org_profile(user_id: str, org_name: str, industry: str, key_metrics: list = None):
    """Manually set organizational profile."""
    mem = load_memory(user_id)
    mem["org_name"]     = org_name
    mem["org_industry"] = industry
    if key_metrics:
        mem["key_metrics"] = key_metrics[:15]
    save_memory(mem, user_id)


def reset_memory(user_id: str = "default"):
    path = _get_memory_path(user_id)
    if os.path.exists(path):
        os.remove(path)
    print(f"[Memory] Reset for user={user_id}")

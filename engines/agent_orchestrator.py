"""
Multi-Agent Cognitive Orchestrator
Swarm architecture: 6 specialized agents collaborate to produce
a coherent, optimized presentation deck.

Agents:
  NarrativeStrategist  — refines story arc, decides section flow
  VisualArchitect      — assigns image/chart/smartart strategy per slide
  LayoutOptimizer      — selects layout variant, enforces whitespace rules
  DataAnalyst          — validates chart data, chooses chart type
  AssetMatcher         — maps extracted assets to slides
  ConsistencyAuditor   — enforces deck-level visual/narrative coherence
"""
import os
import json
import re
from typing import Optional
from openai import OpenAI

_client = None
def _ai():
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY",""))
    return _client


# ── Agent System Prompts ──────────────────────────────────────────────────────

_NARRATIVE_STRATEGIST = """You are a Narrative Strategist for executive presentations.
Your job: given a deck structure, improve the story arc.
- Ensure slides build a logical argument toward the objective
- Check that section transitions are clear
- Recommend adding/removing/reordering slides for narrative coherence
- Ensure the deck opens with impact and closes with a clear call to action
Return JSON: {"improvements": [...], "revised_slide_order": [...slide titles...], "narrative_score": 0-10}"""

_VISUAL_ARCHITECT = """You are a Visual Architect for presentations.
Your job: assign the optimal visual strategy for each slide.
For each slide, decide:
- layout_variant: "text_only"|"text_image_split"|"full_image_bg"|"chart_dominant"|"smartart"|"kpi_grid"|"quote_highlight"
- visual_intent: "analytical"|"conceptual"|"emotional"|"structural"|"comparative"  
- needs_image: true/false
- image_query: specific search query if needs_image
- chart_type: "column"|"bar"|"line"|"pie"|"area"|"scatter"|null
- use_smartart: true/false — for process/comparison/cycle content
- motion_asset: true/false — only for vision/innovation/tech slides
Return JSON array of slide visual specs."""

_LAYOUT_OPTIMIZER = """You are a Layout Optimizer ensuring visual density and whitespace harmony.
Rules:
- Bullet slides: max 5 bullets, each under 80 chars. If >5, split into two slides.
- Chart slides: chart gets 70% of slide area minimum
- KPI slides: max 6 metrics in a 2-row grid
- Two-column: balanced content, similar bullet counts per column
- Section dividers: minimal text, maximum whitespace
- Never place image + chart on the same slide
- Title must not exceed 8 words
Return JSON: {"slide_overrides": [{slide_index, changes}], "density_warnings": [...]}"""

_DATA_ANALYST = """You are a Data Analyst ensuring chart integrity and optimal visualization.
For each chart slide, validate:
- categories array: non-empty, strings only, max 10 items
- series array: non-empty, each with name + values matching categories length
- values: numeric, non-zero, plausible for context
- Select optimal chart type: column for comparisons, line for trends, bar for rankings, pie for composition (<6 segments)
If data is invalid, generate plausible replacement data that fits the narrative.
Return JSON: {"validated_charts": [...], "replacements": [...]}"""

_ASSET_MATCHER = """You are an Asset Matcher mapping visual assets to slide content.
Given slide topics and available extracted assets, match semantically:
- financial/revenue slides → chart screenshots, table images
- product/tech slides → product screenshots, diagrams
- team/org slides → people photos, org chart images
- strategy slides → framework diagrams, roadmap visuals
Avoid placing unrelated assets. Score matches 0-1.
Return JSON: {"matches": [{slide_index, asset_id, confidence, rationale}]}"""

_CONSISTENCY_AUDITOR = """You are a Consistency Auditor for presentation design systems.
Check the full deck for:
- Visual mood coherence (all slides feel like same deck)
- Typography consistency (heading sizes, body sizes uniform)
- Color usage (primary/accent used intentionally not randomly)
- Chart style consistency (all same engine, same palette)
- Motion discipline (max 20% of slides use motion/GIF)
- Slide density balance (no 3 text-heavy slides in a row without a visual break)
- Section structure (logical grouping, clear progression)
Return JSON: {"coherence_score": 0-10, "violations": [...], "fixes": [...]}"""


# ── Agent Runners ─────────────────────────────────────────────────────────────

def _run_agent(system: str, user_content: str, temperature: float = 0.3) -> dict:
    """Run a single agent and return parsed JSON."""
    try:
        resp = _ai().chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user_content},
            ],
            temperature=temperature,
            max_tokens=2000,
            response_format={"type": "json_object"},
        )
        return json.loads(resp.choices[0].message.content)
    except Exception as e:
        print(f"[Agent] Error: {e}")
        return {}


def orchestrate(deck_json: dict, assets: list = None, session_context: dict = None) -> dict:
    """
    Run all 6 agents on a deck_json and return an enriched, optimized version.
    Each agent adds metadata that the deck_builder uses for rendering decisions.
    """
    slides      = deck_json.get("slides", [])
    deck_type   = deck_json.get("deck_type", "Custom Deck")
    title       = deck_json.get("title", "")
    assets      = assets or []
    ctx         = session_context or {}

    print(f"[Orchestrator] Starting multi-agent pass on {len(slides)} slides...")

    # ── Agent 1: Narrative Strategist ─────────────────────────────────────────
    print("[Orchestrator] Agent 1: Narrative Strategist...")
    slide_summaries = [{"index": i, "type": s.get("type"), "title": s.get("title","")}
                       for i, s in enumerate(slides)]
    narrative_result = _run_agent(
        _NARRATIVE_STRATEGIST,
        f"Deck: {title}\nType: {deck_type}\nObjective: {ctx.get('objective','Inform')}\nAudience: {ctx.get('audience','Executives')}\nSlides:\n{json.dumps(slide_summaries)}",
    )
    narrative_score = narrative_result.get("narrative_score", 7)
    print(f"[Orchestrator] Narrative score: {narrative_score}/10")

    # ── Agent 2: Visual Architect ──────────────────────────────────────────────
    print("[Orchestrator] Agent 2: Visual Architect...")
    visual_specs = _run_agent(
        _VISUAL_ARCHITECT,
        f"Deck type: {deck_type}\nSlides:\n{json.dumps([{'index':i,'type':s.get('type'),'title':s.get('title',''),'has_chart':bool(s.get('chart_config')),'bullets_count':len(s.get('bullets',[]))} for i,s in enumerate(slides)])}",
    )
    specs_list = visual_specs.get("specs", visual_specs) if isinstance(visual_specs, dict) else visual_specs
    if not isinstance(specs_list, list):
        specs_list = []

    # ── Agent 3: Layout Optimizer ──────────────────────────────────────────────
    print("[Orchestrator] Agent 3: Layout Optimizer...")
    layout_result = _run_agent(
        _LAYOUT_OPTIMIZER,
        f"Slides:\n{json.dumps([{'index':i,'type':s.get('type'),'title':s.get('title',''),'bullets':s.get('bullets',[]),'stats':s.get('stats',[])} for i,s in enumerate(slides)])}",
    )
    layout_overrides = {o["slide_index"]: o.get("changes", {})
                        for o in layout_result.get("slide_overrides", [])
                        if isinstance(o, dict) and "slide_index" in o}

    # ── Agent 4: Data Analyst ──────────────────────────────────────────────────
    print("[Orchestrator] Agent 4: Data Analyst...")
    chart_slides = [{"index": i, "title": s.get("title",""), "chart_config": s.get("chart_config")}
                    for i, s in enumerate(slides) if s.get("chart_config")]
    chart_result = {}
    if chart_slides:
        chart_result = _run_agent(
            _DATA_ANALYST,
            f"Chart slides:\n{json.dumps(chart_slides)}",
        )
        # Apply validated/replaced chart configs
        for item in chart_result.get("replacements", []):
            idx = item.get("index")
            if idx is not None and 0 <= idx < len(slides):
                slides[idx]["chart_config"] = item.get("chart_config", slides[idx].get("chart_config"))
                print(f"[Orchestrator] Chart replaced at slide {idx}: {item.get('reason','')}")

    # ── Agent 5: Asset Matcher ─────────────────────────────────────────────────
    asset_matches = {}
    if assets:
        print("[Orchestrator] Agent 5: Asset Matcher...")
        asset_summary = [{"id": i, "description": a.get("description",""), "tags": a.get("tags",[])}
                         for i, a in enumerate(assets[:20])]
        match_result = _run_agent(
            _ASSET_MATCHER,
            f"Slides:\n{json.dumps(slide_summaries)}\nAssets:\n{json.dumps(asset_summary)}",
        )
        for m in match_result.get("matches", []):
            if isinstance(m, dict):
                idx = m.get("slide_index")
                conf = m.get("confidence", 0)
                if idx is not None and conf >= 0.6:
                    asset_id = m.get("asset_id", 0)
                    if 0 <= asset_id < len(assets):
                        asset_matches[idx] = assets[asset_id].get("path")

    # ── Agent 6: Consistency Auditor ──────────────────────────────────────────
    print("[Orchestrator] Agent 6: Consistency Auditor...")
    audit_result = _run_agent(
        _CONSISTENCY_AUDITOR,
        f"Full deck:\n{json.dumps({'title':title,'type':deck_type,'slides':slide_summaries,'narrative_score':narrative_score})}",
    )
    coherence_score = audit_result.get("coherence_score", 7)
    violations      = audit_result.get("violations", [])
    print(f"[Orchestrator] Coherence score: {coherence_score}/10, violations: {len(violations)}")

    # ── Merge agent intelligence into slide metadata ───────────────────────────
    for i, slide in enumerate(slides):
        # Visual spec from Architect
        spec = {}
        if i < len(specs_list) and isinstance(specs_list[i], dict):
            spec = specs_list[i]
        elif isinstance(specs_list, list):
            # Try to find by index key
            for s in specs_list:
                if isinstance(s, dict) and s.get("index") == i:
                    spec = s
                    break

        slide["_layout_variant"]  = spec.get("layout_variant", _default_layout(slide.get("type","bullets")))
        slide["_visual_intent"]   = spec.get("visual_intent", "analytical")
        slide["_needs_image"]     = spec.get("needs_image", False)
        slide["_image_query"]     = spec.get("image_query", "")
        slide["_use_smartart"]    = spec.get("use_smartart", False)
        slide["_motion_asset"]    = spec.get("motion_asset", False)
        slide["_chart_type_rec"]  = spec.get("chart_type")

        # Layout overrides
        if i in layout_overrides:
            ov = layout_overrides[i]
            if "bullets" in ov and isinstance(ov["bullets"], list):
                slide["bullets"] = ov["bullets"][:5]
            if "title" in ov:
                slide["title"] = ov["title"]

        # Asset matches
        if i in asset_matches and asset_matches[i] and not slide.get("_asset_image_path"):
            slide["_asset_image_path"] = asset_matches[i]
            print(f"[Orchestrator] Asset matched to slide {i}: {asset_matches[i]}")

        # Chart type recommendation
        if slide.get("chart_config") and slide.get("_chart_type_rec"):
            slide["chart_config"]["type"] = slide["_chart_type_rec"]

    # Enforce motion discipline: max 20% of slides
    motion_slides = [i for i, s in enumerate(slides) if s.get("_motion_asset")]
    max_motion    = max(1, len(slides) // 5)
    if len(motion_slides) > max_motion:
        for i in motion_slides[max_motion:]:
            slides[i]["_motion_asset"] = False
        print(f"[Orchestrator] Motion discipline: limited to {max_motion} slides")

    deck_json["slides"]           = slides
    deck_json["_narrative_score"] = narrative_score
    deck_json["_coherence_score"] = coherence_score
    deck_json["_agent_violations"] = violations
    deck_json["_orchestrated"]    = True

    print(f"[Orchestrator] Complete. Narrative={narrative_score}/10, Coherence={coherence_score}/10")
    return deck_json


def _default_layout(slide_type: str) -> str:
    defaults = {
        "cover":           "text_image_split",
        "kpi":             "kpi_grid",
        "chart":           "chart_dominant",
        "bullets":         "text_image_split",
        "two_column":      "text_only",
        "section_divider": "full_image_bg",
        "closing":         "full_image_bg",
    }
    return defaults.get(slide_type, "text_only")

"""
Narrative Intelligence Engine
Uses OpenAI ONLY for: narrative reasoning, slide structure, insight synthesis, brand extraction, image generation.
All layout/rendering is deterministic.
"""
import os
import json
import base64
import re
from pathlib import Path
from typing import Optional
from openai import OpenAI

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))

# ── Prompt Templates ───────────────────────────────────────────────────────────

DECK_STRUCTURE_PROMPT = """You are an elite presentation architect. Generate a UNIQUE, SPECIFIC slide deck tailored EXACTLY to the request below.

⚠️ CRITICAL: Every slide must be SPECIFIC to the topic/prompt. Do NOT use generic placeholder text or copy example values.

═══ DECK REQUEST ═══
Deck Type:      {deck_type}
Topic / Prompt: {user_prompt}
Audience:       {audience}
Tone:           {tone}
Objective:      {objective}
Visual Density: {visual_density}
Context:        {context}

═══ SLIDE TYPES AVAILABLE ═══
cover         — title, subtitle, meta, right_content (compelling teaser)
kpi           — stats array [{{value, label}}] with real numbers from the topic
bullets       — title, body (optional), bullets (5-6 specific insights)
chart         — title, chart_config {{type, title, categories, series}}, insight
two_column    — title, left_column {{header, bullets}}, right_column {{header, bullets}}
section_divider — section_num, title, subtitle
closing       — title, contact

chart types: column | bar | line | pie | area

═══ REQUIRED OUTPUT FORMAT ═══
Return ONLY valid JSON. No markdown, no explanation.
{{
  "title": "<specific deck title based on the prompt>",
  "subtitle": "<specific subtitle>",
  "deck_type": "{deck_type}",
  "slides": [ ... ]
}}

═══ RULES ═══
1. Generate 8-14 slides for {deck_type}
2. ALL content must be SPECIFIC to: {user_prompt}
3. KPI values must be plausible for the topic (not generic "$75M ARR" unless that fits)
4. Chart data must be RELEVANT to the topic with realistic numbers
5. Bullets must be SPECIFIC insights, not generic "Point 1" style
6. Cover title must reflect the actual topic
7. Match tone: {tone} — this affects language formality and assertiveness
8. Visual density {visual_density}: low=fewer bullets, high=dense data
9. Include: cover + at least 1 kpi + at least 1 chart + at least 2 bullets + closing
10. Return ONLY valid JSON, nothing else
"""

CLARIFICATION_PROMPT = """You are a presentation strategist. A user wants to create a {deck_type} presentation.
Their prompt: "{user_prompt}"

Ask 2-3 clarifying questions to improve the presentation. Format as JSON:
{{
  "questions": [
    {{"id": "audience", "question": "Who is the primary audience?", "options": ["C-Suite Executives", "Board of Directors", "Investors", "Sales Team", "Technical Team", "General Business"]}},
    {{"id": "objective", "question": "What's the primary objective?", "options": ["Win investment/funding", "Get executive approval", "Drive sales", "Share insights", "Inform stakeholders"]}},
    {{"id": "data_focus", "question": "What data emphasis do you want?", "options": ["Heavy data/charts", "Balanced data + narrative", "Mostly narrative", "Equal mix"]}}
  ]
}}
Return ONLY valid JSON."""

INSIGHT_SYNTHESIS_PROMPT = """You are a senior analyst. Given this data, extract 3-5 key business insights suitable for executive presentations.
Data: {data}
Context: {context}
Return JSON: {{"insights": ["Insight 1...", "Insight 2...", ...]}}
Keep insights concise (max 80 chars each), specific, and data-backed. Return ONLY valid JSON."""

BRAND_EXTRACTION_PROMPT = """You are a brand strategist analyzing a brand PDF. Extract brand guidelines.
PDF Content: {pdf_text}

Return JSON:
{{
  "primary_color": "hex without #",
  "secondary_color": "hex without #",
  "accent_color": "hex without #", 
  "background_color": "hex without #",
  "text_color": "hex without #",
  "heading_font": "font name",
  "body_font": "font name",
  "visual_density": "low|medium|high",
  "tone_hints": ["professional", "bold", ...],
  "brand_name": "Company Name"
}}
If colors not found, use professional defaults. Return ONLY valid JSON."""

# ── Core AI Functions ──────────────────────────────────────────────────────────

def generate_deck_structure(
    deck_type: str,
    user_prompt: str,
    audience: str = "Business Executives",
    tone: str = "Professional",
    objective: str = "Inform and persuade",
    visual_density: str = "medium",
    context: str = "",
    kpi_summary: dict = None
) -> dict:
    """Use LLM to generate full deck JSON structure"""
    
    if kpi_summary:
        context += f"\nKPI Context: ARR={kpi_summary.get('arr_formatted')}, Customers={kpi_summary.get('customers')}, Growth={kpi_summary.get('avg_growth_pct')}%, NRR={kpi_summary.get('nrr')}%"

    prompt = DECK_STRUCTURE_PROMPT.format(
        deck_type=deck_type,
        user_prompt=user_prompt,
        audience=audience,
        tone=tone,
        objective=objective,
        visual_density=visual_density,
        context=context
    )

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=4000
        )
        raw = response.choices[0].message.content
        # Strip markdown fences if present
        raw = re.sub(r'^```json\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'^```\s*', '', raw, flags=re.MULTILINE)
        raw = raw.strip()
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"LLM returned invalid JSON: {e}")
    except Exception as e:
        raise RuntimeError(f"OpenAI API error: {e}")

def generate_clarification_questions(deck_type: str, user_prompt: str) -> dict:
    """Generate contextual clarification questions"""
    prompt = CLARIFICATION_PROMPT.format(deck_type=deck_type, user_prompt=user_prompt)
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=600
        )
        raw = response.choices[0].message.content
        raw = re.sub(r'^```json\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'^```\s*', '', raw, flags=re.MULTILINE)
        return json.loads(raw.strip())
    except:
        return {
            "questions": [
                {"id": "audience", "question": "Who is the primary audience?", "options": ["C-Suite", "Investors", "Sales Team", "Board"]},
                {"id": "objective", "question": "Primary objective?", "options": ["Get approval", "Win funding", "Share insights", "Drive action"]},
            ]
        }

def synthesize_insights(data: dict, context: str = "") -> list:
    """Extract insights from data using LLM"""
    prompt = INSIGHT_SYNTHESIS_PROMPT.format(
        data=json.dumps(data)[:3000],
        context=context
    )
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=500
        )
        raw = response.choices[0].message.content
        raw = re.sub(r'^```json\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'^```\s*', '', raw, flags=re.MULTILINE)
        result = json.loads(raw.strip())
        return result.get("insights", [])
    except:
        return ["Growth acceleration observed across all regions", "Retention metrics indicate strong product-market fit"]

def extract_brand_from_pdf_text(pdf_text: str) -> dict:
    """Use LLM to extract brand guidelines from PDF text"""
    prompt = BRAND_EXTRACTION_PROMPT.format(pdf_text=pdf_text[:3000])
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=400
        )
        raw = response.choices[0].message.content
        raw = re.sub(r'^```json\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'^```\s*', '', raw, flags=re.MULTILINE)
        return json.loads(raw.strip())
    except:
        from engines.brand_engine import parse_brand_from_ai_response
        return parse_brand_from_ai_response(raw if 'raw' in dir() else "")

def regenerate_slide(slide_data: dict, instruction: str, theme_name: str = "Corporate Clean") -> dict:
    """Regenerate a single slide with LLM"""
    prompt = f"""You are a presentation expert. Improve this slide based on instruction.
Current slide: {json.dumps(slide_data)}
Instruction: {instruction}
Theme: {theme_name}

Return the improved slide as valid JSON with same structure. Return ONLY JSON."""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1000
        )
        raw = response.choices[0].message.content
        raw = re.sub(r'^```json\s*', '', raw, flags=re.MULTILINE)
        raw = re.sub(r'^```\s*', '', raw, flags=re.MULTILINE)
        return json.loads(raw.strip())
    except:
        return slide_data

def generate_slide_image(slide_context: str, theme_name: str = "Corporate Clean", 
                          style_hint: str = "professional") -> Optional[bytes]:
    """Generate context-aware slide image using DALL-E"""
    theme_style_hints = {
        "Executive Dark": "dark sophisticated corporate style, dark blue background",
        "Futuristic": "futuristic tech style, dark background with neon accents",
        "Consulting Minimal": "minimal clean white style, professional",
        "Corporate Clean": "clean corporate professional style, light blue accents",
        "Investor Pitch": "polished business pitch style, trust-inspiring"
    }
    style = theme_style_hints.get(theme_name, "professional corporate style")
    
    prompt = f"Professional business presentation visual for: {slide_context[:200]}. Style: {style}. Abstract data visualization, modern corporate aesthetic, no text, wide format 16:9, high quality."
    
    try:
        response = client.images.generate(
            model="dall-e-3",
            prompt=prompt,
            n=1,
            size="1792x1024",
            quality="standard"
        )
        import urllib.request
        img_url = response.data[0].url
        with urllib.request.urlopen(img_url) as f:
            return f.read()
    except Exception as e:
        print(f"Image generation failed: {e}")
        return None

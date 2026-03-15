"""
Deck Assistant Brain Mode
Conversational AI that interviews users to infer:
- Narrative objectives
- Decision context
- Audience type
- Persuasion depth
- Analytical intensity
Before generating the deck, producing a rich cognitive brief.
"""
import os
import json
from typing import Optional


# ── Conversation Flow ──────────────────────────────────────────────────────────

BRAIN_MODE_SYSTEM = """You are a Cognitive Presentation Strategist — an expert who helps executives, 
consultants, and analysts build high-impact presentations. You don't just ask what they want to present; 
you help them discover *why* it matters, *what decision* needs to be made, and *how* to structure their 
argument for maximum cognitive impact.

Your goal is to conduct a brief, focused interview to build a Cognitive Brief — a strategic document 
that drives AI-generated deck creation.

Be conversational but precise. Ask one powerful question at a time. After 4-6 exchanges, synthesize 
everything into a structured Cognitive Brief.

Always probe for:
1. The core decision or action the deck must drive
2. Who the audience is and what they care about
3. What objections or skepticism will exist
4. What data or evidence supports the narrative
5. What emotional tone is needed (urgency/confidence/inspiration/reassurance)

Never ask generic questions like "what is your presentation about?" Instead ask:
"What decision do you need this audience to make after seeing this deck?"
or "What's the one thing they must leave believing?"
"""

SYNTHESIS_PROMPT = """Based on our conversation, synthesize a Cognitive Brief as JSON with these exact keys:
{
  "narrative_objective": "The core goal of this presentation in one sentence",
  "decision_required":   "The specific decision or action needed from audience",
  "audience_profile":    "Precise description of audience, their concerns, biases",
  "persuasion_strategy": "How to frame arguments for maximum impact",
  "analytical_intensity":"low|medium|high — how data-heavy the deck should be",
  "emotional_tone":      "urgency|confidence|inspiration|reassurance|authority",
  "key_tensions":        ["tension1", "tension2"],
  "proof_points":        ["evidence1", "evidence2"],
  "deck_type":           "Executive Review|Investor Deck|Strategy Presentation|Sales Pitch|Research Insights|Custom Deck",
  "recommended_slides":  12,
  "suggested_sections":  ["Section 1 title", "Section 2 title"],
  "user_prompt":         "Rich narrative prompt for deck generation incorporating all insights"
}"""


def start_brain_session() -> dict:
    """Initialize a new Brain Mode session."""
    return {
        "messages":      [],
        "turn":          0,
        "synthesized":   False,
        "cognitive_brief": None,
    }


def brain_respond(session: dict, user_message: str, user_id: str = "default") -> dict:
    """
    Process a user message in Brain Mode.
    Returns updated session + assistant response + optional cognitive brief.
    """
    try:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))

        # Add user message
        session["messages"].append({"role": "user", "content": user_message})
        session["turn"] += 1

        # Load memory context
        from engines.deck_memory import get_adaptive_context
        mem_ctx = get_adaptive_context(user_id)

        system_msg = BRAIN_MODE_SYSTEM
        if mem_ctx.get("total_sessions", 0) > 0:
            system_msg += f"\n\nUser context: Has built {mem_ctx['total_sessions']} decks before. "
            system_msg += f"Common topics: {', '.join(mem_ctx.get('common_topics',[])[:3])}. "
            system_msg += f"Key metrics tracked: {', '.join(mem_ctx.get('key_metrics',[])[:3])}."

        # After 4+ turns, synthesize
        should_synthesize = session["turn"] >= 4

        if should_synthesize and not session["synthesized"]:
            synthesis_messages = session["messages"] + [
                {"role": "user", "content": SYNTHESIS_PROMPT}
            ]
            resp = client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "system", "content": system_msg}] + synthesis_messages,
                temperature=0.3,
                response_format={"type": "json_object"},
            )
            try:
                brief = json.loads(resp.choices[0].message.content)
                session["cognitive_brief"] = brief
                session["synthesized"]     = True

                # Build a closing message
                closing = _format_brief_summary(brief)
                session["messages"].append({"role": "assistant", "content": closing})

                return {
                    "session":         session,
                    "response":        closing,
                    "cognitive_brief": brief,
                    "ready":           True,
                }
            except Exception as parse_err:
                print(f"[BrainMode] Synthesis parse error: {parse_err}")

        # Normal conversational response
        resp = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "system", "content": system_msg}] + session["messages"],
            temperature=0.7,
            max_tokens=300,
        )
        assistant_msg = resp.choices[0].message.content
        session["messages"].append({"role": "assistant", "content": assistant_msg})

        # Check if AI naturally decided to synthesize
        if "cognitive brief" in assistant_msg.lower() or "deck generation" in assistant_msg.lower():
            should_synthesize = True

        return {
            "session":         session,
            "response":        assistant_msg,
            "cognitive_brief": None,
            "ready":           False,
            "turns_remaining": max(0, 4 - session["turn"]),
        }

    except Exception as e:
        print(f"[BrainMode] Error: {e}")
        return {
            "session":   session,
            "response":  "I encountered an issue. Please check your OpenAI API key.",
            "cognitive_brief": None,
            "ready":     False,
        }


def generate_opening_question(deck_type: str = "", user_id: str = "default") -> str:
    """Generate the perfect opening question based on deck type and memory."""
    from engines.deck_memory import get_adaptive_context
    mem = get_adaptive_context(user_id)

    opening_questions = {
        "Investor Deck": "What's the one insight about your business that you need investors to deeply believe after seeing this deck — not just understand, but *believe*?",
        "Executive Review": "What decision does the executive team need to make after this review, and what's the main obstacle to making it?",
        "Strategy Presentation": "What's the strategic bet you're asking this audience to commit to, and what's their biggest hesitation?",
        "Sales Pitch": "What's the prospect's deepest pain point that your solution addresses, and why haven't they solved it yet?",
        "Research Insights": "What's the most surprising or counterintuitive finding in your research, and who needs to act on it?",
        "Custom Deck": "What's the core decision or action you need this presentation to drive?",
    }

    base_q = opening_questions.get(deck_type, opening_questions["Custom Deck"])

    if mem.get("total_sessions", 0) > 2:
        base_q += f" (I notice you've built {mem['total_sessions']} decks before — feel free to reference any recurring context.)"

    return base_q


def _format_brief_summary(brief: dict) -> str:
    """Format cognitive brief into human-readable summary."""
    return f"""✦ **Cognitive Brief Complete**

I've synthesized our conversation into your deck strategy:

**Narrative Objective:** {brief.get('narrative_objective', '')}

**Decision Required:** {brief.get('decision_required', '')}

**Audience:** {brief.get('audience_profile', '')[:100]}

**Emotional Tone:** {brief.get('emotional_tone', '').title()} | **Analytical Intensity:** {brief.get('analytical_intensity', '').title()}

**Recommended Structure:** {brief.get('recommended_slides', 10)} slides across {len(brief.get('suggested_sections', []))} sections

Your deck is ready to generate. Click **Generate Presentation** to proceed."""


def get_session_summary(session: dict) -> str:
    """Get a short summary of the brain session so far."""
    n = session.get("turn", 0)
    if n == 0:
        return "Not started"
    if session.get("synthesized"):
        return "Brief synthesized — ready to generate"
    return f"{n} exchanges — {max(0, 4-n)} more to synthesis"

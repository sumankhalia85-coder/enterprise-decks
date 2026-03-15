"""
AI-Powered Deck Engine — Streamlit Frontend
"""
import os
import sys
import json
import uuid
import time
import base64
import requests
from pathlib import Path
import streamlit as st
import pandas as pd

# ── Config ─────────────────────────────────────────────────────────────────────
API_BASE = os.environ.get("API_BASE", "http://localhost:8000")
st.set_page_config(
    page_title="Deck Engine — AI Presentation Platform",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    :root {
        --primary: #1B4F8A;
        --accent: #F4A623;
        --bg: #F8FAFF;
        --card: #FFFFFF;
        --text: #1A1A2E;
        --muted: #6B7280;
        --border: #E5E7EB;
    }

    .main { background: var(--bg); }
    
    .hero-banner {
        background: linear-gradient(135deg, #1B4F8A 0%, #0D2F5E 60%, #0A1628 100%);
        border-radius: 16px;
        padding: 40px 48px;
        margin-bottom: 32px;
        position: relative;
        overflow: hidden;
    }
    .hero-banner::before {
        content: '';
        position: absolute;
        top: 0; right: 0;
        width: 40%;
        height: 100%;
        background: linear-gradient(135deg, transparent, rgba(244,166,35,0.15));
    }
    .hero-title {
        font-size: 2.4em;
        font-weight: 800;
        color: #FFFFFF;
        margin-bottom: 8px;
        letter-spacing: -0.5px;
    }
    .hero-sub {
        font-size: 1.1em;
        color: #CADCFC;
        font-weight: 400;
    }
    .hero-accent {
        color: #F4A623;
        font-weight: 700;
    }

    .deck-type-card {
        background: white;
        border: 2px solid var(--border);
        border-radius: 12px;
        padding: 20px 16px;
        text-align: center;
        cursor: pointer;
        transition: all 0.2s ease;
        height: 110px;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
    }
    .deck-type-card:hover {
        border-color: var(--primary);
        box-shadow: 0 4px 20px rgba(27,79,138,0.15);
        transform: translateY(-2px);
    }
    .deck-type-card.selected {
        border-color: var(--accent);
        background: #FFF9F0;
        box-shadow: 0 4px 20px rgba(244,166,35,0.2);
    }
    .deck-type-icon { font-size: 1.8em; margin-bottom: 6px; }
    .deck-type-label { font-size: 0.85em; font-weight: 600; color: var(--text); }

    .section-header {
        font-size: 1.05em;
        font-weight: 700;
        color: var(--primary);
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 12px;
        padding-bottom: 6px;
        border-bottom: 2px solid var(--accent);
        display: inline-block;
    }

    .slide-preview-card {
        background: white;
        border-radius: 12px;
        border: 1px solid var(--border);
        padding: 16px;
        margin-bottom: 12px;
        transition: all 0.2s;
    }
    .slide-preview-card:hover {
        border-color: var(--primary);
        box-shadow: 0 2px 12px rgba(27,79,138,0.1);
    }
    .slide-num {
        background: var(--primary);
        color: white;
        border-radius: 6px;
        padding: 2px 10px;
        font-size: 0.75em;
        font-weight: 700;
        display: inline-block;
        margin-bottom: 8px;
    }
    .slide-type-badge {
        background: var(--bg);
        color: var(--muted);
        border-radius: 20px;
        padding: 2px 10px;
        font-size: 0.72em;
        font-weight: 600;
        display: inline-block;
        margin-left: 6px;
        text-transform: uppercase;
    }
    .slide-title-text {
        font-weight: 700;
        color: var(--text);
        font-size: 1em;
        margin-bottom: 6px;
    }
    .bullet-preview {
        color: var(--muted);
        font-size: 0.82em;
        margin-left: 12px;
    }

    .kpi-box {
        background: white;
        border-radius: 12px;
        border: 1px solid var(--border);
        padding: 16px;
        text-align: center;
    }
    .kpi-value { font-size: 1.8em; font-weight: 800; color: var(--primary); }
    .kpi-label { font-size: 0.8em; color: var(--muted); font-weight: 600; margin-top: 4px; }

    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #ECFDF5;
        color: #065F46;
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 0.8em;
        font-weight: 600;
    }
    
    .warning-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #FEF3C7;
        color: #92400E;
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 0.8em;
        font-weight: 600;
    }

    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }
    
    div[data-testid="stSidebar"] {
        background: #0D2040;
    }
    div[data-testid="stSidebar"] .stMarkdown {
        color: #CADCFC;
    }
</style>
""", unsafe_allow_html=True)

# ── Helpers ────────────────────────────────────────────────────────────────────

def api_post(endpoint: str, data: dict = None, files=None) -> dict:
    try:
        if files:
            r = requests.post(f"{API_BASE}{endpoint}", data=data or {}, files=files, timeout=120)
        else:
            r = requests.post(f"{API_BASE}{endpoint}", json=data, timeout=120)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Backend not running. Start it with: `python backend/main.py`")
        return {}
    except Exception as e:
        st.error(f"API Error: {e}")
        return {}

def api_get(endpoint: str) -> dict:
    try:
        r = requests.get(f"{API_BASE}{endpoint}", timeout=30)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        return {}
    except Exception as e:
        return {}

def download_pptx(file_path: str) -> bytes:
    try:
        filename = Path(file_path).name
        r = requests.get(f"{API_BASE}/download/{filename}", timeout=30)
        r.raise_for_status()
        return r.content
    except Exception as e:
        # Try direct read
        try:
            with open(file_path, "rb") as f:
                return f.read()
        except:
            return b""

def pptx_to_pdf_bytes(pptx_path: str) -> bytes:
    """Convert PPTX to PDF for download"""
    try:
        import subprocess
        pdf_path = pptx_path.replace(".pptx", ".pdf")
        subprocess.run(
            ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(Path(pptx_path).parent), pptx_path],
            capture_output=True, timeout=60
        )
        if Path(pdf_path).exists():
            with open(pdf_path, "rb") as f:
                return f.read()
    except:
        pass
    return b""

# ── State Init ─────────────────────────────────────────────────────────────────

def init_state():
    defaults = {
        "step": "entry",  # entry > configure > clarify > preview > export
        "deck_type": None,
        "session_id": None,
        "deck_json": None,
        "pptx_path": None,
        "theme": "Corporate Clean",
        "tone": "Professional",
        "visual_density": "Medium",
        "audience": "Business Executives",
        "user_prompt": "",
        "clarification_answers": {},
        "brand_profile_id": None,
        "themes": [],
        "edit_mode": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()

# ── Sidebar ────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("### 🎯 Deck Engine")
    st.markdown("---")
    
    # Progress steps
    steps = ["Entry", "Configure", "Clarify", "Preview", "Export"]
    current_step_names = {"entry": 0, "configure": 1, "clarify": 2, "preview": 3, "export": 4}
    current_idx = current_step_names.get(st.session_state.step, 0)
    
    for i, step in enumerate(steps):
        if i < current_idx:
            icon = "✅"
        elif i == current_idx:
            icon = "🔵"
        else:
            icon = "⭕"
        st.markdown(f"{icon} **{step}**" if i == current_idx else f"{icon} {step}")
    
    st.markdown("---")
    
    # Theme switcher (always visible)
    if st.session_state.step in ("preview", "export"):
        themes = api_get("/themes").get("themes", [
            "Corporate Clean", "Executive Dark", "Consulting Minimal", "Futuristic", "Investor Pitch"
        ])
        new_theme = st.selectbox("🎨 Switch Theme", themes, 
                                  index=themes.index(st.session_state.theme) if st.session_state.theme in themes else 0)
        if new_theme != st.session_state.theme:
            st.session_state.theme = new_theme
            st.rerun()
    
    st.markdown("---")
    
    # Brand upload
    st.markdown("### 🎨 Brand Assets")
    brand_file = st.file_uploader("Upload Brand PDF or PPTX", type=["pdf", "pptx"], key="brand_upload")
    if brand_file and st.button("Extract Brand", key="extract_brand"):
        with st.spinner("Extracting brand intelligence..."):
            ext = brand_file.name.split(".")[-1].lower()
            endpoint = "/brand/upload-pptx" if ext == "pptx" else "/brand/upload-pdf"
            files = {"file": (brand_file.name, brand_file.getvalue(), "application/octet-stream")}
            result = api_post(endpoint, files=files)
            if result.get("profile_id"):
                st.session_state.brand_profile_id = result["profile_id"]
                brand_data = result.get("brand_data", {})
                st.success("✅ Brand extracted!")
                if brand_data.get("primary_color"):
                    st.markdown(f"Primary: `#{brand_data['primary_color']}`")
    
    if st.session_state.brand_profile_id:
        st.markdown('<div class="status-pill">✅ Brand Active</div>', unsafe_allow_html=True)
        if st.button("Clear Brand", key="clear_brand"):
            st.session_state.brand_profile_id = None
            st.rerun()
    
    st.markdown("---")
    
    # History
    if st.button("📋 Session History"):
        history = api_get("/sessions")
        if history:
            st.markdown("**Recent Sessions:**")
            for s in history[:5]:
                st.markdown(f"• {s.get('deck_type')} — {s.get('created_at', '')[:10]}")
    
    # Reset
    if st.button("🔄 Start Over"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# ── Step 1: Entry ──────────────────────────────────────────────────────────────

if st.session_state.step == "entry":
    st.markdown("""
    <div class="hero-banner">
        <div class="hero-title">🎯 Deck Engine</div>
        <div class="hero-sub">AI-Powered <span class="hero-accent">Organizational Narrative</span> & Brand-Consistent Presentation Platform</div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="section-header">What are you preparing today?</div>', unsafe_allow_html=True)
    st.markdown("")
    
    deck_types = [
        ("📊", "Executive Review", "Board-ready summary with KPIs"),
        ("🎯", "Strategy Presentation", "Multi-year roadmap & priorities"),
        ("💰", "Investor Deck", "Fundraising with metrics & vision"),
        ("🤝", "Sales Pitch", "Compelling value proposition"),
        ("🔬", "Research Insights", "Data-driven findings & analysis"),
        ("✨", "Custom Deck", "Fully customized presentation"),
    ]
    
    cols = st.columns(3)
    for i, (icon, label, desc) in enumerate(deck_types):
        with cols[i % 3]:
            selected = st.session_state.deck_type == label
            css_class = "deck-type-card selected" if selected else "deck-type-card"
            
            if st.button(f"{icon} {label}", key=f"dt_{label}", use_container_width=True, 
                         type="primary" if selected else "secondary"):
                st.session_state.deck_type = label
                st.rerun()
    
    st.markdown("")
    
    if st.session_state.deck_type:
        st.success(f"Selected: **{st.session_state.deck_type}**")
        
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            if st.button("→ Continue to Configuration", type="primary", use_container_width=True):
                st.session_state.step = "configure"
                st.rerun()

# ── Step 2: Configure ──────────────────────────────────────────────────────────

elif st.session_state.step == "configure":
    st.markdown(f"## ⚙️ Configure Your {st.session_state.deck_type}")
    
    col_left, col_right = st.columns([3, 2])
    
    with col_left:
        st.markdown('<div class="section-header">Your Prompt</div>', unsafe_allow_html=True)
        
        # File uploads
        uploaded_files = st.file_uploader(
            "Attach source files (PDF, Excel, CSV, PPTX, Images)",
            type=["pdf", "xlsx", "csv", "pptx", "png", "jpg", "jpeg"],
            accept_multiple_files=True
        )
        
        user_prompt = st.text_area(
            "Describe what you need",
            height=140,
            placeholder=f"E.g., 'Q4 2024 business review for the board showing revenue performance, customer metrics, strategic priorities for 2025, and key risks...'",
            value=st.session_state.user_prompt
        )
        st.session_state.user_prompt = user_prompt
        
        # Handle uploaded data files
        if uploaded_files:
            data_files = [f for f in uploaded_files if f.name.endswith((".csv", ".xlsx"))]
            if data_files:
                st.info(f"📊 {len(data_files)} data file(s) will be used for chart generation")
    
    with col_right:
        st.markdown('<div class="section-header">Presentation Settings</div>', unsafe_allow_html=True)
        
        themes_list = api_get("/themes").get("themes", [
            "Corporate Clean", "Executive Dark", "Consulting Minimal", "Futuristic", "Investor Pitch"
        ])
        
        theme = st.selectbox("🎨 Theme", themes_list,
                              index=themes_list.index(st.session_state.theme) if st.session_state.theme in themes_list else 0)
        st.session_state.theme = theme
        
        tone = st.selectbox("🎵 Tone", 
                             ["Professional", "Executive", "Analytical", "Visionary", "Conversational", "Data-Driven"],
                             index=["Professional", "Executive", "Analytical", "Visionary", "Conversational", "Data-Driven"].index(st.session_state.tone))
        st.session_state.tone = tone
        
        visual_density = st.select_slider(
            "📐 Visual Density",
            options=["Minimal", "Low", "Medium", "High", "Dense"],
            value=st.session_state.visual_density
        )
        st.session_state.visual_density = visual_density
        
        # Theme preview
        st.markdown("**Theme Preview:**")
        theme_colors = {
            "Corporate Clean": ["#1B4F8A", "#F4A623", "#FFFFFF"],
            "Executive Dark": ["#1E2761", "#7EC8E3", "#0D1117"],
            "Consulting Minimal": ["#2C3E50", "#E74C3C", "#FAFAFA"],
            "Futuristic": ["#00D4FF", "#7B2FBE", "#050B1A"],
            "Investor Pitch": ["#034078", "#00B4D8", "#FFFFFF"],
        }
        colors = theme_colors.get(theme, ["#1B4F8A", "#F4A623", "#FFFFFF"])
        color_html = "".join(f'<div style="width:36px;height:36px;border-radius:6px;background:{c};display:inline-block;margin-right:6px;border:1px solid #eee"></div>' for c in colors)
        st.markdown(f'<div>{color_html}</div>', unsafe_allow_html=True)
    
    st.markdown("---")
    cols = st.columns([1, 2, 1])
    with cols[0]:
        if st.button("← Back"):
            st.session_state.step = "entry"
            st.rerun()
    with cols[1]:
        if st.button("→ Proceed to Clarification", type="primary", use_container_width=True,
                     disabled=not user_prompt.strip()):
            st.session_state.step = "clarify"
            st.rerun()

# ── Step 3: Clarification ──────────────────────────────────────────────────────

elif st.session_state.step == "clarify":
    st.markdown("## 🧠 Cognitive Clarification Engine")
    st.markdown("Help us understand your needs better for a more targeted presentation.")
    
    # Fetch clarification questions (cached)
    if "clarification_questions" not in st.session_state:
        with st.spinner("Analyzing your request..."):
            result = api_post("/clarify", {
                "deck_type": st.session_state.deck_type,
                "user_prompt": st.session_state.user_prompt
            })
            st.session_state.clarification_questions = result.get("questions", [])
    
    questions = st.session_state.clarification_questions
    
    answers = {}
    
    # Default questions if API failed
    if not questions:
        questions = [
            {"id": "audience", "question": "Who is the primary audience?", 
             "options": ["C-Suite Executives", "Board of Directors", "Investors", "Sales Team", "Technical Team", "All-hands"]},
            {"id": "objective", "question": "Primary objective?", 
             "options": ["Get executive approval", "Win investment", "Drive sales", "Share findings", "Inform stakeholders"]},
            {"id": "complexity", "question": "Desired presentation complexity?", 
             "options": ["High-level summary (5-8 slides)", "Standard (10-12 slides)", "Comprehensive (14+ slides)"]},
        ]
    
    col1, col2 = st.columns(2)
    
    for i, q in enumerate(questions):
        with (col1 if i % 2 == 0 else col2):
            with st.container():
                st.markdown(f"**{q['question']}**")
                opts = q.get("options", [])
                selected = st.radio(q["question"], opts, key=f"clarify_{q['id']}", label_visibility="collapsed")
                answers[q["id"]] = selected
                st.markdown("")
    
    # Additional context
    st.markdown("**Any additional context or specific requirements?**")
    additional = st.text_area("Additional context", height=80, placeholder="E.g., focus on APAC markets, include 3-year projections, emphasize cost efficiency...", label_visibility="collapsed")
    answers["additional_context"] = additional
    
    st.session_state.clarification_answers = answers
    if answers.get("audience"):
        st.session_state.audience = answers["audience"]
    
    st.markdown("---")
    cols = st.columns([1, 2, 1])
    with cols[0]:
        if st.button("← Back"):
            st.session_state.step = "configure"
            del st.session_state["clarification_questions"]
            st.rerun()
    with cols[1]:
        if st.button("🚀 Generate Presentation", type="primary", use_container_width=True):
            # Create session
            session_result = api_post("/sessions", {
                "deck_type": st.session_state.deck_type,
                "user_prompt": st.session_state.user_prompt,
                "tone": st.session_state.tone,
                "theme": st.session_state.theme,
                "visual_density": st.session_state.visual_density.lower(),
                "audience": answers.get("audience", "Business Executives")
            })
            if session_result.get("session_id"):
                st.session_state.session_id = session_result["session_id"]
            
            # Generate deck structure
            context = answers.get("additional_context", "")
            if answers.get("complexity"):
                context += f" Complexity: {answers['complexity']}."
            
            with st.spinner("🧠 AI is building your narrative structure..."):
                deck_json = api_post("/generate", {
                    "deck_type": st.session_state.deck_type,
                    "user_prompt": st.session_state.user_prompt,
                    "audience": answers.get("audience", "Business Executives"),
                    "tone": st.session_state.tone,
                    "objective": answers.get("objective", "Inform stakeholders"),
                    "visual_density": st.session_state.visual_density.lower(),
                    "context": context,
                    "session_id": st.session_state.session_id
                })
            
            if deck_json and deck_json.get("slides"):
                st.session_state.deck_json = deck_json
                st.session_state.step = "preview"
                st.rerun()
            else:
                st.error("Generation failed. Check that the backend is running and OpenAI API key is set.")

# ── Step 4: Preview ────────────────────────────────────────────────────────────

elif st.session_state.step == "preview":
    deck = st.session_state.deck_json
    if not deck:
        st.error("No deck data. Please regenerate.")
        if st.button("Start Over"):
            st.session_state.step = "entry"
            st.rerun()
        st.stop()
    
    slides = deck.get("slides", [])
    
    # Header
    col_title, col_actions = st.columns([3, 2])
    with col_title:
        st.markdown(f"## 📑 {deck.get('title', 'Your Presentation')}")
        st.markdown(f"*{len(slides)} slides · {st.session_state.theme} theme · {st.session_state.tone} tone*")
    with col_actions:
        if st.button("🔄 Regenerate All", use_container_width=True):
            with st.spinner("Regenerating..."):
                deck_json = api_post("/generate", {
                    "deck_type": st.session_state.deck_type,
                    "user_prompt": st.session_state.user_prompt,
                    "audience": st.session_state.audience,
                    "tone": st.session_state.tone,
                    "visual_density": st.session_state.visual_density.lower(),
                    "session_id": st.session_state.session_id
                })
                if deck_json and deck_json.get("slides"):
                    st.session_state.deck_json = deck_json
                    st.rerun()
    
    st.markdown("---")
    
    # KPI bar (if present)
    kpi_slide = next((s for s in slides if s.get("type") == "kpi"), None)
    if kpi_slide and kpi_slide.get("stats"):
        st.markdown('<div class="section-header">📊 Key Metrics Preview</div>', unsafe_allow_html=True)
        kpi_cols = st.columns(len(kpi_slide["stats"]))
        for i, stat in enumerate(kpi_slide["stats"]):
            with kpi_cols[i]:
                st.markdown(f"""
                <div class="kpi-box">
                    <div class="kpi-value">{stat.get('value', '—')}</div>
                    <div class="kpi-label">{stat.get('label', '')}</div>
                </div>
                """, unsafe_allow_html=True)
        st.markdown("")
    
    # Slide list
    col_slides, col_editor = st.columns([2, 3])
    
    with col_slides:
        st.markdown('<div class="section-header">Slide Navigator</div>', unsafe_allow_html=True)
        
        if "selected_slide" not in st.session_state:
            st.session_state.selected_slide = 0
        
        for i, slide in enumerate(slides):
            slide_type = slide.get("type", "bullets")
            title = slide.get("title", f"Slide {i+1}")
            
            type_icons = {
                "cover": "🏠", "kpi": "📊", "chart": "📈", 
                "two_column": "📋", "section_divider": "📂", 
                "closing": "🎯", "bullets": "📝"
            }
            icon = type_icons.get(slide_type, "📝")
            
            is_selected = st.session_state.selected_slide == i
            
            with st.container():
                btn_label = f"{icon} **{i+1}.** {title[:40]}{'...' if len(title) > 40 else ''}"
                if st.button(btn_label, key=f"slide_nav_{i}", use_container_width=True,
                             type="primary" if is_selected else "secondary"):
                    st.session_state.selected_slide = i
                    st.rerun()
    
    with col_editor:
        st.markdown('<div class="section-header">Slide Editor</div>', unsafe_allow_html=True)
        
        sel_idx = st.session_state.selected_slide
        if sel_idx < len(slides):
            slide = slides[sel_idx]
            slide_type = slide.get("type", "bullets")
            
            # Slide type badge
            type_colors = {
                "cover": "#1B4F8A", "kpi": "#059669", "chart": "#7C3AED",
                "two_column": "#D97706", "section_divider": "#DC2626",
                "closing": "#1B4F8A", "bullets": "#374151"
            }
            color = type_colors.get(slide_type, "#374151")
            st.markdown(f'<span style="background:{color};color:white;border-radius:6px;padding:3px 12px;font-size:0.8em;font-weight:700">{slide_type.upper()}</span>', unsafe_allow_html=True)
            st.markdown("")
            
            # Edit title
            new_title = st.text_input("Title", value=slide.get("title", ""), key=f"edit_title_{sel_idx}")
            if new_title != slide.get("title"):
                slides[sel_idx]["title"] = new_title
                st.session_state.deck_json["slides"] = slides
            
            # Type-specific editing
            if slide_type == "bullets":
                st.markdown("**Bullets:**")
                bullets = slide.get("bullets", [])
                new_bullets = []
                for bi, bullet in enumerate(bullets):
                    new_b = st.text_input(f"Bullet {bi+1}", value=bullet, key=f"bullet_{sel_idx}_{bi}")
                    new_bullets.append(new_b)
                if st.button("+ Add Bullet", key=f"add_bullet_{sel_idx}"):
                    new_bullets.append("New bullet point")
                slides[sel_idx]["bullets"] = new_bullets
                st.session_state.deck_json["slides"] = slides
                
            elif slide_type == "kpi":
                st.markdown("**KPI Stats:**")
                stats = slide.get("stats", [])
                for si, stat in enumerate(stats):
                    c1, c2 = st.columns(2)
                    with c1:
                        v = st.text_input(f"Value {si+1}", value=stat.get("value", ""), key=f"kv_{sel_idx}_{si}")
                        slides[sel_idx]["stats"][si]["value"] = v
                    with c2:
                        l = st.text_input(f"Label {si+1}", value=stat.get("label", ""), key=f"kl_{sel_idx}_{si}")
                        slides[sel_idx]["stats"][si]["label"] = l
                        
            elif slide_type == "chart":
                st.markdown("**Chart Configuration:**")
                chart_config = slide.get("chart_config", {})
                if chart_config:
                    st.json(chart_config, expanded=False)
                st.markdown("*Chart is rendered natively in PPTX (fully editable)*")
                
                insight = st.text_input("Chart Insight", value=slide.get("insight", ""), key=f"insight_{sel_idx}")
                slides[sel_idx]["insight"] = insight
                
            elif slide_type == "two_column":
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Left Column:**")
                    lh = st.text_input("Header", value=slide.get("left_column", {}).get("header", ""), key=f"lh_{sel_idx}")
                    slides[sel_idx].setdefault("left_column", {})["header"] = lh
                with c2:
                    st.markdown("**Right Column:**")
                    rh = st.text_input("Header", value=slide.get("right_column", {}).get("header", ""), key=f"rh_{sel_idx}")
                    slides[sel_idx].setdefault("right_column", {})["header"] = rh
            
            st.markdown("---")
            
            # Regenerate single slide
            regen_instruction = st.text_input(
                "Regeneration instruction", 
                placeholder="E.g., 'Make more data-focused', 'Add competitive context'",
                key=f"regen_inst_{sel_idx}"
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button("🔄 Regenerate This Slide", key=f"regen_{sel_idx}", use_container_width=True):
                    with st.spinner("Regenerating slide..."):
                        updated = api_post("/slides/regenerate", {
                            "slide_data": slide,
                            "instruction": regen_instruction or "Improve this slide",
                            "theme": st.session_state.theme
                        })
                        if updated:
                            slides[sel_idx] = updated
                            st.session_state.deck_json["slides"] = slides
                            st.success("Slide regenerated!")
                            st.rerun()
            with c2:
                if st.button("🗑️ Delete Slide", key=f"del_{sel_idx}", use_container_width=True):
                    slides.pop(sel_idx)
                    st.session_state.deck_json["slides"] = slides
                    st.session_state.selected_slide = max(0, sel_idx - 1)
                    st.rerun()
    
    st.markdown("---")
    
    # Build PPTX button
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.button("🏗️ Build PPTX & Export", type="primary", use_container_width=True):
            with st.spinner("Building your presentation..."):
                result = api_post("/build-pptx", {
                    "deck_json": st.session_state.deck_json,
                    "theme": st.session_state.theme,
                    "session_id": st.session_state.session_id or "",
                    "brand_profile_id": st.session_state.brand_profile_id
                })
                if result.get("file_path"):
                    st.session_state.pptx_path = result["file_path"]
                    st.session_state.step = "export"
                    st.rerun()
                else:
                    st.error("Build failed. Check backend logs.")

# ── Step 5: Export ─────────────────────────────────────────────────────────────

elif st.session_state.step == "export":
    deck = st.session_state.deck_json
    
    st.markdown("""
    <div class="hero-banner">
        <div class="hero-title">✅ Presentation Ready!</div>
        <div class="hero-sub">Your deck has been built. Download below or make further edits.</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Stats
    slides = deck.get("slides", [])
    slide_types = {}
    for s in slides:
        t = s.get("type", "bullets")
        slide_types[t] = slide_types.get(t, 0) + 1
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="kpi-box"><div class="kpi-value">{len(slides)}</div><div class="kpi-label">Total Slides</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="kpi-box"><div class="kpi-value">{slide_types.get("chart", 0)}</div><div class="kpi-label">Chart Slides</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="kpi-box"><div class="kpi-value">{st.session_state.theme.split()[0]}</div><div class="kpi-label">Theme</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="kpi-box"><div class="kpi-value">16:9</div><div class="kpi-label">Aspect Ratio</div></div>', unsafe_allow_html=True)
    
    st.markdown("")
    
    # Download section
    col_dl, col_edit = st.columns(2)
    
    with col_dl:
        st.markdown("### 📥 Download")
        
        if st.session_state.pptx_path:
            pptx_bytes = download_pptx(st.session_state.pptx_path)
            if pptx_bytes:
                deck_title = deck.get("title", "presentation").replace(" ", "_")[:30]
                st.download_button(
                    "⬇️ Download PPTX (Editable)",
                    data=pptx_bytes,
                    file_name=f"{deck_title}.pptx",
                    mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
                    use_container_width=True,
                    type="primary"
                )
                
                # PDF option
                pdf_bytes = pptx_to_pdf_bytes(st.session_state.pptx_path)
                if pdf_bytes:
                    st.download_button(
                        "⬇️ Download PDF",
                        data=pdf_bytes,
                        file_name=f"{deck_title}.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                else:
                    st.info("💡 PDF export requires LibreOffice installed. PPTX is available above.")
            else:
                st.warning("File not accessible. Try rebuilding.")
                if st.button("🔄 Rebuild PPTX"):
                    result = api_post("/build-pptx", {
                        "deck_json": st.session_state.deck_json,
                        "theme": st.session_state.theme,
                        "session_id": st.session_state.session_id or "",
                        "brand_profile_id": st.session_state.brand_profile_id
                    })
                    if result.get("file_path"):
                        st.session_state.pptx_path = result["file_path"]
                        st.rerun()
    
    with col_edit:
        st.markdown("### 🎛️ Options")
        
        # Theme switcher at export
        themes_list = api_get("/themes").get("themes", ["Corporate Clean", "Executive Dark", "Consulting Minimal", "Futuristic", "Investor Pitch"])
        new_theme = st.selectbox("Rebuild with different theme:", themes_list,
                                  index=themes_list.index(st.session_state.theme) if st.session_state.theme in themes_list else 0)
        
        if st.button("🎨 Rebuild with New Theme", use_container_width=True):
            st.session_state.theme = new_theme
            with st.spinner("Rebuilding..."):
                result = api_post("/build-pptx", {
                    "deck_json": st.session_state.deck_json,
                    "theme": new_theme,
                    "session_id": st.session_state.session_id or "",
                    "brand_profile_id": st.session_state.brand_profile_id
                })
                if result.get("file_path"):
                    st.session_state.pptx_path = result["file_path"]
                    st.rerun()
        
        if st.button("✏️ Back to Preview & Edit", use_container_width=True):
            st.session_state.step = "preview"
            st.rerun()
        
        if st.button("🆕 Create New Deck", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()
    
    st.markdown("---")
    
    # Slide outline
    st.markdown("### 📋 Slide Outline")
    for i, slide in enumerate(slides):
        slide_type = slide.get("type", "bullets")
        title = slide.get("title", f"Slide {i+1}")
        type_icons = {"cover": "🏠", "kpi": "📊", "chart": "📈", "two_column": "📋", 
                      "section_divider": "📂", "closing": "🎯", "bullets": "📝"}
        icon = type_icons.get(slide_type, "📝")
        
        with st.expander(f"{icon} {i+1}. {title}", expanded=False):
            if slide.get("bullets"):
                for b in slide["bullets"]:
                    st.markdown(f"• {b}")
            elif slide.get("stats"):
                for s in slide["stats"]:
                    st.markdown(f"**{s.get('value')}** — {s.get('label')}")
            elif slide.get("chart_config"):
                cfg = slide["chart_config"]
                st.markdown(f"*Chart: {cfg.get('type', '').upper()} — {cfg.get('title', '')}*")
                if slide.get("insight"):
                    st.markdown(f"💡 {slide['insight']}")
            elif slide.get("left_column") or slide.get("right_column"):
                c1, c2 = st.columns(2)
                with c1:
                    for b in slide.get("left_column", {}).get("bullets", []):
                        st.markdown(f"• {b}")
                with c2:
                    for b in slide.get("right_column", {}).get("bullets", []):
                        st.markdown(f"• {b}")

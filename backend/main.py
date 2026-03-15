"""
Cognitive Presentation Intelligence System — FastAPI Backend v3
Multi-agent orchestrated, full visual pipeline.
"""
import os, sys, uuid, json, traceback, re
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

sys.path.insert(0, str(Path(__file__).parent.parent))

# ── Load .env ──────────────────────────────────────────────────────────────────
_env = Path(__file__).parent.parent / ".env"
if _env.exists():
    for _line in _env.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            k, v = _line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    print(f"[Startup] .env loaded from {_env}")

# ── Imports ───────────────────────────────────────────────────────────────────
from database.schema      import init_db, get_connection
from database.synthetic_data import seed_synthetic_data, get_kpi_summary
from engines.brand_engine import get_theme, list_themes
from engines.narrative_engine import (
    generate_deck_structure, generate_clarification_questions,
    regenerate_slide,
)
from engines.deck_builder import build_deck
from engines.plotly_chart_engine  import render_chart_from_config, validate_chart_data, repair_chart_data
from engines.visual_intent_engine import infer_visual_spec
from engines.stock_image_engine   import get_slide_image
from engines.cognitive_asset_engine import (
    extract_assets_from_pdf, extract_assets_from_pptx, get_best_asset_for_slide,
)
from engines.brand_intelligence import (
    extract_brand_from_pdf, extract_brand_from_pptx,
    save_brand_schema, load_brand_schema, schema_to_dict,
)
from engines.deck_memory import (
    load_memory, update_memory_from_session, get_adaptive_context, reset_memory,
)
from engines.deck_assistant import start_brain_session, brain_respond, generate_opening_question
from engines.agent_orchestrator import orchestrate

_BASE      = Path(__file__).parent.parent
UPLOAD_DIR = _BASE / "data" / "uploads"
OUTPUT_DIR = _BASE / "data" / "outputs"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Cognitive Deck Engine API", version="3.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def startup():
    init_db()
    try: seed_synthetic_data()
    except: pass
    print(f"[Startup] OpenAI key: {'✅' if os.environ.get('OPENAI_API_KEY','').startswith('sk-') else '❌'}")
    print(f"[Startup] Unsplash:   {'✅' if os.environ.get('UNSPLASH_ACCESS_KEY') else '❌'}")
    print(f"[Startup] Pexels:     {'✅' if os.environ.get('PEXELS_API_KEY') else '❌'}")


@app.get("/health")
def health():
    return {"status": "ok", "version": "3.0.0", "engines": [
        "agent_orchestrator","plotly_charts","smartart","stock_images",
        "brand_intelligence","deck_memory","brain_mode",
    ]}


# ── Sessions ──────────────────────────────────────────────────────────────────

@app.post("/sessions")
def create_session(body: dict):
    sid = str(uuid.uuid4())
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""INSERT INTO sessions
            (id,deck_type,user_prompt,tone,theme,visual_density,audience,brand_profile_id,user_id)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (sid, body.get("deck_type",""), body.get("user_prompt",""),
             body.get("tone","Professional"), body.get("theme","Executive Dark"),
             body.get("visual_density","medium"), body.get("audience","Business Executives"),
             body.get("brand_profile_id"), body.get("user_id","default")))
        conn.commit()
    finally:
        conn.close()
    return {"session_id": sid}

@app.put("/sessions/{sid}")
def update_session(sid: str, body: dict):
    conn = get_connection(); cur = conn.cursor()
    sets, vals = [], []
    for k in ["deck_type","user_prompt","tone","theme","visual_density","audience","deck_json"]:
        if k in body:
            v = body[k]
            sets.append(f"{k}=?")
            vals.append(json.dumps(v) if isinstance(v, (dict,list)) else v)
    sets.append("updated_at=CURRENT_TIMESTAMP")
    vals.append(sid)
    cur.execute(f"UPDATE sessions SET {','.join(sets)} WHERE id=?", vals)
    conn.commit(); conn.close()
    return {"session_id": sid}

@app.get("/sessions")
def get_sessions():
    conn = get_connection(); cur = conn.cursor()
    cur.execute("""SELECT s.id,s.created_at,s.deck_type,s.user_prompt,s.theme,
        d.slide_count FROM sessions s
        LEFT JOIN generated_decks d ON s.id=d.session_id
        ORDER BY s.created_at DESC LIMIT 20""")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close(); return rows


# ── Clarification ─────────────────────────────────────────────────────────────

@app.post("/clarify")
def clarify(body: dict):
    try:
        q = generate_clarification_questions(body.get("deck_type",""), body.get("user_prompt",""))
        return {"questions": q if isinstance(q, list) else q.get("questions", [])}
    except Exception as e:
        return {"questions": [
            {"id":"audience","question":"Who is the primary audience?",
             "options":["C-Suite","Board","Investors","Sales Team","Technical Team"]},
            {"id":"objective","question":"Primary objective?",
             "options":["Get approval","Win funding","Drive sales","Share insights"]},
            {"id":"data_focus","question":"Data emphasis?",
             "options":["Heavy data/charts","Balanced","Mostly narrative"]},
        ]}


# ── Generate ──────────────────────────────────────────────────────────────────

@app.post("/generate")
def generate(body: dict):
    try:
        deck_type  = body.get("deck_type","Custom Deck")
        prompt     = body.get("user_prompt","")
        user_id    = body.get("user_id","default")
        audience   = body.get("audience","Business Executives")
        tone       = body.get("tone","Professional")
        objective  = body.get("objective","Inform stakeholders")
        v_density  = body.get("visual_density","medium")
        data_focus = body.get("data_focus","")

        if not prompt.strip():
            raise HTTPException(400, "user_prompt is required")

        # Build context
        context = body.get("context","")
        if data_focus:
            context += f" Data focus: {data_focus}."
        for k, v in body.get("clarification_answers", {}).items():
            context += f" {k}: {v}."

        # Adaptive memory context
        mem = get_adaptive_context(user_id)
        if mem.get("key_metrics"):
            context += f" Key metrics: {', '.join(list(mem['key_metrics'])[:3])}."
        if mem.get("product_names"):
            context += f" Products: {', '.join(list(mem['product_names'])[:2])}."

        # Brand context
        brand_schema = None
        if body.get("brand_schema_id"):
            brand_schema = load_brand_schema(body["brand_schema_id"])
            if brand_schema:
                bd = schema_to_dict(brand_schema)
                context += f" Brand: #{bd.get('primary','')} primary, layout={bd.get('layout_style','')}."

        kpi_summary = {}
        try: kpi_summary = get_kpi_summary()
        except: pass

        print(f"[Generate] type={deck_type} tone={tone} audience={audience}")
        print(f"[Generate] prompt={prompt[:80]}...")
        print(f"[Generate] context={context[:100]}")

        deck_json = generate_deck_structure(
            deck_type=deck_type, user_prompt=prompt,
            audience=audience, tone=tone, objective=objective,
            visual_density=v_density, context=context, kpi_summary=kpi_summary,
        )

        # ── Multi-Agent Orchestration ──────────────────────────────────────────
        enable_agents = body.get("enable_agents", True)
        if enable_agents:
            print("[Generate] Running multi-agent orchestration...")
            try:
                deck_json = orchestrate(
                    deck_json,
                    assets=[],
                    session_context={
                        "audience": audience, "tone": tone,
                        "objective": objective, "deck_type": deck_type,
                    }
                )
                print(f"[Generate] Orchestration complete. "
                      f"narrative={deck_json.get('_narrative_score')}, "
                      f"coherence={deck_json.get('_coherence_score')}")
            except Exception as oe:
                print(f"[Generate] Orchestration failed (non-fatal): {oe}")

        # Persist
        sid = body.get("session_id")
        if sid:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("UPDATE sessions SET deck_json=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",
                        (json.dumps(deck_json), sid))
            conn.commit(); conn.close()

        # Update memory
        try:
            update_memory_from_session(
                {"deck_type":deck_type,"user_prompt":prompt,"tone":tone,
                 "theme":body.get("theme","Executive Dark"),"audience":audience},
                deck_json, user_id)
        except: pass

        return deck_json

    except HTTPException: raise
    except Exception as e:
        print(f"[Generate] ERROR:\n{traceback.format_exc()}")
        raise HTTPException(500, f"Generation failed: {str(e)}")


# ── Build PPTX ────────────────────────────────────────────────────────────────

@app.post("/build-pptx")
def build_pptx_endpoint(body: dict):
    deck_json = body.get("deck_json")
    if not deck_json:
        raise HTTPException(400, "deck_json required")

    theme_name      = body.get("theme","Corporate Clean")
    session_id      = body.get("session_id","")
    brand_schema_id = body.get("brand_schema_id")
    enable_images   = body.get("enable_images", False)
    enable_ai_imgs  = body.get("enable_ai_images", False)
    deck_type       = body.get("deck_type", deck_json.get("deck_type","Custom Deck"))
    user_id         = body.get("user_id","default")

    # Load brand schema
    brand_schema = None
    if brand_schema_id:
        try:
            bs = load_brand_schema(brand_schema_id)
            if bs: brand_schema = schema_to_dict(bs)
        except Exception as e:
            print(f"[BuildPPTX] Brand schema load failed: {e}")

    # Legacy brand profile
    brand_profile = None
    if body.get("brand_profile_id") and not brand_schema:
        try:
            from engines.brand_engine import load_brand_profile
            brand_profile = load_brand_profile(body["brand_profile_id"])
        except: pass

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = str(OUTPUT_DIR / f"deck_{uuid.uuid4().hex[:8]}.pptx")

    try:
        slides     = deck_json.get("slides", [])
        brand_dict = brand_schema or brand_profile or {}

        # ── Get theme colors for chart rendering ──────────────────────────────
        theme = get_theme(theme_name) if not brand_dict else brand_dict

        # ── Load extracted assets from DB ─────────────────────────────────────
        db_assets = []
        try:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("""SELECT source_file,asset_type,file_path,description,tags
                FROM asset_library WHERE file_path IS NOT NULL LIMIT 100""")
            for row in cur.fetchall():
                r = dict(row)
                r["tags"] = json.loads(r.get("tags","[]") or "[]")
                db_assets.append(r)
            conn.close()
            if db_assets:
                print(f"[BuildPPTX] {len(db_assets)} extracted assets available")
        except Exception as e:
            print(f"[BuildPPTX] Asset DB load error: {e}")

        # ── Per-slide enrichment ──────────────────────────────────────────────
        for idx, slide in enumerate(slides):
            stype = slide.get("type","bullets")
            stitle = slide.get("title","")

            # 1. Validate + render chart ───────────────────────────────────────
            if stype == "chart" and slide.get("chart_config"):
                cfg = slide["chart_config"]
                errors = validate_chart_data(cfg)
                if errors:
                    print(f"[BuildPPTX] Slide {idx+1} chart errors: {errors} — repairing")
                    cfg = repair_chart_data(cfg)
                    slide["chart_config"] = cfg

                if not slide.get("_chart_image_path"):
                    brand_for_chart = {
                        "chart_palette": theme.get("chart_colors",["1B4F8A","F4A623","2ECC71","E74C3C"])
                                         if "chart_colors" in theme
                                         else brand_dict.get("chart_palette",["1B4F8A","F4A623","2ECC71","E74C3C"]),
                        "background_color": theme.get("background_color","FFFFFF"),
                        "heading_font":     theme.get("heading_font","Calibri"),
                        "primary":          theme.get("primary_color","1B4F8A"),
                        "accent":           theme.get("accent_color","F4A623"),
                    }
                    path = render_chart_from_config(cfg, brand_for_chart)
                    if path and Path(path).exists():
                        slide["_chart_image_path"] = path
                        print(f"[BuildPPTX] Chart ✅ slide {idx+1}: {Path(path).name}")
                    else:
                        print(f"[BuildPPTX] Chart ❌ slide {idx+1}: render failed")

            # 2. Stock / AI images ─────────────────────────────────────────────
            if enable_images and stype in ("cover","bullets","section_divider","closing","two_column"):
                if not slide.get("_bg_image_path"):
                    try:
                        spec = infer_visual_spec(slide, deck_type, theme_name, brand_dict)
                        img  = get_slide_image(spec, enable_ai=enable_ai_imgs)
                        if img:
                            slide["_bg_image_path"] = img
                            print(f"[BuildPPTX] Image ✅ slide {idx+1}: {Path(img).name}")
                        else:
                            print(f"[BuildPPTX] Image ❌ slide {idx+1}: no result for '{spec.image_query}'")
                    except Exception as e:
                        print(f"[BuildPPTX] Image error slide {idx+1}: {e}")

            # 3. Asset matching from uploaded PDFs/PPTXs ────────────────────────
            if db_assets and not slide.get("_bg_image_path") and not slide.get("_chart_image_path"):
                try:
                    img_assets = [a for a in db_assets if a.get("asset_type") == "image"
                                  and a.get("file_path") and Path(a["file_path"]).exists()]
                    if img_assets:
                        best = get_best_asset_for_slide(slide, img_assets)
                        if best and best.get("path") and Path(best["path"]).exists():
                            slide["_asset_image_path"] = best["path"]
                            print(f"[BuildPPTX] Asset match ✅ slide {idx+1}: {best['path']}")
                except Exception as e:
                    print(f"[BuildPPTX] Asset match error slide {idx+1}: {e}")

        # ── Build PPTX ────────────────────────────────────────────────────────
        built = build_deck(deck_json, theme_name, brand_profile or brand_schema, output_path)
        built = str(built).replace("\\", "/")

        # DB record
        try:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("INSERT INTO generated_decks (id,session_id,file_path,slide_count,theme) VALUES (?,?,?,?,?)",
                        (str(uuid.uuid4()), session_id, built, len(slides), theme_name))
            conn.commit(); conn.close()
        except Exception as e:
            print(f"[BuildPPTX] DB record error (non-fatal): {e}")

        return {"file_path": built, "slide_count": len(slides),
                "charts_rendered": sum(1 for s in slides if s.get("_chart_image_path")),
                "images_attached": sum(1 for s in slides if s.get("_bg_image_path") or s.get("_asset_image_path"))}

    except Exception as e:
        print(f"[BuildPPTX] FATAL:\n{traceback.format_exc()}")
        raise HTTPException(500, f"Build failed: {str(e)}")


# ── Slide ops ─────────────────────────────────────────────────────────────────

@app.post("/slides/regenerate")
def regen_slide(body: dict):
    try:
        return regenerate_slide(body.get("slide_data",{}), body.get("instruction","Improve this slide"), body.get("theme",""))
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/slides/smartart-preview")
def smartart_preview(body: dict):
    """Return SmartArt type inference for a slide."""
    from engines.smartart_engine import _infer_smartart_type
    t = _infer_smartart_type(body.get("slide",{}))
    return {"inferred_type": t}


# ── Brand Intelligence ────────────────────────────────────────────────────────

def _save_upload(file_bytes: bytes, filename: str, prefix: str) -> Path:
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", filename or "upload.bin")
    p    = UPLOAD_DIR / f"{prefix}_{uuid.uuid4().hex[:8]}_{safe}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    with open(str(p), "wb") as f:
        f.write(file_bytes)
    return p

@app.post("/brand/upload-pdf")
async def brand_upload_pdf(file: UploadFile = File(...)):
    try:
        raw   = await file.read()
        if not raw: raise HTTPException(400, "Empty file")
        fpath = _save_upload(raw, file.filename, "brand")
        print(f"[BrandPDF] {len(raw):,} bytes → {fpath.name}")
        schema    = extract_brand_from_pdf(str(fpath))
        schema_id = save_brand_schema(schema)
        return {"profile_id": schema_id, "brand_schema_id": schema_id,
                "brand_data": schema_to_dict(schema), "confidence": schema.confidence}
    except HTTPException: raise
    except Exception as e:
        print(f"[BrandPDF] ERROR: {traceback.format_exc()}")
        raise HTTPException(500, f"Brand PDF extraction failed: {str(e)}")

@app.post("/brand/upload-pptx")
async def brand_upload_pptx(file: UploadFile = File(...)):
    try:
        raw   = await file.read()
        if not raw: raise HTTPException(400, "Empty file")
        fpath = _save_upload(raw, file.filename, "brand")
        print(f"[BrandPPTX] {len(raw):,} bytes → {fpath.name}")
        schema    = extract_brand_from_pptx(str(fpath))
        schema_id = save_brand_schema(schema)

        # Also try legacy brand engine
        legacy_id = schema_id
        try:
            from engines.brand_engine import extract_brand_from_pptx as le, save_brand_profile
            lp = le(str(fpath))
            if lp: legacy_id = save_brand_profile(lp)
        except: pass

        return {"profile_id": legacy_id, "brand_schema_id": schema_id,
                "brand_data": schema_to_dict(schema), "confidence": schema.confidence}
    except HTTPException: raise
    except Exception as e:
        print(f"[BrandPPTX] ERROR: {traceback.format_exc()}")
        raise HTTPException(500, f"Brand PPTX extraction failed: {str(e)}")

@app.get("/brand/schemas")
def list_brand_schemas():
    try:
        conn = get_connection(); cur = conn.cursor()
        cur.execute("""SELECT id,name,primary_color,secondary_color,accent_color,
            layout_style,confidence,created_at FROM brand_schemas
            ORDER BY created_at DESC LIMIT 20""")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close(); return rows
    except: return []


# ── Asset Intelligence ────────────────────────────────────────────────────────

@app.post("/assets/upload")
async def upload_asset_doc(file: UploadFile = File(...)):
    try:
        raw   = await file.read()
        fpath = _save_upload(raw, file.filename, "asset")
        ext   = (file.filename or "").lower().split(".")[-1]

        if ext == "pdf":
            assets = extract_assets_from_pdf(str(fpath))
        elif ext in ("pptx","ppt"):
            assets = extract_assets_from_pptx(str(fpath))
        else:
            return {"assets": [], "message": "Unsupported type — use PDF or PPTX"}

        # Store in DB
        conn = get_connection(); cur = conn.cursor()
        saved = 0
        for a in assets:
            if a.get("hash"):
                try:
                    cur.execute("""INSERT OR IGNORE INTO asset_library
                        (id,source_file,asset_type,file_path,page_num,description,tags,hash,size_bytes)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                        (str(uuid.uuid4()), file.filename, a["type"],
                         a.get("path"), a.get("page",0), a.get("description",""),
                         json.dumps(a.get("tags",[])), a["hash"], a.get("size_bytes",0)))
                    saved += 1
                except: pass
        conn.commit(); conn.close()

        result = {
            "assets_extracted": len(assets),
            "assets_saved":     saved,
            "images":  sum(1 for a in assets if a["type"]=="image"),
            "charts":  sum(1 for a in assets if a["type"]=="chart"),
            "tables":  sum(1 for a in assets if a["type"]=="table"),
        }
        print(f"[Assets] {result}")
        return result
    except Exception as e:
        print(f"[Assets] ERROR: {traceback.format_exc()}")
        raise HTTPException(500, f"Asset extraction failed: {str(e)}")


# ── Memory ────────────────────────────────────────────────────────────────────

@app.get("/memory/{user_id}")
def get_memory(user_id: str = "default"):
    return load_memory(user_id)

@app.get("/memory/{user_id}/context")
def get_memory_ctx(user_id: str = "default"):
    return get_adaptive_context(user_id)

@app.delete("/memory/{user_id}")
def del_memory(user_id: str = "default"):
    reset_memory(user_id); return {"message": "Memory reset"}


# ── Brain Mode ────────────────────────────────────────────────────────────────

@app.post("/brain/start")
def brain_start(body: dict):
    deck_type = body.get("deck_type","Custom Deck")
    user_id   = body.get("user_id","default")
    session   = start_brain_session()
    opening   = generate_opening_question(deck_type, user_id)
    bid = str(uuid.uuid4()); session["id"] = bid
    conn = get_connection(); cur = conn.cursor()
    cur.execute("INSERT INTO brain_sessions (id,user_id,messages,turns,deck_type) VALUES (?,?,?,?,?)",
                (bid, user_id, json.dumps(session["messages"]), 0, deck_type))
    conn.commit(); conn.close()
    return {"brain_session_id": bid, "opening_question": opening}

@app.post("/brain/chat")
def brain_chat(body: dict):
    try:
        bid     = body.get("brain_session_id")
        msg     = body.get("message","")
        user_id = body.get("user_id","default")
        session = start_brain_session()
        if bid:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("SELECT * FROM brain_sessions WHERE id=?", (bid,))
            row = cur.fetchone(); conn.close()
            if row:
                session["messages"]    = json.loads(row["messages"] or "[]")
                session["turn"]        = row["turns"]
                session["synthesized"] = bool(row["synthesized"])
        result = brain_respond(session, msg, user_id)
        if bid:
            conn = get_connection(); cur = conn.cursor()
            cur.execute("""UPDATE brain_sessions SET messages=?,turns=?,synthesized=?,cognitive_brief=? WHERE id=?""",
                (json.dumps(result["session"]["messages"]),
                 result["session"]["turn"],
                 1 if result["session"]["synthesized"] else 0,
                 json.dumps(result["session"].get("cognitive_brief")) if result["session"].get("cognitive_brief") else None,
                 bid))
            conn.commit(); conn.close()
        return result
    except Exception as e:
        raise HTTPException(500, str(e))


# ── Themes / Data ─────────────────────────────────────────────────────────────

@app.get("/themes")
def get_themes():
    try: return {"themes": list_themes()}
    except: return {"themes": ["Corporate Clean","Executive Dark","Consulting Minimal","Futuristic","Investor Pitch"]}

@app.get("/data/kpi-summary")
def kpi_summary():
    try: return get_kpi_summary()
    except: return {}

@app.post("/data/upload")
async def upload_data(file: UploadFile = File(...)):
    raw   = await file.read()
    fpath = _save_upload(raw, file.filename, "data")
    return {"message": "Uploaded", "path": str(fpath)}


# ── Download ──────────────────────────────────────────────────────────────────

@app.get("/download/{filename}")
def download_file(filename: str):
    fp = OUTPUT_DIR / filename
    if not fp.exists():
        matches = list((Path(__file__).parent.parent / "data").rglob(filename))
        if matches: fp = matches[0]
        else: raise HTTPException(404, f"File not found: {filename}")
    return FileResponse(str(fp),
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        filename=filename,
        headers={"Content-Disposition": f"attachment; filename={filename}"})

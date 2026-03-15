# 🎯 Deck Engine — AI-Powered Organizational Narrative & Presentation Platform

A production-ready SaaS platform for generating brand-consistent, enterprise-grade presentation decks with AI narrative intelligence.

---

## 🏗️ Architecture Overview

```
deck_engine/
├── backend/
│   └── main.py              # FastAPI backend — all API endpoints
├── frontend/
│   └── app.py               # Streamlit UI — 5-step wizard
├── engines/
│   ├── narrative_engine.py  # OpenAI: narrative, slides, insights, images
│   ├── deck_builder.py      # Deterministic PPTX rendering (python-pptx)
│   ├── chart_engine.py      # Native editable PPT charts (deterministic)
│   └── brand_engine.py      # Theme system, brand extraction, compliance
├── database/
│   ├── schema.py            # SQLite schema + connection
│   └── synthetic_data.py    # Business KPI data generator
├── demo_build.py            # Offline demo — builds sample decks
├── requirements.txt
└── README.md
```

---

## ⚡ Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set OpenAI API Key

```bash
export OPENAI_API_KEY="sk-..."
```

### 3. Start Backend (FastAPI)

```bash
cd deck_engine
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Start Frontend (Streamlit)

In a new terminal:

```bash
cd deck_engine
streamlit run frontend/app.py --server.port 8501
```

Open: http://localhost:8501

### 5. Run Offline Demo (no API key needed)

```bash
python demo_build.py
```
Generates 3 sample PPTX decks in `/tmp/deck_outputs/`

---

## 🎨 Built-in Themes

| Theme | Style | Primary Use |
|-------|-------|-------------|
| **Corporate Clean** | Light | General business |
| **Executive Dark** | Dark | Board presentations |
| **Consulting Minimal** | Light | McKinsey-style |
| **Futuristic** | Dark | Tech/AI companies |
| **Investor Pitch** | Light | VC fundraising |

---

## 🧠 AI Usage (OpenAI)

| Function | Model | Purpose |
|----------|-------|---------|
| Deck structure generation | GPT-4o | Full slide JSON from prompt |
| Slide regeneration | GPT-4o | Single slide improvement |
| Clarification questions | GPT-4o-mini | Audience/tone questions |
| Insight synthesis | GPT-4o-mini | Data → executive insights |
| Brand PDF extraction | GPT-4o-mini | Color/font extraction |
| Image generation | DALL-E 3 | Context-aware visuals |

**Not AI:** Layout math, chart rendering, PPTX building, styling — all deterministic.

---

## 📐 Slide Geometry Rules (Enforced)

- **Aspect ratio:** 16:9 (13.33" × 7.5")
- **Max bullets per slide:** 6 (auto-splits to continuation slide)
- **Max chars per bullet:** 90 (auto-truncates)
- **Max title words:** 10 (auto-truncates)
- **Chart width:** 60-70% of slide width (max 9")
- **Max chart categories:** 10
- **Max chart series:** 4
- **Margins:** 0.6" horizontal, 0.5" vertical

---

## 🗄️ Database Schema (SQLite)

### `sessions`
Persists user sessions with all preferences and generated deck JSON.

### `brand_profiles`
Stores extracted brand colors, fonts, density rules, chart styling.

### `generated_decks`
Records all built PPTX files with metadata.

### `datasets`
Synthetic and uploaded business datasets for charts.

### `metrics`
Time-series metrics (ARR, revenue, etc.) for quick KPI lookups.

### `dimensions`
Category hierarchies (regions, products, time periods).

---

## 📊 Slide Types

| Type | Description |
|------|-------------|
| `cover` | Split-panel title slide with company info |
| `kpi` | 2-4 large stat callout boxes |
| `bullets` | Executive bullets with auto-split |
| `chart` | Native editable PPT chart + insight |
| `two_column` | Side-by-side comparison layout |
| `section_divider` | Section break with number + title |
| `closing` | Full-bleed closing slide |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/sessions` | Create session |
| GET | `/sessions/{id}` | Get session |
| PUT | `/sessions/{id}` | Update session |
| GET | `/sessions` | List recent sessions |
| POST | `/clarify` | Get clarification questions |
| POST | `/generate` | Generate deck JSON (AI) |
| POST | `/build-pptx` | Build PPTX from JSON |
| GET | `/download/{file}` | Download PPTX |
| POST | `/slides/regenerate` | Regenerate one slide (AI) |
| POST | `/slides/insight` | Extract insights (AI) |
| POST | `/slides/image` | Generate image (AI) |
| GET | `/themes` | List available themes |
| POST | `/brand/upload-pptx` | Extract brand from PPTX |
| POST | `/brand/upload-pdf` | Extract brand from PDF (AI) |
| POST | `/brand/compliance-check` | Check brand compliance |
| GET | `/data/kpi-summary` | Get KPI summary |
| GET | `/data/chart/{type}` | Get chart config |
| POST | `/data/upload` | Upload CSV/Excel dataset |

---

## 🏭 Deck JSON Schema

```json
{
  "title": "Deck Title",
  "slides": [
    {
      "type": "cover",
      "title": "Presentation Title",
      "subtitle": "Subtitle",
      "meta": "Date / Company",
      "right_content": "Teaser text"
    },
    {
      "type": "kpi",
      "title": "Key Metrics",
      "stats": [{"value": "$75M", "label": "ARR"}],
      "notes": "As of Q4 2024"
    },
    {
      "type": "bullets",
      "title": "Slide Title",
      "body": "Optional intro",
      "bullets": ["Point 1", "Point 2"]
    },
    {
      "type": "chart",
      "title": "Chart Title",
      "chart_config": {
        "type": "column",
        "title": "Chart subtitle",
        "categories": ["Q1", "Q2"],
        "series": [{"name": "Revenue", "values": [100, 200]}]
      },
      "insight": "Key takeaway text"
    },
    {
      "type": "two_column",
      "title": "Comparison Slide",
      "left_column": {"header": "Left", "bullets": ["..."]},
      "right_column": {"header": "Right", "bullets": ["..."]}
    },
    {
      "type": "section_divider",
      "section_num": 1,
      "title": "Section Name",
      "subtitle": "Description"
    },
    {
      "type": "closing",
      "title": "Thank You",
      "contact": "contact info"
    }
  ]
}
```

---

## 🔑 Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | required | OpenAI API key |
| `DECK_DB_PATH` | `/tmp/deck_engine.db` | SQLite database path |
| `API_BASE` | `http://localhost:8000` | Backend URL (for frontend) |

---

## 📦 Key Dependencies

- **python-pptx**: PPTX generation + native editable charts
- **FastAPI + uvicorn**: REST API backend
- **Streamlit**: Interactive web frontend
- **OpenAI**: GPT-4o for narrative, DALL-E 3 for images
- **SQLite**: Session + brand + data persistence (built-in Python)
- **pandas**: Data manipulation for uploaded datasets
- **PyMuPDF**: PDF text extraction for brand PDFs

---

## 🚀 Production Deployment

### Docker

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000 8501
CMD bash -c "uvicorn backend.main:app --host 0.0.0.0 --port 8000 & streamlit run frontend/app.py --server.port 8501 --server.headless true"
```

### Key Considerations
- Use PostgreSQL instead of SQLite for multi-user production
- Add Redis for session caching
- Store PPTX files in S3/GCS, not local disk
- Add authentication (OAuth2/JWT)
- Rate-limit OpenAI calls per user
- Use CDN for static assets

---

## 🧪 Testing the System

```bash
# 1. Test DB + data seeding
python -c "from database.schema import init_db; from database.synthetic_data import seed_synthetic_data; init_db(); seed_synthetic_data(); print('OK')"

# 2. Test theme engine
python -c "from engines.brand_engine import get_theme; print(get_theme('Executive Dark'))"

# 3. Test PPTX builder (offline, no OpenAI)
python demo_build.py

# 4. Test full API
curl http://localhost:8000/health
curl http://localhost:8000/themes
curl http://localhost:8000/data/kpi-summary
```

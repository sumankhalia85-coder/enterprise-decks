"""
Database schema — Cognitive Presentation Intelligence System
"""
import sqlite3, os, json
from pathlib import Path

_BASE    = Path(__file__).parent.parent
DB_PATH  = os.environ.get("DECK_DB_PATH", str(_BASE / "data" / "deck_engine.db"))
Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)

def get_connection():
    # Adding timeout=30.0 to handle concurrent write back-offs without failing
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    try:
        cur  = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.executescript("""
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        deck_type TEXT, user_prompt TEXT, clarification_data TEXT,
        tone TEXT, theme TEXT, visual_density TEXT, audience TEXT,
        deck_json TEXT, brand_profile_id TEXT, brand_schema_id TEXT,
        cognitive_brief TEXT, user_id TEXT DEFAULT 'default'
    );

    CREATE TABLE IF NOT EXISTS brand_profiles (
        id TEXT PRIMARY KEY, name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        primary_color TEXT, secondary_color TEXT, accent_color TEXT,
        background_color TEXT, text_color TEXT,
        heading_font TEXT, body_font TEXT,
        visual_density TEXT, tone_hints TEXT, chart_style TEXT,
        raw_metadata TEXT
    );

    CREATE TABLE IF NOT EXISTS brand_schemas (
        id TEXT PRIMARY KEY, name TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        primary_color TEXT, secondary_color TEXT, accent_color TEXT,
        background_color TEXT, text_dark_color TEXT,
        heading_font TEXT, body_font TEXT,
        layout_style TEXT, chart_palette TEXT,
        logo_path TEXT, margin_h REAL, margin_v REAL,
        chart_style TEXT, source_file TEXT,
        confidence REAL DEFAULT 0.0, raw_json TEXT
    );

    CREATE TABLE IF NOT EXISTS generated_decks (
        id TEXT PRIMARY KEY, session_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        file_path TEXT, slide_count INTEGER, theme TEXT,
        FOREIGN KEY (session_id) REFERENCES sessions(id)
    );

    CREATE TABLE IF NOT EXISTS asset_library (
        id TEXT PRIMARY KEY,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source_file TEXT, asset_type TEXT,
        file_path TEXT, page_num INTEGER,
        description TEXT, tags TEXT,
        hash TEXT UNIQUE, size_bytes INTEGER
    );

    CREATE TABLE IF NOT EXISTS brain_sessions (
        id TEXT PRIMARY KEY, user_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        messages TEXT, turns INTEGER DEFAULT 0,
        cognitive_brief TEXT, deck_type TEXT, synthesized INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS datasets (
        id TEXT PRIMARY KEY, name TEXT, category TEXT,
        data_json TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS metrics (
        id TEXT PRIMARY KEY, dataset_id TEXT,
        metric_name TEXT, metric_value REAL, period TEXT, dimension TEXT,
        FOREIGN KEY (dataset_id) REFERENCES datasets(id)
    );
    """)
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()

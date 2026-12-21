import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "betintel.db"

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS fixtures (
            id TEXT PRIMARY KEY, home_team TEXT NOT NULL, away_team TEXT NOT NULL,
            league TEXT NOT NULL, kickoff TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'scheduled',
            source TEXT, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS team_rates (
            team TEXT PRIMARY KEY, league TEXT NOT NULL, attack_rate REAL NOT NULL,
            defence_rate REAL NOT NULL, sample_size INTEGER NOT NULL DEFAULT 0,
            source TEXT, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT, fixture_id TEXT NOT NULL,
            market TEXT NOT NULL, selection TEXT NOT NULL, odds REAL NOT NULL,
            probability REAL, quality TEXT NOT NULL, source TEXT, observed_at TEXT NOT NULL,
            FOREIGN KEY(fixture_id) REFERENCES fixtures(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, fixture_id TEXT NOT NULL,
            model TEXT NOT NULL, home_lambda REAL NOT NULL, away_lambda REAL NOT NULL,
            score_matrix_json TEXT NOT NULL, created_at TEXT NOT NULL,
            FOREIGN KEY(fixture_id) REFERENCES fixtures(id) ON DELETE CASCADE
        );
        """)

from pathlib import Path
from fastapi.responses import FileResponse
import csv, io, json, uuid
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from fastapi import FastAPI, UploadFile, File, HTTPException
from betintel.config import APP_NAME, VERSION, TIMEZONE, COUPON_CONFIG
from betintel.db import init_db, connect
from betintel.schemas import FixtureIn, TeamRatesIn, PredictionIn
from betintel.model import build_score_matrix, derive_markets, estimate_lambdas
from betintel.optimizer import build_coupon_candidates

app = FastAPI(title=f"{APP_NAME} API", version=VERSION)
init_db()

def now_iso():
    return datetime.now(timezone.utc).isoformat()

@app.get("/health")
def health():
    return {"status": "ok", "app": APP_NAME, "version": VERSION}

@app.get("/api/config")
def get_config():
    return COUPON_CONFIG

@app.post("/api/fixtures")
def upsert_fixture(payload: FixtureIn):
    with connect() as c:
        c.execute(
            "INSERT INTO fixtures(id,home_team,away_team,league,kickoff,status,source,updated_at) VALUES(?,?,?,?,?,?,?,?) "
            "ON CONFLICT(id) DO UPDATE SET home_team=excluded.home_team,away_team=excluded.away_team,"
            "league=excluded.league,kickoff=excluded.kickoff,status=excluded.status,source=excluded.source,updated_at=excluded.updated_at",
            (payload.id,payload.home_team,payload.away_team,payload.league,payload.kickoff,payload.status,payload.source,now_iso())
        )
    return {"saved": True, "fixture_id": payload.id}

@app.get("/api/fixtures/today")
def fixtures_today(timezone_name: str = TIMEZONE):
    try:
        tz = ZoneInfo(timezone_name)
    except Exception:
        raise HTTPException(400, "Unknown timezone")
    today = datetime.now(tz).date()
    with connect() as c:
        rows = c.execute("SELECT * FROM fixtures ORDER BY kickoff").fetchall()
    result = []
    for row in rows:
        try:
            dt = datetime.fromisoformat(row["kickoff"].replace("Z","+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            if dt.astimezone(tz).date() == today:
                result.append(dict(row))
        except ValueError:
            continue
    return {"date": today.isoformat(), "timezone": timezone_name, "fixtures": result}

@app.post("/api/teams/{team_name}/ratings")
def upsert_team_rates(team_name: str, payload: TeamRatesIn):
    with connect() as c:
        c.execute(
            "INSERT INTO team_rates(team,league,attack_rate,defence_rate,sample_size,source,updated_at) VALUES(?,?,?,?,?,?,?) "
            "ON CONFLICT(team) DO UPDATE SET league=excluded.league,attack_rate=excluded.attack_rate,"
            "defence_rate=excluded.defence_rate,sample_size=excluded.sample_size,source=excluded.source,updated_at=excluded.updated_at",
            (team_name,payload.league,payload.attack_rate,payload.defence_rate,payload.sample_size,payload.source,now_iso())
        )
    return {"saved": True, "team": team_name}

@app.post("/api/matches/{fixture_id}/predict")
def predict_match(fixture_id: str, payload: PredictionIn):
    with connect() as c:
        fixture = c.execute("SELECT * FROM fixtures WHERE id=?", (fixture_id,)).fetchone()
        if not fixture:
            raise HTTPException(404, "Fixture not found")
        home = c.execute("SELECT * FROM team_rates WHERE team=?", (fixture["home_team"],)).fetchone()
        away = c.execute("SELECT * FROM team_rates WHERE team=?", (fixture["away_team"],)).fetchone()
        if not home or not away:
            raise HTTPException(422, "Both teams need attack/defence rates before prediction.")
        hl, al = estimate_lambdas(dict(home), dict(away), payload.home_advantage,
                                  payload.league_home_goals, payload.league_away_goals)
        matrix = build_score_matrix(hl, al, payload.max_goals)
        markets = derive_markets(matrix)
        cur = c.execute(
            "INSERT INTO predictions(fixture_id,model,home_lambda,away_lambda,score_matrix_json,created_at) VALUES(?,?,?,?,?,?)",
            (fixture_id,"independent_poisson_baseline",hl,al,json.dumps(matrix),now_iso())
        )
    return {
        "prediction_id": cur.lastrowid, "fixture": dict(fixture),
        "model": "independent_poisson_baseline",
        "expected_goals": {"home": hl, "away": al},
        "markets": markets, "score_matrix": matrix,
        "limitations": ["Baseline independent Poisson model; not calibrated.",
                        "No lineup, injury, Elo, Dixon-Coles or Bayesian fitting."]
    }

@app.post("/api/import/csv")
async def import_csv(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(400, "Upload a CSV file.")
    raw = (await file.read()).decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(raw))
    required = {"match","league","kickoff","market","selection","odds","probability","quality"}
    if not required.issubset(set(reader.fieldnames or [])):
        raise HTTPException(400, f"Missing columns: {sorted(required-set(reader.fieldnames or []))}")
    imported = rejected = 0
    with connect() as c:
        for row in reader:
            try:
                parts = row["match"].split(" vs ")
                if len(parts) != 2:
                    raise ValueError("match must be 'Home vs Away'")
                fixture_id = str(uuid.uuid5(uuid.NAMESPACE_URL, row["match"]+"|"+row["kickoff"]))
                odds, probability = float(row["odds"]), float(row["probability"])
                quality = row["quality"].strip().title()
                if odds <= 1 or not 0 < probability < 1 or quality not in ("High","Medium","Low"):
                    raise ValueError("invalid odds/probability/quality")
                c.execute(
                    "INSERT OR IGNORE INTO fixtures(id,home_team,away_team,league,kickoff,status,source,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                    (fixture_id,parts[0].strip(),parts[1].strip(),row["league"],row["kickoff"],"scheduled","csv",now_iso())
                )
                c.execute(
                    "INSERT INTO candidates(fixture_id,market,selection,odds,probability,quality,source,observed_at) VALUES(?,?,?,?,?,?,?,?)",
                    (fixture_id,row["market"],row["selection"],odds,probability,quality,"csv",now_iso())
                )
                imported += 1
            except Exception:
                rejected += 1
    return {"imported": imported, "rejected": rejected,
            "note": "Imported probabilities are accepted as supplied and are not independently verified."}

@app.get("/api/candidates/today")
def today_candidates(timezone_name: str = TIMEZONE, min_quality: str = "Medium"):
    try:
        tz = ZoneInfo(timezone_name)
    except Exception:
        raise HTTPException(400, "Unknown timezone")
    today = datetime.now(tz).date()
    with connect() as c:
        rows = c.execute(
            "SELECT c.*,f.home_team,f.away_team,f.league,f.kickoff FROM candidates c JOIN fixtures f ON f.id=c.fixture_id"
        ).fetchall()
    out = []
    for row in rows:
        try:
            dt = datetime.fromisoformat(row["kickoff"].replace("Z","+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            if dt.astimezone(tz).date() != today:
                continue
        except ValueError:
            continue
        if row["quality"] == "Low" or (min_quality == "High" and row["quality"] != "High"):
            continue
        out.append(dict(row))
    return {"date": today.isoformat(), "timezone": timezone_name, "candidates": out}

@app.get("/api/coupons/candidates")
def coupon_candidates(min_odds: float = 1.2, max_odds: float = 2.5, budget: int = 50000):
    with connect() as c:
        rows = c.execute(
            "SELECT c.*,f.home_team,f.away_team,f.league,f.kickoff FROM candidates c JOIN fixtures f ON f.id=c.fixture_id"
        ).fetchall()
    result = build_coupon_candidates([dict(r) for r in rows], min_odds, max_odds, max(1000,min(budget,200000)))
    return {"configuration": COUPON_CONFIG, "coupons": result,
            "warning": "Joint success probability is an independence approximation, not a validated joint model."}
    @app.get("/")
def dashboard():
    frontend_file = Path(__file__).resolve().parent.parent / "frontend" / "index.html"
    if not frontend_file.exists():
        raise HTTPException(404, "Dashboard file not found")
    return FileResponse(frontend_file)

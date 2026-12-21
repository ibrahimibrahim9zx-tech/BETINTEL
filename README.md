# BETINTEL v1.1 — Data Engine + Prediction Core

## Run
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn betintel.main:app --reload
```
Windows activation: `.venv\\Scripts\\activate`
Open http://127.0.0.1:8000/docs.

## Endpoints
- GET `/health`
- GET `/api/config`
- POST `/api/fixtures`
- GET `/api/fixtures/today?timezone_name=Asia/Baghdad`
- POST `/api/teams/{team_name}/ratings`
- POST `/api/matches/{fixture_id}/predict`
- POST `/api/import/csv`
- GET `/api/candidates/today`
- GET `/api/coupons/candidates?min_odds=1.2&max_odds=2.5`

## Important limitations
No live data feed is included. Import authorized data through CSV or connect a provider.
The Poisson implementation is a baseline, not a calibrated production model.
CSV probabilities are accepted as supplied and are not independently verified.
Coupon combination probability currently assumes independence between fixtures; dependency-aware joint modelling is not yet implemented.

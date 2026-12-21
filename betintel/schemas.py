from pydantic import BaseModel, Field
from typing import Optional

class FixtureIn(BaseModel):
    id: str
    home_team: str
    away_team: str
    league: str
    kickoff: str
    status: str = "scheduled"
    source: Optional[str] = None

class TeamRatesIn(BaseModel):
    league: str
    attack_rate: float = Field(gt=0, le=4)
    defence_rate: float = Field(gt=0, le=4)
    sample_size: int = Field(ge=0)
    source: Optional[str] = None

class PredictionIn(BaseModel):
    home_advantage: float = Field(default=1.08, ge=0.8, le=1.3)
    league_home_goals: float = Field(default=1.45, gt=0, le=4)
    league_away_goals: float = Field(default=1.15, gt=0, le=4)
    max_goals: int = Field(default=8, ge=5, le=12)

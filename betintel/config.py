APP_NAME = "BETINTEL"
VERSION = "1.1.0"
TIMEZONE = "Asia/Baghdad"
COUPON_CONFIG = {
    "odds_mode": "custom",
    "minimum_total_odds": 1.20,
    "maximum_total_odds": 2.50,
    "max_legs": None,
    "leg_policy": "unlimited",
    "risk_profile": "balanced",
    "data_policy": "balanced",
    "match_scope": "today",
    "timezone": TIMEZONE,
    "simulation_iterations": 500_000,
    "quality_eligibility": ["High", "Medium"]
}

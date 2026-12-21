from itertools import combinations

def build_coupon_candidates(rows, min_odds=1.2, max_odds=2.5, budget=50000, top_k=20):
    eligible = [dict(r) for r in rows if r.get("quality") in ("High", "Medium")
                and r.get("probability") is not None and 0 < r["probability"] < 1
                and r.get("odds", 0) > 1]
    eligible.sort(key=lambda r: (r["probability"] * r["odds"] - 1), reverse=True)
    results, seen, explored = [], set(), 0
    # The depth cap is a computation safeguard, not the product's user-facing leg limit.
    depth_limit = min(len(eligible), 20)
    for depth in range(1, depth_limit + 1):
        if explored >= budget:
            break
        for combo in combinations(eligible, depth):
            explored += 1
            if explored > budget:
                break
            fixture_ids = [x["fixture_id"] for x in combo]
            if len(set(fixture_ids)) != len(fixture_ids):
                continue
            odds = 1.0
            p = 1.0
            for x in combo:
                odds *= x["odds"]
                p *= x["probability"]  # Independence approximation; not validated joint probability.
            if min_odds <= odds <= max_odds:
                key = tuple(sorted((x["fixture_id"], x["market"], x["selection"]) for x in combo))
                if key not in seen:
                    seen.add(key)
                    results.append({
                        "legs": list(combo), "total_odds": odds, "legs_count": len(combo),
                        "independent_probability": p, "independent_ev": p * odds - 1,
                        "probability_method": "independence_approximation"
                    })
    results.sort(key=lambda x: (x["independent_ev"], x["independent_probability"]), reverse=True)
    return results[:top_k]

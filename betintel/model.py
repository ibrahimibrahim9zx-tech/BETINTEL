import math

def poisson_pmf(k: int, lam: float) -> float:
    return math.exp(-lam) * (lam ** k) / math.factorial(k)

def build_score_matrix(home_lambda: float, away_lambda: float, max_goals: int = 8):
    hp = [poisson_pmf(i, home_lambda) for i in range(max_goals + 1)]
    ap = [poisson_pmf(i, away_lambda) for i in range(max_goals + 1)]
    matrix = [[hp[i] * ap[j] for j in range(max_goals + 1)] for i in range(max_goals + 1)]
    total = sum(map(sum, matrix))
    return [[v / total for v in row] for row in matrix]

def derive_markets(matrix):
    n = len(matrix) - 1
    p_home = sum(matrix[i][j] for i in range(n+1) for j in range(n+1) if i > j)
    p_draw = sum(matrix[i][j] for i in range(n+1) for j in range(n+1) if i == j)
    p_away = sum(matrix[i][j] for i in range(n+1) for j in range(n+1) if i < j)
    p_o15 = sum(matrix[i][j] for i in range(n+1) for j in range(n+1) if i+j >= 2)
    p_o25 = sum(matrix[i][j] for i in range(n+1) for j in range(n+1) if i+j >= 3)
    p_u35 = sum(matrix[i][j] for i in range(n+1) for j in range(n+1) if i+j <= 3)
    p_btts = sum(matrix[i][j] for i in range(1,n+1) for j in range(1,n+1))
    p_hs = sum(matrix[i][j] for i in range(1,n+1) for j in range(n+1))
    p_as = sum(matrix[i][j] for i in range(n+1) for j in range(1,n+1))
    return {
        "1X2": {"home": p_home, "draw": p_draw, "away": p_away},
        "total_goals": {"over_1_5": p_o15, "over_2_5": p_o25, "under_3_5": p_u35},
        "btts": {"yes": p_btts, "no": 1-p_btts},
        "team_to_score": {"home_over_0_5": p_hs, "away_over_0_5": p_as}
    }

def estimate_lambdas(home_rates, away_rates, home_advantage=1.08,
                     league_home_goals=1.45, league_away_goals=1.15):
    hl = league_home_goals * home_rates["attack_rate"] * away_rates["defence_rate"] * home_advantage
    al = league_away_goals * away_rates["attack_rate"] * home_rates["defence_rate"]
    return max(.05, min(4.5, hl)), max(.05, min(4.5, al))

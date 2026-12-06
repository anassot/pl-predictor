"""Poisson / Dixon-Coles model for the Premier League only.

1. Season quality: each team's attack/defence relative to the league average, with exponential
   time decay (recent matches count more) and shrinkage towards the average.
2. Form: the same ratings computed from the last 5 league matches only.
3. Final rating = (1 - w) * season + w * form, with w up to FORM_WEIGHT.
4. Expected goals (xG) feed two Poisson distributions; the score matrix gives home/draw/away probabilities.
"""

from dataclasses import dataclass
from math import exp, factorial, sqrt

MAX_GOALS = 10
HALF_LIFE_DAYS = 60.0
SHRINK_SEASON = 4.0  
SHRINK_FORM = 3.0  
FORM_GAMES = 5
FORM_WEIGHT = 0.30  
DIXON_COLES_RHO = -0.10


def decay_weight(match_date, now, half_life=HALF_LIFE_DAYS):
    age_days = max((now - match_date).total_seconds() / 86400.0, 0.0)
    return 0.5 ** (age_days / half_life)


def league_stats(matches):
    """Average goals per team per match, and home advantage."""
    if not matches:
        return {"avg_goals": 1.4, "home_adv": 1.25, "n": 0}
    home = sum(m.home_goals for m in matches)
    away = sum(m.away_goals for m in matches)
    n = len(matches)
    avg_goals = (home + away) / (2.0 * n)
    home_adv = (home / n) / max(away / n, 0.1)
    return {"avg_goals": max(avg_goals, 0.5), "home_adv": min(max(home_adv, 1.0), 1.6), "n": n}


def team_games(matches, team_id):
    """[(date, goals for, goals against)], most recent match first."""
    rows = []
    for m in matches:
        if m.home_id == team_id:
            rows.append((m.date, m.home_goals, m.away_goals))
        elif m.away_id == team_id:
            rows.append((m.date, m.away_goals, m.home_goals))
    rows.sort(key=lambda r: r[0], reverse=True)
    return rows


def _rates(rows, weights, avg_goals, shrink):
    n = sum(weights)
    sf = sum(w * r[1] for w, r in zip(weights, rows))
    sa = sum(w * r[2] for w, r in zip(weights, rows))
    att = ((sf + shrink * avg_goals) / (n + shrink)) / avg_goals
    deff = ((sa + shrink * avg_goals) / (n + shrink)) / avg_goals
    return att, deff, n


@dataclass
class TeamRating:
    team_id: int
    name: str
    att: float  
    deff: float  
    att_season: float
    def_season: float
    att_form: float
    def_form: float
    n_season: float
    n_form: int
    w_form: float


def build_rating(team, matches, avg_goals, now):
    rows = team_games(matches, team["id"])
    att_s, def_s, n_s = _rates(rows, [decay_weight(r[0], now) for r in rows], avg_goals, SHRINK_SEASON)
    last = rows[:FORM_GAMES]
    att_f, def_f, _ = _rates(last, [1.0] * len(last), avg_goals, SHRINK_FORM)
    w = FORM_WEIGHT * len(last) / FORM_GAMES
    return TeamRating(
        team_id=team["id"],
        name=team["name"],
        att=(1 - w) * att_s + w * att_f,
        deff=(1 - w) * def_s + w * def_f,
        att_season=att_s,
        def_season=def_s,
        att_form=att_f,
        def_form=def_f,
        n_season=n_s,
        n_form=len(last),
        w_form=w,
    )


def _poisson(k, lam):
    return exp(-lam) * lam**k / factorial(k)


def _tau(i, j, lam, mu, rho):
    if i == 0 and j == 0:
        return 1.0 - lam * mu * rho
    if i == 0 and j == 1:
        return 1.0 + lam * rho
    if i == 1 and j == 0:
        return 1.0 + mu * rho
    if i == 1 and j == 1:
        return 1.0 - rho
    return 1.0


def expected_goals(home, away, avg_goals, home_adv):
    ha = sqrt(home_adv)
    clamp = lambda x: min(max(x, 0.15), 4.5)  
    return clamp(avg_goals * home.att * away.deff * ha), clamp(avg_goals * away.att * home.deff / ha)


def score_matrix(xg_home, xg_away, rho=DIXON_COLES_RHO):
    grid, total = [], 0.0
    for i in range(MAX_GOALS + 1):
        row = []
        for j in range(MAX_GOALS + 1):
            p = _poisson(i, xg_home) * _poisson(j, xg_away) * _tau(i, j, xg_home, xg_away, rho)
            row.append(p)
            total += p
        grid.append(row)
    return [[p / total for p in row] for row in grid]


def predict(home, away, avg_goals, home_adv):
    xg_h, xg_a = expected_goals(home, away, avg_goals, home_adv)
    grid = score_matrix(xg_h, xg_a)
    p_home = p_draw = p_away = over25 = btts = 0.0

    for i, row in enumerate(grid):
        for j, p in enumerate(row):
            if i > j:
                p_home += p
            elif i == j:
                p_draw += p
            else:
                p_away += p
            if i + j > 2:
                over25 += p
            if i > 0 and j > 0:
                btts += p
            
    return {
        "xg_home": xg_h,
        "xg_away": xg_a,
        "p_home": p_home,
        "p_draw": p_draw,
        "p_away": p_away,
        "over25": over25,
        "btts": btts,
    }

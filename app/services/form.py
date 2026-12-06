"""Form (last 5 Premier League games) and automatically generated insights in English."""

FORM_GAMES = 5


def _rows(matches, team_id):
    rows = []
    for m in matches:
        if m.home_id == team_id:
            gf, ga, venue, opp = m.home_goals, m.away_goals, "H", m.away_name
        elif m.away_id == team_id:
            gf, ga, venue, opp = m.away_goals, m.home_goals, "A", m.home_name
        else:
            continue
        res = "W" if gf > ga else "D" if gf == ga else "L"
        rows.append({"date": m.date, "gf": gf, "ga": ga, "venue": venue, "opponent": opp, "result": res})
    rows.sort(key=lambda r: r["date"], reverse=True)
    return rows


def _summary(rows):
    n = len(rows)
    if n == 0:
        return {"n": 0}
    w = sum(r["result"] == "W" for r in rows)
    d = sum(r["result"] == "D" for r in rows)
    gf, ga = sum(r["gf"] for r in rows), sum(r["ga"] for r in rows)
    return {
        "n": n,
        "w": w,
        "d": d,
        "l": n - w - d,
        "points": 3 * w + d,
        "ppg": (3 * w + d) / n,
        "gf": gf,
        "ga": ga,
        "clean_sheets": sum(r["ga"] == 0 for r in rows),
        "failed_to_score": sum(r["gf"] == 0 for r in rows),
        "over25": sum(r["gf"] + r["ga"] > 2 for r in rows),
        "btts": sum(r["gf"] > 0 and r["ga"] > 0 for r in rows),
    }


def _streak(rows):
    if not rows:
        return None, 0
    first, count = rows[0]["result"], 0
    for r in rows:
        if r["result"] != first:
            break
        count += 1
    return first, count


def team_form(matches, team_id, n=FORM_GAMES):
    rows = _rows(matches, team_id)
    last = rows[:n]
    kind, length = _streak(rows)
    return {
        "last": last,
        "string": [r["result"] for r in last],
        "form": _summary(last),
        "season": _summary(rows),
        "streak": {"type": kind, "length": length},
    }


def _pct(p):
    return f"{p * 100:.0f}%"


def ordinal(pos):
    if not pos:
        return "–"
    suffix = "th" if 10 <= pos % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(pos % 10, "th")
    return f"{pos}{suffix}"


def _form_sentence(name, f):
    s = f["form"]
    if s["n"] == 0:
        return f"No matches available for {name}'s form."
    verdict = (
        "excellent form" if s["ppg"] >= 2.4 else
        "good form" if s["ppg"] >= 1.8 else
        "average form" if s["ppg"] >= 1.2 else
        "poor form"
    )
    text = f"{name}: {verdict} ({s['w']}W-{s['d']}D-{s['l']}L in the last {s['n']}, goals {s['gf']}-{s['ga']})."
    st = f["streak"]
    if st["length"] >= 3:
        label = {"W": "winning", "D": "drawing", "L": "losing"}[st["type"]]
        text += f" Current {label} streak: {st['length']}."
    if s["clean_sheets"] >= 2:
        text += f" Clean sheets in {s['clean_sheets']}/{s['n']}."
    if s["failed_to_score"] >= 2:
        text += f" Failed to score in {s['failed_to_score']}/{s['n']}."
    return text


def _trend_sentence(name, f):
    form, season = f["form"], f["season"]
    if season["n"] < 8 or form["n"] < FORM_GAMES:
        return None
    diff = form["ppg"] - season["ppg"]
    if diff >= 0.5:
        return f"{name}: trending up, {form['ppg']:.2f} points per game in the last {form['n']} vs {season['ppg']:.2f} over the season."
    if diff <= -0.5:
        return f"{name}: trending down, {form['ppg']:.2f} points per game in the last {form['n']} vs {season['ppg']:.2f} over the season."
    return None


def _head_to_head(matches, home, away):
    games = [
        m for m in matches
        if {m.home_id, m.away_id} == {home["id"], away["id"]}
    ]
    games.sort(key=lambda m: m.date)
    return [f"{m.home_name} {m.home_goals}-{m.away_goals} {m.away_name}" for m in games]


def build_insights(home, away, rh, ra, form_h, form_a, pred, matches):
    out = []
    ph, pd, pa = pred["p_home"], pred["p_draw"], pred["p_away"]
    fav, fav_p = (home, ph) if ph >= pa else (away, pa)
    diff = abs(ph - pa)
    if diff < 0.08:
        out.append(f"Evenly matched: {home['name']} {_pct(ph)}, draw {_pct(pd)}, {away['name']} {_pct(pa)}.")
    elif diff < 0.25:
        out.append(f"Slight favourite: {fav['name']}, with a {_pct(fav_p)} chance of winning.")
    else:
        out.append(f"Clear favourite: {fav['name']}, with a {_pct(fav_p)} chance of winning.")

    out.append(
        f"League table: {home['name']} {ordinal(home['position'])} ({home['points']} pts), "
        f"{away['name']} {ordinal(away['position'])} ({away['points']} pts). "
        f"{home['name']} play at home, which is factored into the model."
    )
    out.append(_form_sentence(home["name"], form_h))
    out.append(_form_sentence(away["name"], form_a))
    for team, f in ((home, form_h), (away, form_a)):
        t = _trend_sentence(team["name"], f)
        if t:
            out.append(t)

    total = pred["xg_home"] + pred["xg_away"]
    if pred["over25"] >= 0.58:
        out.append(f"Goals expected: Over 2.5 at {_pct(pred['over25'])} (expected goals {total:.2f}).")
    elif pred["over25"] <= 0.42:
        out.append(f"Tight game: Over 2.5 only {_pct(pred['over25'])} (expected goals {total:.2f}).")
    else:
        out.append(f"Over 2.5 at {_pct(pred['over25'])}, both teams to score at {_pct(pred['btts'])}.")

    h2h = _head_to_head(matches, home, away)
    if h2h:
        out.append("This season's meetings: " + ", ".join(h2h) + ".")

    for r in (rh, ra):
        if r.n_form < FORM_GAMES:
            out.append(f"{r.name}: fewer than {FORM_GAMES} games in the sample, so the estimate is less certain.")
    return out

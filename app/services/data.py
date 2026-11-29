from datetime import datetime

from .types import Match


class TeamNotFound(Exception):
    pass


def parse_matches(raw, competition="PL"):
    """Converts the API response into a list of Match objects (finished matches with a score only)."""
    out = []
    for m in raw.get("matches", []):
        ft = (m.get("score") or {}).get("fullTime") or {}
        hg, ag = ft.get("home"), ft.get("away")
        home, away = m.get("homeTeam") or {}, m.get("awayTeam") or {}
        if hg is None or ag is None or not m.get("utcDate") or home.get("id") is None or away.get("id") is None:
            continue
        out.append(
            Match(
                date=datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00")),
                home_id=home["id"],
                away_id=away["id"],
                home_goals=int(hg),
                away_goals=int(ag),
                competition=competition,
                home_name=home.get("shortName") or home.get("name") or "",
                away_name=away.get("shortName") or away.get("name") or "",
            )
        )
    return out


def parse_standings(raw):
    tables = raw.get("standings", [])
    table = next((s for s in tables if s.get("type") == "TOTAL"), tables[0] if tables else None)
    teams = []
    for row in (table or {}).get("table", []):
        t = row.get("team") or {}
        if t.get("id") is None:
            continue
        teams.append(
            {
                "id": t["id"],
                "name": t.get("shortName") or t.get("name"),
                "crest": t.get("crest"),
                "position": row.get("position"),
                "points": row.get("points"),
                "played": row.get("playedGames"),
                "goal_diff": row.get("goalDifference"),
            }
        )
    return teams


class DataService:
    """Loads and caches Premier League data."""

    def __init__(self, client, cache, competition="PL", matches_ttl=3600, standings_ttl=21600):
        self.client = client
        self.cache = cache
        self.competition = competition
        self.matches_ttl = matches_ttl
        self.standings_ttl = standings_ttl

    def _cached(self, key, ttl, loader):
        value = self.cache.get(key)
        if value is None:
            value = loader()
            self.cache.set(key, value, timeout=ttl)
        return value

    def standings(self):
        return self._cached(
            f"standings:{self.competition}",
            self.standings_ttl,
            lambda: parse_standings(self.client.standings(self.competition)),
        )

    def matches(self):
        return self._cached(
            f"matches:{self.competition}",
            self.matches_ttl,
            lambda: parse_matches(self.client.finished_matches(self.competition), self.competition),
        )

    def get_team(self, team_id):
        for team in self.standings():
            if team["id"] == team_id:
                return team
        raise TeamNotFound(team_id)

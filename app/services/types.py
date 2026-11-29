from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    """A finished match (normalised from the API response)."""

    date: object  # datetime (timezone-aware)
    home_id: int
    away_id: int
    home_goals: int
    away_goals: int
    competition: str
    home_name: str = ""
    away_name: str = ""

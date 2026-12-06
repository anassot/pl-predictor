from datetime import datetime, timezone

from . import form as form_mod
from . import model


class Simulator:
    def __init__(self, data_service, now=None):
        self.ds = data_service
        self._now = now

    def now(self):
        return self._now or datetime.now(timezone.utc)

    def simulate(self, home_id, away_id):
        if home_id == away_id:
            raise ValueError("Choose two different teams.")
        now = self.now()
        home, away = self.ds.get_team(home_id), self.ds.get_team(away_id)
        matches = self.ds.matches()
        stats = model.league_stats(matches)

        rh = model.build_rating(home, matches, stats["avg_goals"], now)
        ra = model.build_rating(away, matches, stats["avg_goals"], now)
        pred = model.predict(rh, ra, stats["avg_goals"], stats["home_adv"])

        form_h = form_mod.team_form(matches, home_id)
        form_a = form_mod.team_form(matches, away_id)
        return {
            "home": home,
            "away": away,
            "prediction": pred,
            "ratings": {"home": rh, "away": ra},
            "form": {"home": form_h, "away": form_a},
            "league": stats,
            "insights": form_mod.build_insights(home, away, rh, ra, form_h, form_a, pred, matches),
        }

    @staticmethod
    def to_json(r):
        p = r["prediction"]

        def rating(x):
            return {
                "attack": round(x.att, 3),
                "defence": round(x.deff, 3),
                "attack_season": round(x.att_season, 3),
                "defence_season": round(x.def_season, 3),
                "attack_form": round(x.att_form, 3),
                "defence_form": round(x.def_form, 3),
                "form_weight": round(x.w_form, 3),
            }

        return {
            "home": {"id": r["home"]["id"], "name": r["home"]["name"]},
            "away": {"id": r["away"]["id"], "name": r["away"]["name"]},
            "probabilities": {
                "home_win": round(p["p_home"], 4),
                "draw": round(p["p_draw"], 4),
                "away_win": round(p["p_away"], 4),
            },
            "expected_goals": {"home": round(p["xg_home"], 2), "away": round(p["xg_away"], 2)},
            "over_2_5": round(p["over25"], 4),
            "btts": round(p["btts"], 4),
            "ratings": {"home": rating(r["ratings"]["home"]), "away": rating(r["ratings"]["away"])},
            "insights": r["insights"],
        }

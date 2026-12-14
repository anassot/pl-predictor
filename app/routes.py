from flask import Blueprint, current_app, jsonify, render_template, request

from .services.data import TeamNotFound
from .services.football_api import FootballAPIError

bp = Blueprint("main", __name__)


def _ds():
    return current_app.extensions["data_service"]


def _sim():
    return current_app.extensions["simulator"]


def _ids():
    try:
        return int(request.args.get("home", "")), int(request.args.get("away", ""))
    except ValueError:
        return None, None


def _index_context(**extra):
    teams = _ds().standings()
    return {
        "teams_by_name": sorted(teams, key=lambda t: t["name"]),
        "teams_by_position": sorted(teams, key=lambda t: t["position"] or 99),
        **extra,
    }


@bp.get("/")
def index():
    return render_template(
        "index.html",
        **_index_context(sel_home=request.args.get("home", type=int), sel_away=request.args.get("away", type=int)),
    )


@bp.get("/predict")
def predict():
    home_id, away_id = _ids()
    if home_id is None or home_id == away_id:
        msg = "Choose two different teams." if home_id is not None else "Choose both teams."
        return render_template("index.html", **_index_context(sel_home=home_id, sel_away=away_id, error=msg)), 400
    return render_template("result.html", r=_sim().simulate(home_id, away_id))


@bp.get("/api/predict")
def api_predict():
    home_id, away_id = _ids()
    if home_id is None or home_id == away_id:
        return jsonify(error="Provide two different integer ids: ?home=<id>&away=<id>"), 400
    try:
        result = _sim().simulate(home_id, away_id)
    except TeamNotFound:
        return jsonify(error="Unknown team"), 404
    except FootballAPIError as exc:
        return jsonify(error=exc.message), exc.status
    return jsonify(_sim().to_json(result))

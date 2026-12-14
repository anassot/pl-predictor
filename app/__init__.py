from flask import Flask, render_template

from .config import COMPETITION, Config
from .extensions import cache
from .routes import bp
from .services.data import DataService, TeamNotFound
from .services.football_api import FootballAPIError, FootballDataClient
from .services.form import ordinal
from .services.simulator import Simulator


def create_app(config_object=Config, data_service=None):
    app = Flask(__name__)
    app.config.from_object(config_object)
    cache.init_app(app)
    app.add_template_filter(ordinal)  # {{ 3|ordinal }} -> 3rd

    if data_service is None:
        client = FootballDataClient(app.config["FOOTBALL_DATA_API_KEY"], app.config["API_BASE"])
        # The `cache` object works inside requests (request context)
        data_service = DataService(
            client,
            cache,
            COMPETITION,
            matches_ttl=app.config["MATCHES_TTL"],
            standings_ttl=app.config["STANDINGS_TTL"],
        )
    app.extensions["data_service"] = data_service
    app.extensions["simulator"] = Simulator(data_service)
    app.register_blueprint(bp)

    @app.errorhandler(FootballAPIError)
    def api_error(err):
        return render_template("error.html", title="API problem", message=err.message), err.status

    @app.errorhandler(TeamNotFound)
    def team_missing(_err):
        return render_template("error.html", title="Unknown team", message="That team was not found."), 404

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("error.html", title="Page not found", message="That page does not exist."), 404

    return app

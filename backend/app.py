import logging

from flask import Flask, jsonify
from werkzeug.exceptions import RequestEntityTooLarge

from .config import settings
from .routes.api import api
from .services.artifact_loader import ArtifactBundle
from .services.team_repository import TeamRepository


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(settings())
    if config:
        app.config.update(config)
    try:
        app.extensions["teams"] = TeamRepository(app.config["DATASET_PATH"])
    except Exception as exc:
        logging.getLogger(__name__).warning("Dataset unavailable: %s", exc)
        app.extensions["teams"] = None
    app.extensions["artifacts"] = ArtifactBundle(app.config["MODEL_PATH"], app.config["IMPUTER_PATH"], app.config["MODEL_METADATA_PATH"])
    app.register_blueprint(api)

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        return jsonify(error={"code": "REQUEST_TOO_LARGE", "message": "Request is too large."}), 413

    return app


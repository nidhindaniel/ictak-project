from uuid import uuid4

from flask import Blueprint, current_app, jsonify, request

from ..services.prediction_service import predict

api = Blueprint("api", __name__, url_prefix="/api")


def error(code, message, status):
    return jsonify(error={"code": code, "message": message}), status


@api.get("/health")
def health():
    dataset = current_app.extensions.get("teams") is not None
    bundle = current_app.extensions["artifacts"]
    model = bundle.probability_ready
    class_ready = bundle.ready
    status = "ready" if dataset and model else "partial" if dataset and class_ready else "degraded"
    return jsonify(dataset_ready=dataset, model_ready=model, class_prediction_ready=class_ready, status=status), 200 if dataset and model else 503


@api.get("/leagues")
def leagues():
    repository = current_app.extensions.get("teams")
    if repository is None:
        return error("DATA_NOT_READY", "Team data is unavailable.", 503)
    return jsonify(leagues=repository.leagues())


@api.get("/teams")
def teams():
    repository = current_app.extensions.get("teams")
    if repository is None:
        return error("DATA_NOT_READY", "Team data is unavailable.", 503)
    league = request.args.get("league")
    try:
        return jsonify(league=league, teams=repository.teams(league))
    except ValueError:
        return error("INVALID_LEAGUE", "Choose a league from the list.", 400)


@api.post("/predict")
def prediction():
    if not request.is_json:
        return error("UNSUPPORTED_MEDIA_TYPE", "Send a JSON request.", 415)
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or set(body) != {"league", "home_team", "away_team"} or any(not isinstance(body[key], str) or not body[key] for key in ("league", "home_team", "away_team")):
        return error("INVALID_REQUEST", "Provide a league, home team and away team.", 400)
    repository = current_app.extensions.get("teams")
    if repository is None:
        return error("DATA_NOT_READY", "Team data is unavailable.", 503)
    try:
        repository.matchup(body["league"], body["home_team"], body["away_team"])
    except ValueError:
        return error("INVALID_MATCHUP", "Choose two different teams from the selected league.", 400)
    bundle = current_app.extensions["artifacts"]
    if not bundle.ready:
        return error("MODEL_NOT_READY", "Prediction is unavailable while the trained model is being prepared.", 503)
    try:
        return jsonify(predict(repository, bundle, body["league"], body["home_team"], body["away_team"]))
    except Exception:
        request_id = uuid4().hex[:12]
        current_app.logger.exception("Prediction failed; request_id=%s", request_id)
        return jsonify(error={"code": "INFERENCE_ERROR", "message": "Prediction failed. Please try again later.", "request_id": request_id}), 500


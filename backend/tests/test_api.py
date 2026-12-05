from backend.app import create_app
from backend.config import ROOT


def client():
    return create_app({"TESTING": True}).test_client()


def test_browsing_and_readiness():
    browser = client()
    health = browser.get("/api/health")
    assert health.status_code == 503
    assert health.json["dataset_ready"] is True
    assert health.json["model_ready"] is False
    assert health.json["class_prediction_ready"] is True
    leagues = browser.get("/api/leagues")
    assert leagues.status_code == 200
    assert len(leagues.json["leagues"]) == 8
    teams = browser.get("/api/teams?league=Premier%20League")
    assert len(teams.json["teams"]) == 20
    assert {team["name"] for team in teams.json["teams"]} >= {"Arsenal", "Manchester City"}


def test_prediction_validation_and_class_only_result():
    browser = client()
    url = "/api/predict"
    assert browser.post(url, data="{}", content_type="text/plain").status_code == 415
    assert browser.post(url, data="{", content_type="application/json").status_code == 400
    assert browser.post(url, json={"league": "Premier League"}).status_code == 400
    good = {"league": "Premier League", "home_team": "Arsenal", "away_team": "Manchester City"}
    assert browser.post(url, json={**good, "away_team": "Arsenal"}).json["error"]["code"] == "INVALID_MATCHUP"
    assert browser.post(url, json={**good, "away_team": "Real Madrid"}).status_code == 400
    assert browser.post(url, json={**good, "away_team": "Unknown"}).status_code == 400
    response = browser.post(url, json=good)
    assert response.status_code == 200
    assert response.json["predicted_outcome"] in ("home_win", "draw", "away_win")
    assert response.json["probabilities"] is None
    assert response.json["probability_status"] == "unavailable"
    assert response.json["team_stats"]["home"]["Elo"] == 2039.8


def test_dataset_missing():
    browser = create_app({"TESTING": True, "DATASET_PATH": ROOT / "missing.csv"}).test_client()
    assert browser.get("/api/leagues").status_code == 503


import numpy as np
import pytest

from backend.config import ROOT
from backend.services.prediction_service import predict
from backend.services.team_repository import TeamRepository


class SpyImputer:
    feature_names_in_ = np.array([
        "HomeElo", "AwayElo", "Form3Home", "Form5Home", "Form3Away", "Form5Away",
        "ProbHome", "ProbDraw", "ProbAway", "HandiSize", "HomeShots_Avg5",
        "HomeTarget_Avg5", "HomeCorners_Avg5", "HomeYellow_Avg5", "AwayShots_Avg5",
        "AwayTarget_Avg5", "AwayCorners_Avg5", "AwayYellow_Avg5", "HTHome_Avg5", "HTAway_Avg5",
    ])

    def __init__(self):
        self.calls = 0

    def transform(self, raw):
        self.calls += 1
        assert list(raw.columns) == list(self.feature_names_in_)
        return np.concatenate([raw.to_numpy(), np.zeros((1, 6))], axis=1)


class SpyScaler:
    n_features_in_ = 26

    def __init__(self):
        self.calls = 0

    def transform(self, imputed):
        self.calls += 1
        assert imputed.shape == (1, 26)
        return imputed / 10


class SpyModel:
    classes_ = np.array([2, 0, 1])
    n_features_in_ = 26

    def __init__(self, probabilities=None):
        self.probabilities = probabilities if probabilities is not None else [[0.2, 0.7, 0.1]]
        self.predictions = 0
        self.proba_calls = 0

    def predict(self, scaled):
        self.predictions += 1
        assert scaled.shape == (1, 26)
        return np.array([2])

    def predict_proba(self, scaled):
        self.proba_calls += 1
        assert scaled.shape == (1, 26)
        return np.array(self.probabilities)


def bundle(probabilities=None):
    holder = type("Bundle", (), {})()
    holder.imputer = SpyImputer()
    holder.scaler = SpyScaler()
    holder.model = SpyModel(probabilities)
    holder.mapping = {0: "home_win", 1: "draw", 2: "away_win"}
    holder.probability_ready = True
    return holder


def test_probability_alignment_and_disagreement():
    repo = TeamRepository(ROOT / "All_Leagues_Div1_2026.csv")
    artifacts = bundle()
    result = predict(repo, artifacts, "Premier League", "Arsenal", "Manchester City")
    assert result["predicted_outcome"] == "away_win"
    assert result["probabilities"] == {"home_win": 0.7, "draw": 0.1, "away_win": 0.2}
    assert result["prediction_probability_disagreement"] is True
    assert result["team_stats"]["home"]["Elo"] == 2039.8
    assert artifacts.imputer.calls == artifacts.scaler.calls == artifacts.model.predictions == artifacts.model.proba_calls == 1


@pytest.mark.parametrize("bad", [[[0.2, 0.3, 0.3]], [[0.2, 0.3, float("nan")]], [[-0.1, 0.4, 0.7]]])
def test_invalid_probabilities(bad):
    repo = TeamRepository(ROOT / "All_Leagues_Div1_2026.csv")
    with pytest.raises(RuntimeError, match="Invalid model probabilities"):
        predict(repo, bundle(bad), "Premier League", "Arsenal", "Manchester City")


def test_class_only_prediction():
    repo = TeamRepository(ROOT / "All_Leagues_Div1_2026.csv")
    artifacts = bundle()
    artifacts.probability_ready = False
    result = predict(repo, artifacts, "Premier League", "Arsenal", "Manchester City")
    assert result["predicted_outcome"] == "away_win"
    assert result["probabilities"] is None
    assert result["probability_status"] == "unavailable"
    assert artifacts.model.proba_calls == 0


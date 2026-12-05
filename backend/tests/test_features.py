import math

import pytest

from backend.config import ROOT
from backend.services.feature_engineering import FEATURE_COLUMNS, build_raw_features
from backend.services.team_repository import TeamRepository


@pytest.fixture
def teams():
    return TeamRepository(ROOT / "All_Leagues_Div1_2026.csv").frame


def test_arsenal_city_numeric_regression(teams):
    raw = build_raw_features("Arsenal", "Manchester City", teams)
    assert raw.shape == (1, 20)
    assert list(raw.columns) == FEATURE_COLUMNS
    row = raw.iloc[0]
    assert [row[key] for key in ["HomeElo", "AwayElo", "Form3Home", "Form5Home", "Form3Away", "Form5Away"]] == [2039.8, 1997.45, 4, 10, 5, 6]
    assert row.ProbHome == pytest.approx(0.5031634924, abs=1e-8)
    assert row.ProbDraw == pytest.approx(0.2756087565, abs=1e-8)
    assert row.ProbAway == pytest.approx(0.2712277510, abs=1e-8)
    assert row.HandiSize == -0.5
    assert row.ProbHome + row.ProbDraw + row.ProbAway == pytest.approx(1.05)
    assert [row[key] for key in ["HomeShots_Avg5", "HomeTarget_Avg5", "HomeCorners_Avg5", "HomeYellow_Avg5", "AwayShots_Avg5", "AwayTarget_Avg5", "AwayCorners_Avg5", "AwayYellow_Avg5", "HTHome_Avg5", "HTAway_Avg5"]] == [17, 7.4, 7.2, 1.6, 16.2, 7, 6.4, 2, 1, 0.6]


def test_reverse_recomputes(teams):
    forward = build_raw_features("Arsenal", "Manchester City", teams).iloc[0]
    reverse = build_raw_features("Manchester City", "Arsenal", teams).iloc[0]
    assert reverse.HomeElo == forward.AwayElo
    assert reverse.AwayElo == forward.HomeElo
    assert reverse.ProbHome != forward.ProbAway
    assert reverse.HandiSize * 4 == math.floor(reverse.HandiSize * 4)


def test_invalid_matchup(teams):
    for home, away in [("Arsenal", "Arsenal"), ("Arsenal", "Unknown"), ("Arsenal", "Real Madrid")]:
        with pytest.raises(ValueError):
            build_raw_features(home, away, teams)


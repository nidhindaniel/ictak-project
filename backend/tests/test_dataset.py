import pandas as pd
import pytest

from backend.config import ROOT
from backend.services.team_repository import TeamRepository


def test_actual_snapshot():
    repo = TeamRepository(ROOT / "All_Leagues_Div1_2026.csv")
    assert len(repo.frame) == 145
    assert len(repo.leagues()) == 8
    assert dict((item["name"], item["team_count"]) for item in repo.leagues())["Premier League"] == 20
    assert repo.frame.index.is_unique


@pytest.mark.parametrize("change", ["missing", "duplicate", "bad_numeric"])
def test_invalid_dataset(tmp_path, change):
    frame = pd.read_csv(ROOT / "All_Leagues_Div1_2026.csv")
    if change == "missing":
        frame = frame.drop(columns="Elo")
    elif change == "duplicate":
        frame.loc[1, "Team"] = frame.loc[0, "Team"]
    else:
        frame["Elo"] = frame["Elo"].astype(object)
        frame.loc[0, "Elo"] = "invalid"
    path = tmp_path / "teams.csv"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        TeamRepository(path)


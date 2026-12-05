import numpy as np
import pandas as pd

METRICS = ["Elo", "Form3", "Form5", "Shots_Avg5", "Target_Avg5", "Corners_Avg5", "Yellow_Avg5", "HT_Avg5"]
COLUMNS = ["Team", "League", *METRICS]


class TeamRepository:
    def __init__(self, path):
        frame = pd.read_csv(path)
        missing = set(COLUMNS) - set(frame.columns)
        if missing:
            raise ValueError(f"Missing dataset columns: {', '.join(sorted(missing))}")
        if frame.empty:
            raise ValueError("Dataset is empty")
        for column in ("Team", "League"):
            if frame[column].isna().any() or not frame[column].map(lambda value: isinstance(value, str) and value.strip() == value and bool(value)).all():
                raise ValueError(f"Invalid {column} values")
        if frame.Team.duplicated().any():
            raise ValueError("Duplicate team names")
        for column in METRICS:
            frame[column] = pd.to_numeric(frame[column], errors="raise")
        if not np.isfinite(frame[METRICS].to_numpy(dtype=float)).all():
            raise ValueError("Non-finite metrics")
        self.frame = frame.set_index("Team", drop=False)

    def leagues(self):
        return [{"name": name, "team_count": int(count)} for name, count in sorted(self.frame.groupby("League").size().items())]

    def teams(self, league):
        if league not in set(self.frame.League):
            raise ValueError("Unknown league")
        return [{"name": name} for name in sorted(self.frame.loc[self.frame.League == league, "Team"])]

    def matchup(self, league, home, away):
        if league not in set(self.frame.League) or home == away or home not in self.frame.index or away not in self.frame.index:
            raise ValueError("Invalid matchup")
        if self.frame.loc[home, "League"] != league or self.frame.loc[away, "League"] != league:
            raise ValueError("Invalid matchup")

    def stats(self, name):
        return {column: float(self.frame.loc[name, column]) for column in METRICS}


import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "HomeElo", "AwayElo", "Form3Home", "Form5Home", "Form3Away", "Form5Away",
    "ProbHome", "ProbDraw", "ProbAway", "HandiSize", "HomeShots_Avg5",
    "HomeTarget_Avg5", "HomeCorners_Avg5", "HomeYellow_Avg5", "AwayShots_Avg5",
    "AwayTarget_Avg5", "AwayCorners_Avg5", "AwayYellow_Avg5", "HTHome_Avg5", "HTAway_Avg5",
]


def build_raw_features(home_team, away_team, teams):
    if not isinstance(home_team, str) or not isinstance(away_team, str):
        raise ValueError("Team names must be strings.")
    if home_team == away_team:
        raise ValueError("Home and away teams must be different.")
    if home_team not in teams.index or away_team not in teams.index:
        raise ValueError("Unknown team.")
    h, a = teams.loc[home_team], teams.loc[away_team]
    if h["League"] != a["League"]:
        raise ValueError("Teams must belong to the same league.")
    elo_diff = (float(h["Elo"]) - float(a["Elo"])) + 65.0
    exp_home = 1.0 / (1.0 + 10.0 ** (-elo_diff / 400.0))
    p_draw_fair = float(np.clip(0.29 * np.exp(-((elo_diff / 340.0) ** 2)), 0.10, 0.34))
    overround = 1.05
    prob_home = (1.0 - p_draw_fair) * exp_home * overround
    prob_draw = p_draw_fair * overround
    prob_away = (1.0 - p_draw_fair) * (1.0 - exp_home) * overround
    handi_size = round(np.clip(-((prob_home - prob_away) * 2.15) * 4, -10, 10)) / 4
    raw = pd.DataFrame([[
        h["Elo"], a["Elo"], h["Form3"], h["Form5"], a["Form3"], a["Form5"],
        prob_home, prob_draw, prob_away, handi_size,
        h["Shots_Avg5"], h["Target_Avg5"], h["Corners_Avg5"], h["Yellow_Avg5"],
        a["Shots_Avg5"], a["Target_Avg5"], a["Corners_Avg5"], a["Yellow_Avg5"],
        h["HT_Avg5"], a["HT_Avg5"],
    ]], columns=FEATURE_COLUMNS, dtype=float)
    if not np.isfinite(raw.to_numpy()).all():
        raise ValueError("Matchup contains non-finite features.")
    return raw


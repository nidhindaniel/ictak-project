"""Recreate the notebook's missing imputer from its original historical matches.

This never fits or changes the saved classifier. It writes an imputer only after
the held-out predictions reproduce the notebook's reported confusion matrix.
"""

import argparse
import hashlib
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import confusion_matrix

from backend.services.feature_engineering import FEATURE_COLUMNS

ROOT = Path(__file__).resolve().parents[1]
AVG5_COLUMNS = [
    "HomeShots_Avg5", "HomeTarget_Avg5", "HomeCorners_Avg5", "HomeYellow_Avg5",
    "AwayShots_Avg5", "AwayTarget_Avg5", "AwayCorners_Avg5", "AwayYellow_Avg5",
    "HTHome_Avg5", "HTAway_Avg5",
]
EXPECTED_CONFUSION = np.array([[1273, 285, 860], [758, 290, 1054], [701, 331, 2389]])
EXPECTED_INDICATORS = [
    "missingindicator_HomeElo", "missingindicator_AwayElo", "missingindicator_ProbHome",
    "missingindicator_ProbDraw", "missingindicator_ProbAway", "missingindicator_HandiSize",
]


def reconstruct(csv_path, model_path):
    frame = pd.read_csv(csv_path, low_memory=False)
    if frame.shape != (60883, 48):
        raise ValueError(f"Historical CSV shape differs from notebook: {frame.shape}")
    frame = frame.dropna(subset=["FTResult"]).copy()
    frame["MatchDate"] = pd.to_datetime(frame["MatchDate"], format="mixed", dayfirst=True)
    frame = frame.sort_values(["MatchDate", "MatchTime"]).reset_index(drop=True)
    frame.loc[frame["AwayFouls"] > 40, "AwayFouls"] = np.nan
    frame.loc[frame["HomeTarget"] > frame["HomeShots"], ["HomeTarget", "HomeShots"]] = np.nan
    frame.loc[frame["AwayTarget"] > frame["AwayShots"], ["AwayTarget", "AwayShots"]] = np.nan
    for side in ("Home", "Away"):
        for field in ("Shots", "Target", "Corners", "Fouls", "Yellow", "Red"):
            source = f"{side}{field}"
            frame[f"{source}_Avg5"] = frame.groupby(f"{side}Team")[source].transform(lambda x: x.shift(1).rolling(5, min_periods=1).mean())
        half = f"HT{side}"
        frame[f"{half}_Avg5"] = frame.groupby(f"{side}Team")[half].transform(lambda x: x.shift(1).rolling(5, min_periods=1).mean())
    for outcome in ("Home", "Draw", "Away"):
        frame[f"Prob{outcome}"] = 1.0 / frame[f"Odd{outcome}"]
    model_rows = frame.dropna(subset=AVG5_COLUMNS).sort_values("MatchDate", kind="stable")
    split_date = model_rows["MatchDate"].iloc[int(len(model_rows) * 0.8)]
    if str(split_date.date()) != "2025-05-11":
        raise ValueError(f"Chronological split differs from notebook: {split_date}")
    train = model_rows.loc[model_rows.MatchDate < split_date]
    test = model_rows.loc[model_rows.MatchDate >= split_date]
    if (len(train), len(test)) != (31573, 7941):
        raise ValueError("Train/test row counts differ from notebook")
    imputer = SimpleImputer(strategy="median", add_indicator=True)
    train_ready = imputer.fit_transform(train[FEATURE_COLUMNS])
    test_ready = imputer.transform(test[FEATURE_COLUMNS])
    if train_ready.shape[1] != 26 or list(imputer.get_feature_names_out()) != FEATURE_COLUMNS + EXPECTED_INDICATORS:
        raise ValueError("Reconstructed imputer feature order differs from notebook")
    model = joblib.load(model_path)
    if not np.allclose(np.median(train_ready, axis=0), model.named_steps["scaler"].center_):
        raise ValueError("Saved scaler centers differ from reconstructed training data")
    actual = confusion_matrix(test.FTResult.map({"A": 0, "D": 1, "H": 2}), model.predict(test_ready), labels=[0, 1, 2])
    if not np.array_equal(actual, EXPECTED_CONFUSION):
        raise ValueError(f"Held-out confusion matrix differs from notebook: {actual.tolist()}")
    return imputer, actual


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("historical_csv", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "backend" / "artifacts" / "imputer_reconstructed.pkl")
    args = parser.parse_args()
    imputer, confusion = reconstruct(args.historical_csv, ROOT / "football_svm_model.pkl")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(imputer, args.output)
    print("Wrote", args.output)
    print("Historical CSV SHA256", hashlib.sha256(args.historical_csv.read_bytes()).hexdigest())
    print("Held-out confusion matrix", confusion.tolist())


if __name__ == "__main__":
    main()

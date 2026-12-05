import numpy as np

from .feature_engineering import build_raw_features


def predict(repository, bundle, league, home, away):
    repository.matchup(league, home, away)
    raw = build_raw_features(home, away, repository.frame)
    imputed = bundle.imputer.transform(raw)
    if imputed.shape != (1, bundle.scaler.n_features_in_) or not np.isfinite(imputed).all():
        raise RuntimeError("Invalid imputer output")
    scaled = bundle.scaler.transform(imputed)
    if scaled.shape != (1, bundle.model.n_features_in_) or not np.isfinite(scaled).all():
        raise RuntimeError("Invalid scaler output")
    prediction = bundle.model.predict(scaled)
    if np.asarray(prediction).shape != (1,):
        raise RuntimeError("Invalid model prediction")
    label = prediction[0].item() if hasattr(prediction[0], "item") else prediction[0]
    outcome = bundle.mapping[label]
    mapped = None
    disagreement = None
    if bundle.probability_ready:
        probabilities = np.asarray(bundle.model.predict_proba(scaled), dtype=float)
        if probabilities.shape != (1, 3) or not np.isfinite(probabilities).all() or (probabilities < 0).any() or (probabilities > 1).any() or not np.isclose(probabilities.sum(), 1, atol=1e-6):
            raise RuntimeError("Invalid model probabilities")
        by_class = {bundle.mapping[cls.item() if hasattr(cls, "item") else cls]: float(value) for cls, value in zip(bundle.model.classes_, probabilities[0])}
        mapped = {key: by_class[key] for key in ("home_win", "draw", "away_win")}
        disagreement = outcome != max(mapped, key=mapped.get)
    return {
        "league": league, "home_team": home, "away_team": away,
        "predicted_outcome": outcome,
        "probabilities": mapped,
        "probability_status": "available" if mapped is not None else "unavailable",
        "prediction_probability_disagreement": disagreement,
        "team_stats": {"home": repository.stats(home), "away": repository.stats(away)},
        "data_source": "All_Leagues_Div1_2026.csv",
    }


import json
import logging

import joblib
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler
from sklearn.utils.validation import check_is_fitted

from .feature_engineering import FEATURE_COLUMNS

logger = logging.getLogger(__name__)
OUTCOMES = {"home_win", "draw", "away_win"}


class ArtifactBundle:
    def __init__(self, model_path, imputer_path, metadata_path):
        self.ready = False
        self.probability_ready = False
        self.reason = None
        self.imputer = None
        self.scaler = None
        self.model = None
        self.mapping = None
        try:
            artifact = joblib.load(model_path)
            self.imputer = joblib.load(imputer_path)
            if not isinstance(artifact, Pipeline) or len(artifact.steps) != 2 or not isinstance(artifact.steps[0][1], RobustScaler):
                raise ValueError("Expected a two-step RobustScaler/classifier pipeline")
            if not isinstance(self.imputer, SimpleImputer):
                raise ValueError("Expected the saved SimpleImputer")
            self.scaler, self.model = artifact.steps[0][1], artifact.steps[1][1]
            check_is_fitted(self.imputer)
            check_is_fitted(self.scaler)
            check_is_fitted(self.model)
            if self.imputer.n_features_in_ != len(FEATURE_COLUMNS):
                raise ValueError("Imputer input feature count differs from 20")
            if getattr(self.imputer, "feature_names_in_", None) is not None and list(self.imputer.feature_names_in_) != FEATURE_COLUMNS:
                raise ValueError("Imputer feature names differ from expected order")
            output_names = list(self.imputer.get_feature_names_out())
            if self.scaler.n_features_in_ != len(output_names) or self.model.n_features_in_ != len(output_names):
                raise ValueError("Model and scaler feature counts differ from imputer output")
            if not metadata_path.exists():
                raise ValueError("Verified training metadata is missing")
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if metadata.get("training_feature_order") != FEATURE_COLUMNS:
                raise ValueError("Training feature order is unverified or incompatible")
            if metadata.get("imputer_output_order") != output_names:
                raise ValueError("Imputer output order is unverified or incompatible")
            pairs = metadata.get("class_mapping", [])
            labels = [entry.get("label") for entry in pairs]
            outcomes = [entry.get("outcome") for entry in pairs]
            if len(pairs) != 3 or len(set(map(str, labels))) != 3 or set(outcomes) != OUTCOMES:
                raise ValueError("Class mapping must be a three-way bijection")
            classes = [value.item() if hasattr(value, "item") else value for value in self.model.classes_]
            if len(classes) != 3 or any(not any(type(label) is type(cls) and label == cls for label in labels) for cls in classes):
                raise ValueError("Class mapping does not match model.classes_ labels and types")
            self.mapping = dict(zip(labels, outcomes))
            self.ready = True
            self.probability_ready = callable(getattr(self.model, "predict_proba", None))
        except Exception as exc:
            self.reason = str(exc)
            logger.warning("Model unavailable: %s", exc)


import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def project_path(value, default):
    path = Path(value or default)
    return path if path.is_absolute() else ROOT / path


def settings():
    return {
        "DATASET_PATH": project_path(os.getenv("DATASET_PATH"), "All_Leagues_Div1_2026.csv"),
        "MODEL_PATH": project_path(os.getenv("MODEL_PATH"), "football_svm_model.pkl"),
        "IMPUTER_PATH": project_path(os.getenv("IMPUTER_PATH"), "backend/artifacts/imputer_reconstructed.pkl"),
        "MODEL_METADATA_PATH": project_path(os.getenv("MODEL_METADATA_PATH"), "backend/model_metadata.json"),
        "MAX_CONTENT_LENGTH": 4096,
        "JSON_SORT_KEYS": False,
    }


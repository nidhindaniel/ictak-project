# Match Predictor

Repository: `ictak-project`.

A responsive football matchup predictor built with Flask and Next.js. It reads `All_Leagues_Div1_2026.csv` once on backend startup, lists the eight leagues and their clubs, and uses the supplied trained SVM to predict a home win, draw or away win. The UI supports typo-tolerant team search and a comparison of the two clubs' source statistics.

![Desktop predictor interface](docs/predictor-desktop.png)

![Class-only result](docs/predictor-result.png)

## Current model status

**Class predictions work; probabilities remain unavailable.** The supplied scikit-learn 1.6.1 `Pipeline(RobustScaler, LinearSVC)` expects 26 inputs. The [training notebook](notebooks/Group_4_Project_fixed.ipynb) shows that a `SimpleImputer` transforms the 20 raw features into 26 by appending six missing-value indicators. The notebook also establishes the label mapping: `0 = away win`, `1 = draw`, `2 = home win`. This mapping and both feature orders are recorded in `backend/model_metadata.json`.

The saved imputer was absent, so `scripts/recover_preprocessor.py` reconstructed **only the imputer** from the original `Matches_from_2021.csv` in Downloads, using the notebook's exact chronological split and preprocessing. It did not fit or change the classifier or scaler. The resulting `backend/artifacts/imputer_reconstructed.pkl` reproduced the notebook's held-out confusion matrix exactly: `[[1273,285,860],[758,290,1054],[701,331,2389]]` across 7,941 future-period matches. This checks the historical pipeline, not the accuracy of the website's synthetic matchup inputs.

`LinearSVC` has no `predict_proba`. The response therefore contains `probabilities: null` and `probability_status: "unavailable"`; the site shows no percentages. `/api/health` reports `class_prediction_ready: true`, `model_ready: false`, and HTTP 503 because full probability serving is unavailable. A probability-capable model would require a separately trained or calibrated export and validation using labeled historical data.

**Input limitation:** The Elo based `ProbHome`, `ProbDraw`, `ProbAway` and handicap inputs are synthetic matchup proxies, while training used real bookmaker odds and handicap values. Their distributions may differ. The historical notebook's test accuracy must not be presented as the website's forecasting accuracy. Club statistics are a fixed snapshot, not live results, lineups or injuries.

## Local development on Windows PowerShell

Use Python 3.11 and Node.js 24 (both used for verification here). In one terminal:

```powershell
Set-Location 'D:\VSCODE PROJECTS\ICTAK-final-project'
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --use-feature=truststore -r backend\requirements.txt
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app run --host 127.0.0.1 --port 5000
```

If `py` is unavailable, create `.venv` using a locally installed Python 3.11 executable. On the machine used here, `& 'D:\VSCODE PROJECTS\volador_internship\.venv\Scripts\python.exe' -m venv .venv` worked. The `--use-feature=truststore` option helped pip use Windows certificate trust in this environment.

In a second terminal:

```powershell
Set-Location 'D:\VSCODE PROJECTS\ICTAK-final-project\frontend'
npm.cmd ci
npm.cmd run dev
```

Open <http://localhost:3000>. Next.js proxies `/api/*` to Flask on `127.0.0.1:5000`. Set `FLASK_API_URL` in the frontend process if Flask runs elsewhere; restart Next.js after changing it. Backend paths can be overridden with `DATASET_PATH`, `MODEL_PATH`, `IMPUTER_PATH` and `MODEL_METADATA_PATH`, relative to project root or absolute. No HTTP endpoint accepts model files.

To reproduce the imputer from the original historical file, use `.\.venv\Scripts\python.exe -m scripts.recover_preprocessor 'C:\Users\Nidhin\Downloads\Matches_from_2021.csv'` from the project root. The source file's SHA256 was `8ede23697c454c50595492ae0bf6156ad441618a5adad97ce63d70dac4790118`. The script refuses to write the artifact unless the split, feature order, scaler centers and held-out confusion matrix match the notebook.

## Production serving

From the project root, run the backend with `.\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:5000 backend.wsgi:app`. In `frontend`, run `npm.cmd run build` then `npm.cmd run start`. Configure HTTPS at a reverse proxy or hosting platform; keep the backend on a private interface.

## Tests

```powershell
Set-Location 'D:\VSCODE PROJECTS\ICTAK-final-project'
.\.venv\Scripts\python.exe -m pytest backend\tests -q
Set-Location .\frontend
npm.cmd run test
npm.cmd run build
npm.cmd run test:e2e
```

The backend tests cover CSV validation, feature regression, matchup/API validation, real class-only inference and a mocked probability-capable model contract. Frontend unit tests cover fuzzy search; Playwright covers selection, a mocked probability result, the live class-only result and responsive widths. Start both servers before `test:e2e`.

## API

- `GET /api/health`: dataset, class and probability readiness; HTTP 503 while full probability serving is unavailable.
- `GET /api/leagues`: canonical league names and team counts from the CSV.
- `GET /api/teams?league=Premier%20League`: sorted canonical club names.
- `POST /api/predict`: JSON with `league`, `home_team`, `away_team`; returns the trained model's predicted class, real team statistics and `probabilities: null` for this artifact.

The project is a read-only educational analysis tool. Predictions are estimates, not guarantees.

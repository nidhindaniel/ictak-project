# Football Match Outcome Predictor — implementation specification

## 1. Codex mission
Build a complete, runnable football match prediction website in `D:\VSCODE PROJECTS\ICTAK-final-project`. Work directly in that existing directory. This is an ICTAK final data science project deploying an already-trained classifier, not a new training exercise. Inspect existing files before editing; preserve the CSV, trained artifacts and notebooks. Do not overwrite training artifacts, invent model scores, generate fake predictions, or substitute a new model. Implement, run tests, fix failures, and report changed files and any unresolved prerequisites. Use Windows PowerShell-compatible instructions.

### Required stack
- Backend: Python, Flask, pandas, NumPy, scikit-learn, joblib/pickle (according to actual serialization), pytest, Waitress for Windows production serving.
- Frontend: Next.js App Router, React, JavaScript (JS/JSX), semantic HTML, CSS Modules and global CSS variables; Fuse.js for typo-tolerant searching; optional Lucide React icons. Next.js is the React framework, not a second independent frontend.
- Use Python and Node versions compatible with the saved artifacts and installed Next.js release; prefer Python 3.11 and a supported Node LTS if compatible. Pin tested versions in requirements and package lock. No database or authentication required for this read-only MVP.

## 2. Existing data and artifacts

| Item | Path / status |
|---|---|
| Team data | `D:\VSCODE PROJECTS\ICTAK-final-project\All_Leagues_Div1_2026.csv` |
| Classifier | `D:\VSCODE PROJECTS\ICTAK-final-project\football_svm_model.pkl` |
| Fitted RobustScaler | Filename/path not supplied; discover existing artifact or training export. Never fit a replacement on team data. |

Actual uploaded CSV inspected: **145 teams, 8 leagues, 10 columns, no missing values, no duplicate team names or league/team pairs**. Numeric fields are floats. Schema: `Team, League, Elo, Form3, Form5, Shots_Avg5, Target_Avg5, Corners_Avg5, Yellow_Avg5, HT_Avg5`.

| League | Teams |
|---|---:|
| Bundesliga | 18 |
| Eredivisie | 18 |
| Indian Super League | 13 |
| La Liga | 20 |
| Ligue 1 | 18 |
| Premier League | 20 |
| Primeira Liga | 18 |
| Serie A | 20 |

Use actual CSV values for all choices. Do not hardcode these counts or add clubs missing from the file. Dataset is a static snapshot, not a live football feed. The model and scaler were not attached to this specification; actual artifact compatibility and label mapping require local verification.

## 3. Architecture and directory structure

```text
ICTAK-final-project/
  All_Leagues_Div1_2026.csv           # existing, preserve
  football_svm_model.pkl            # existing, preserve
  implementation.md
  README.md
  .gitignore
  backend/
    app.py                          # Flask application factory
    config.py
    requirements.txt
    .env.example
    services/
      __init__.py
      team_repository.py
      feature_engineering.py
      artifact_loader.py
      prediction_service.py
    routes/
      __init__.py
      api.py
    tests/
      conftest.py
      test_dataset.py
      test_features.py
      test_prediction.py
      test_api.py
    model_metadata.example.json
    wsgi.py
  frontend/
    package.json
    package-lock.json
    next.config.mjs
    jsconfig.json
    .env.example
    app/
      layout.js
      page.js
      globals.css
    components/
      Header.jsx
      LeagueSelector.jsx
      TeamCombobox.jsx
      MatchSelector.jsx
      PredictionCard.jsx
      ProbabilityChart.jsx
      TeamComparison.jsx
      StatusMessage.jsx
      Footer.jsx
      *.module.css
    lib/
      api.js
      teamSearch.js
    public/
      assets/
        branding/
        icons/
        teams/
        leagues/
    tests/
      teamSearch.test.js
      predictor.spec.js
  scripts/
    start-dev.ps1                   # optional local launcher
```

Flow: Browser → Next.js same-origin `/api/*` proxy → Flask → validated team lookup → 20-column raw matchup features → saved scaler.transform → trained model → JSON → result UI. Keep all model and numeric inference logic on Flask. Never serialize pickle or training data to frontend public assets. Flask loads data and artifacts once per process, not every request.

## 4. Artifact inspection and configuration (mandatory before inference)

1. Inspect project files and training notebooks/scripts for scaler export, exact feature order, training class encoder, scikit-learn version and whether SVM uses `probability=True` or is calibrated. Load trusted local pickle files only; pickle can execute code. Never accept uploaded pickle files from HTTP clients.
2. Configure `DATASET_PATH`, `MODEL_PATH`, `SCALER_PATH`, `MODEL_METADATA_PATH` using environment variables and root-relative defaults via `Path(__file__).resolve().parents[1]`. Allow absolute Windows overrides. Do not assume scaler filename; if discovered, document it. Example `SCALER_PATH=../robust_scaler.pkl` is illustrative only; resolve relative paths consistently against project root (use `robust_scaler.pkl` if stored there).
3. Require a fitted `RobustScaler` (or the exact saved preprocessing arrangement proven by training code). Check `check_is_fitted`, `n_features_in_ == 20`, and `feature_names_in_` when present. Compare ordered feature names against the list below. Verify model input dimensionality when available. If metadata absent, verify against training source; feature count alone cannot establish feature order.
4. If pickle contains a pipeline or dict, inspect its structure and extract/use components according to actual training semantics. Never apply scaling twice; if pipeline already contains the scaler, use its classifier after explicit transformation only if equivalent to the original pipeline; otherwise document the pipeline path and test equivalence. Do not strip other preprocessing silently.
5. Read `model.classes_` and the training label encoding. Support strings and numeric labels only through an explicit verified mapping. Do not assume 0 = home, 1 = draw, 2 = away. Require a bijection onto `home_win`, `draw`, `away_win`. Example metadata structure (fill only after verification):

```json
{
  "class_mapping": [],
  "training_feature_order": [],
  "training_sklearn_version": null,
  "probability_method": null
}
```

Each class_mapping entry has `label` (original JSON scalar preserving type) and `outcome` (canonical label). Validate unique labels and exactly three outcomes. Populate training_feature_order with verified names. If model lacks `predict_proba` or it is unavailable, do not fabricate probabilities from decision scores or use softmax as a substitute. Block probability-serving readiness and explain that an original probability-enabled/calibrated model must be exported using training/validation data with approval. Do not retrain automatically.

6. Missing scaler, incompatible artifact, unknown labels or feature mismatch: log precise cause locally; expose generic `503 MODEL_NOT_READY`. League/team browsing may remain operational if CSV is valid. Health readiness must reflect this. Never report successful inference until actual files have passed checks.

## 5. Dataset repository

Read CSV once using pandas. Require all ten columns, nonempty trimmed Team and League, numeric finite metrics (use `pd.to_numeric(errors='raise')` and `np.isfinite`), no duplicate Team keys. Reject ambiguous data rather than silently dropping or imputing rows. Index by Team with `drop=False`; retain original spelling. Provide sorted league and team lists, exact team lookup, same-league validation. If future datasets contain duplicate names, migrate to composite league/team identifiers deliberately; current dataset is globally unique. Do not silently change case or fuzzy-match backend requests: frontend submits canonical values selected from suggestions.

## 6. Exact feature engineering and scaler contract

Place this logic in `backend/services/feature_engineering.py`. The following implementation is the numerical source of truth; adapt repository wiring without changing formulas or order. Use dependency injection for tests or a repository initialized by the app factory; `get_team_dataframe()` below denotes a repository accessor, not a per-request CSV read.

```python
import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    'HomeElo', 'AwayElo', 'Form3Home', 'Form5Home',
    'Form3Away', 'Form5Away', 'ProbHome', 'ProbDraw', 'ProbAway',
    'HandiSize', 'HomeShots_Avg5', 'HomeTarget_Avg5',
    'HomeCorners_Avg5', 'HomeYellow_Avg5', 'AwayShots_Avg5',
    'AwayTarget_Avg5', 'AwayCorners_Avg5', 'AwayYellow_Avg5',
    'HTHome_Avg5', 'HTAway_Avg5',
]


def build_raw_features(home_team: str, away_team: str, teams: pd.DataFrame):
    if not isinstance(home_team, str) or not isinstance(away_team, str):
        raise ValueError('Team names must be strings.')
    if home_team == away_team:
        raise ValueError('Home and away teams must be different.')
    if home_team not in teams.index or away_team not in teams.index:
        raise ValueError('Unknown team.')
    h, a = teams.loc[home_team], teams.loc[away_team]
    if h['League'] != a['League']:
        raise ValueError('Teams must belong to the same league.')

    elo_diff = (float(h['Elo']) - float(a['Elo'])) + 65.0
    exp_home = 1.0 / (1.0 + 10.0 ** (-elo_diff / 400.0))
    p_draw_fair = float(np.clip(0.29 * np.exp(-((elo_diff / 340.0) ** 2)), 0.10, 0.34))
    overround = 1.05
    prob_home = (1.0 - p_draw_fair) * exp_home * overround
    prob_draw = p_draw_fair * overround
    prob_away = (1.0 - p_draw_fair) * (1.0 - exp_home) * overround
    handi_size = round(np.clip(-((prob_home - prob_away) * 2.15) * 4, -10, 10)) / 4

    X_raw = pd.DataFrame([[
        h['Elo'], a['Elo'], h['Form3'], h['Form5'], a['Form3'], a['Form5'],
        prob_home, prob_draw, prob_away, handi_size,
        h['Shots_Avg5'], h['Target_Avg5'], h['Corners_Avg5'], h['Yellow_Avg5'],
        a['Shots_Avg5'], a['Target_Avg5'], a['Corners_Avg5'], a['Yellow_Avg5'],
        h['HT_Avg5'], a['HT_Avg5'],
    ]], columns=FEATURE_COLUMNS, dtype=float)
    if not np.isfinite(X_raw.to_numpy()).all():
        raise ValueError('Matchup contains non-finite features.')
    return X_raw


def build_and_scale_features(home_team: str, away_team: str, scaler):
    X_raw = build_raw_features(home_team, away_team, get_team_dataframe())
    X_scaled = scaler.transform(X_raw)
    if X_scaled.shape != (1, 20) or not np.isfinite(X_scaled).all():
        raise RuntimeError('Invalid scaler output.')
    return X_scaled
```

Implement `get_team_dataframe` via app-owned repository or a bound service; avoid undefined imports and circular dependencies. For a scaler trained on unnamed NumPy input, inspect training and adapt input representation only if necessary, preserving exact order. Preserve named DataFrame input where trained on names; preserve model input names if required by training. Never call `fit`, `fit_transform`, or `partial_fit` in application inference.

The four dynamically derived fields are synthetic Elo-based proxies, not live bookmaker odds. They sum to 1.05 before scaling; do not normalize them to 1.0. Handicap is in 0.25 increments. The +65 home advantage is applied once. Swapping home/away must recompute the features. Do not change user-specified formulas to improve apparent accuracy. If actual training used different units or real bookmaker odds, flag distribution mismatch and document validation limits; do not assert that overround alone guarantees matching training distribution.

## 7. Prediction service

Call `model.predict(X_scaled)` and `model.predict_proba(X_scaled)` once each. Zip probability values with `model.classes_`, then apply the verified mapping. Convert NumPy scalars to native Python types. Validate shape `(1, 3)`, finite probabilities within [0, 1], sum approximately one (tolerance 1e-6). Use `predict()` for official predicted outcome; SVM probability argmax can disagree, so do not silently replace predicted class with largest probability. If disagreement, include a flag and explain in UI. Return unscaled team statistics independently from the CSV, not inverse-transformed values. Optional raw matchup proxies can be returned for explanation but must be named and clearly distinguished from model class probabilities. No probability guarantees or fabricated accuracy.

## 8. Flask HTTP API

Use blueprint `/api`, app factory, JSON error handler and consistent status codes. Accept JSON only for prediction, limit body size, validate payload type, required strings, league existence and membership, and reject identical teams. Unknown fields may be rejected consistently. Do not leak stack traces or filesystem paths. Log server errors with request ID. Disable debug in production.

| Method and route | Behavior |
|---|---|
| GET `/api/health` | Liveness and dataset/model readiness; 503 if not ready |
| GET `/api/leagues` | `{"leagues":[{"name":"Premier League","team_count":20}, ...]}` |
| GET `/api/teams?league=Premier%20League` | `{"league":"Premier League","teams":[{"name":"Arsenal"}, ...]}`; sorted canonical names |
| POST `/api/predict` | Validate league, home_team, away_team; return prediction |

Example request:
```json
{"league":"Premier League","home_team":"Arsenal","away_team":"Manchester City"}
```

Success response contract (illustrative probabilities only, **not actual model output**; stats shown for the example teams come from the supplied CSV):
```json
{
  "league": "Premier League",
  "home_team": "Arsenal",
  "away_team": "Manchester City",
  "predicted_outcome": "home_win",
  "probabilities": {"home_win": 0.50, "draw": 0.25, "away_win": 0.25},
  "prediction_probability_disagreement": false,
  "team_stats": {
    "home": {"Elo":2039.8,"Form3":4,"Form5":10,"Shots_Avg5":17,"Target_Avg5":7.4,"Corners_Avg5":7.2,"Yellow_Avg5":1.6,"HT_Avg5":1},
    "away": {"Elo":1997.45,"Form3":5,"Form5":6,"Shots_Avg5":16.2,"Target_Avg5":7,"Corners_Avg5":6.4,"Yellow_Avg5":2,"HT_Avg5":0.6}
  },
  "data_source": "All_Leagues_Div1_2026.csv"
}
```

Errors: `{"error":{"code":"INVALID_MATCHUP","message":"Choose two different teams from the selected league."}}`. Use 400 for invalid selection, 415 unsupported content type, 503 missing/unready assets, 500 unexpected inference error. If dataset unavailable, data endpoints also return 503. No hardcoded success responses.

## 9. Frontend UX and visual direction

Reference: https://dribbble.com/shots/25051409-Football-Prediction-App-UI — Mahdi Sharifimanesh, Football Prediction App UI (Chand Chand). Adapt mobile-first sports prediction concept into a responsive website, not a phone mockup. Open the reference and inspect its actual images in the coding environment if available. The following palette/layout is an implementation design proposal, not a claim of pixel-exact reference colors. Do not copy proprietary artwork; avoid external assets without permission. No wagering or bookmaker integration.

Design a premium sports analytics interface: deep charcoal/navy canvas, subtle field-line motifs, crisp cards, restrained lime accent, legible typography, generous spacing. Suggested tokens: background `#101418`, panel `#181F25`, raised `#222B32`, border `#303B43`, primary text `#F5F7F8`, muted `#A8B4BE`, accent `#C7F451`, away `#73B9FF`, draw `#C4CCD3`. Use system/Inter-like sans-serif, 8px spacing scale, 16px card radii. Ensure WCAG AA contrast; adjust tokens as needed. Avoid excessive gradients, glass effects, decorative animations and generic oversized hero sections.

### Desktop composition (>=1024px)
- Header: football icon and wordmark “Match Predictor” (working name), Predictor anchor and About/Methodology anchor; small “ICTAK Data Science Project” badge. No fake live status.
- Centered max-width 1240px content with concise title “Predict the next match” and explanatory copy about the static dataset and trained model.
- Two-column main grid (roughly 5:7): left matchup selector card, right outcome card. League selector first, then Home and Away searchable comboboxes with role labels; optional swap button between selections; full-width Predict Match CTA.
- Right side idle state: neutral football pitch illustration using CSS/SVG, instructions; no fake percentages. After success show club names, VS, outcome badge and three clearly labeled horizontal probability bars, with numeric percentages.
- Below, full-width team comparison card with paired values and optional comparative bars for Elo, Form3, Form5, shots, shots on target, corners, yellow cards and HT average. Do not compare metrics on a shared scale; per-row relative visualization only; yellow cards are not necessarily better when higher. Verify HT meaning and form units against training documentation before expanding labels; until then use “HT average (last 5)” and “Form (last 3/5)” without unsupported claims.
- Methodology panel: recent form, Elo, match-level proxy features, saved RobustScaler, SVM/classifier (verify actual estimator); static snapshot, no real-time lineups or odds; predictions are estimates, not guarantees.

### Tablet/mobile
At 768–1023px allow balanced columns where space permits; below 768px stack selector, result and comparison vertically. Use fluid `clamp()` type, CSS Grid/Flexbox, `min-width:0`, safe-area padding, responsive 16–24px gutters. At 320px no horizontal scrolling; long names wrap or truncate with accessible full names. Minimum 44px touch targets, 16px mobile input font, scrollable dropdown max height, no hover-only controls. Keep comparison as compact paired rows on mobile. Use reduced-motion preference, subtle 150–220ms transitions. Do not set fixed device-specific page widths. Test actual viewports at 320, 390, 768, 1024, 1440 and 1920 pixels.

### Assets
Local SVG football/field icons and deterministic club-initial badges by default; team logos optional only if legally usable and stored under `public/assets/teams`, mapped by canonical name. Missing/broken logos fallback to initials. Do not scrape or hotlink arbitrary logos. Use `next/image` for suitable local raster assets. No invented club branding.

## 10. Searchable selection behavior (critical)

Use accessible custom React combobox or an accessible library with Fuse.js filtering. Native select alone does not meet typo tolerance. Load leagues on mount; home and away disabled until league chosen. Fetch only selected league's teams, abort obsolete requests; on league change clear both selected teams, search queries, result and errors. Store canonical selection separately from typed search query. On selecting home, remove that exact canonical name from away choices; if previous away equals new home, clear it. Away disabled until home selected; all other league teams available. A home change may preserve away only if still valid; any selection change invalidates previous prediction. Optional swap exchanges valid home and away and invalidates result.

Fuzzy search: normalize case, Unicode accents, whitespace and punctuation; use Fuse.js with `keys: ['searchName','aliases']`, `threshold: 0.35–0.45` tuned by tests, `ignoreLocation:true`, `includeScore:true`; empty query lists all eligible teams alphabetically. Prioritize exact normalized and prefix matches, then fuzzy score. Filter out excluded teams BEFORE searching; never allow typo matching to bypass league membership. Optional aliases only verified against actual team names. Show canonical names, no automatic selection on typing alone. Support e.g. `arsnal` → Arsenal, `manchster city` → Manchester City, `livrpool` → Liverpool. Show no-results state and clear search button; keyboard ArrowUp/Down, Enter, Escape, Tab; proper `aria-expanded`, `aria-controls`, active descendant, option roles and visible focus. Handle outside clicks and mobile keyboard. Ensure accessible labels and polite status announcements.

Predict disabled unless valid selections and not loading; show loading spinner and prevent double submissions. Abort or ignore stale prediction results when selections change. Provide retry for network errors; render server message safely. Use React state or reducer; no persistence required. Do not request predictions on every keystroke. Format probabilities as percentages using one decimal; rounding may create small total difference, note only if necessary. Display predicted class clearly even if not probability argmax. All result values derive from response.

## 11. Integration and environment

Use Next.js rewrite for local/prod same-origin API calls; frontend fetch `/api/leagues`, `/api/teams?${new URLSearchParams({league})}`, `/api/predict` with JSON headers. Example `next.config.mjs`:
```js
const backend = process.env.FLASK_API_URL || 'http://127.0.0.1:5000';
export default {
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${backend}/api/:path*` }];
  },
};
```
Run Next.js as server deployment, not static export with rewrites. If hosting frontend separately without proxy, configure Flask-CORS with explicit trusted frontend origins only, not wildcard credentials. Keep backend URL server-side where possible. Use timeouts/AbortController and consistent error decoding. Validate response shapes before displaying. Do not expose secrets in NEXT_PUBLIC variables. Configure health check and production HTTPS via hosting/reverse proxy. No external network needed for prediction itself.

## 12. Local setup (PowerShell)

Run from existing project root. Codex should create actual requirements and package scripts first. Backend terminal:
```powershell
Set-Location 'D:\VSCODE PROJECTS\ICTAK-final-project'
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
# Set actual discovered scaler and metadata paths if not configured in .env
$env:SCALER_PATH = 'D:\VSCODE PROJECTS\ICTAK-final-project\robust_scaler.pkl' # example only
.\.venv\Scripts\python.exe -m flask --app backend.app:create_app run --host 127.0.0.1 --port 5000
```
Frontend terminal:
```powershell
Set-Location 'D:\VSCODE PROJECTS\ICTAK-final-project\frontend'
npm ci
npm run dev
```
Open `http://localhost:3000`. Use `npm install` initially if lockfile has not been generated, then commit lockfile. Create backend package init files and app factory imports compatible with root invocation. Use python-dotenv with explicit config path if needed. Add `.venv`, `.env`, `.next`, node_modules, caches to gitignore; preserve `.env.example`. Decide artifact distribution explicitly; avoid accidentally committing sensitive/large training artifacts.

Production: `waitress-serve --listen=127.0.0.1:5000 backend.wsgi:app` (from root with venv activated), then `npm run build` and `npm run start` in frontend. For cloud deployment configure host/port and private backend networking, deploy trusted artifacts and CSV together, use Linux WSGI server if desired, set backend URL before Next build, and expose only public frontend through HTTPS. No actual cloud provider selected; local deployment is primary deliverable.

## 13. Verification and testing

### Backend pytest
- Actual CSV schema, counts and unique teams; test invalid numeric, missing columns, duplicate names using fixtures.
- Test exactly ordered `(1,20)` raw input and mapping of each home/away statistic; use real Arsenal vs Manchester City and reverse matchup.
- Check proxy sum 1.05, draw bounds 0.10–0.34 before overround, handicap range and quarter steps, rating advantage and symmetry behavior.
- Independently compute numeric expected values for example matchup (below); do not use implementation itself to derive expected values.
- Spy scaler receives raw ordered DataFrame once and transform only; spy model receives scaled values and predicts/probabilities once each. Mock reordered class labels to catch alignment bugs. Test disagreement flag, unknown labels, missing `predict_proba`, invalid probability vectors and mismatched feature order.
- API tests for valid, identical, cross-league, unknown, missing, wrong type, malformed JSON, unavailable artifacts. Verify JSON native numeric types.
- Integration test real trusted artifacts if available, verify output and compare against original training inference notebook using same raw features. Mark skipped artifact-dependent tests explicitly; do not claim end-to-end inference if unavailable.

### Frontend tests
- Unit test fuzzy search with actual examples, case/diacritics, excluded team, empty query, no match.
- Playwright test league → home → away exclusion → predict → comparison; use mocked API for UI-specific tests and actual backend for separate integration test.
- Verify league switch resets, swap, editing while request pending, timeout, backend 503, keyboard selection and mobile dropdown usability.
- Build/lint and viewport checks; ensure no overflow and no console errors. Run `npm run build`, configured lint script, test scripts and `python -m pytest backend/tests` from root. Report command results honestly.

## 14. Implementation sequence and acceptance criteria

1. Inspect current directory, saved model/scaler and training source; write artifact readiness findings. Preserve original data.
2. Implement config, repository, feature engineering, artifact loading and API; verify raw numeric contract and error cases.
3. Scaffold Next frontend, responsive design and accessible fuzzy comboboxes; implement real API integration.
4. Implement results, comparison, methodology and responsive states.
5. Execute tests/build, fix actual issues; write README with exact setup, artifact requirements, class mapping evidence and limitations. Include a screenshot only if browser tooling is available; do not fabricate one.

Done means: all eight leagues loaded from CSV; each home list has all members of selected league; away list excludes selected home; typo search works; cross-league/identical requests rejected; exact features transformed by original fitted scaler; verified class mapping; genuine model probabilities displayed with raw comparison stats; responsive accessible UI; reproducible setup and test outcomes. If artifacts missing, deliver functional selectors and tested feature/API code with explicit not-ready state rather than pretend completion. No new model training, database, accounts, live scores, betting functionality or external sports API in scope.


## Appendix: numerical regression fixture

Arsenal (home) vs Manchester City (away), using the attached CSV: Elo difference including advantage = 107.35000000; expected home share = 0.6497535925; fair draw = 0.2624845300; ProbHome = 0.5031634924; ProbDraw = 0.2756087565; ProbAway = 0.2712277510; HandiSize = -0.50. Compare floating values with tolerance 1e-8. These are engineered inputs, not model predictions.

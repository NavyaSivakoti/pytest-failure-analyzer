# Failed Test Analyzer - Technical Documentation

## 1. Overview

Failed Test Analyzer is a Flask web application that ingests a self-contained pytest-html report and produces a structured failure analysis dashboard.

Core goals:
- Extract failed/error test cases from HTML reports.
- Parse and display test duration, traceback, and captured logs.
- Classify each failure into deterministic categories with confidence scoring.
- Provide web UI for filtering and deep inspection.
- Provide machine-readable JSON exports (full report and per-failure).

---

## 2. Tech Stack and Libraries

### 2.1 Runtime and Language
- Python 3.x
- HTML/CSS/Vanilla JavaScript for UI templates

### 2.2 Python Dependencies

1. Flask (`Flask==3.0.3`)
- Purpose: HTTP server, routing, request handling, templating integration.
- Why used:
  - Lightweight and ideal for server-rendered dashboards.
  - Simple route decorators (`@app.get`, `@app.post`) reduce boilerplate.
  - Built-in Jinja2 integration for dynamic table/detail rendering.

2. Beautiful Soup (`beautifulsoup4==4.12.3`)
- Purpose: HTML parsing and DOM traversal.
- Why used:
  - pytest-html reports can vary in structure and are often not strict XML.
  - Supports CSS selectors and tolerant parsing against malformed HTML.
  - Easier cross-layout extraction than regex-only parsing.

3. pytest (`pytest==8.3.2`)
- Purpose: Unit testing parser and classifier behavior.
- Why used:
  - Fast test discovery and concise assertions.
  - Good fit for regression tests across multiple report formats.

### 2.3 Standard Library Used
- `dataclasses`: structured models with low boilerplate.
- `uuid`: unique `analysis_id` generation.
- `threading.Lock`: in-memory store concurrency safety.
- `re`: deterministic rule matching (classification + parsing helpers).

### 2.4 Frontend Dependencies
- None beyond browser-native JS and CSS.
- Why used:
  - Zero build tooling required.
  - Simple deployment and easier maintenance.

---

## 3. Project Structure

- `app.py`: Flask entrypoint and all HTTP routes.
- `failed_test_analyzer/models.py`: data models (`ParsedFailure`, `ClassificationResult`, etc.).
- `failed_test_analyzer/parser.py`: HTML report parsing logic.
- `failed_test_analyzer/classifier.py`: deterministic category rules and confidence scores.
- `failed_test_analyzer/analysis.py`: orchestration of parse + classify.
- `failed_test_analyzer/storage.py`: in-memory report persistence.
- `templates/*.html`: upload/results/detail pages.
- `static/style.css`: styling.
- `tests/test_parser.py`: parser unit/regression tests.
- `tests/test_classifier.py`: classifier unit tests.
- `samples/*.html`: representative input report fixtures.

---

## 4. Data Model

### 4.1 `ParsedFailure`
Fields:
- `failure_id`: internal ID (`failure_1`, `failure_2`, ...)
- `status`: `failed` or `error`
- `test_name`: pytest node id (or fallback synthetic name)
- `duration_seconds`: float seconds (or `None`)
- `traceback`: extracted traceback text
- `captured_logs`: extracted logs text
- `raw_snippet`: raw HTML snippets used during extraction

### 4.2 `ClassificationResult`
Fields:
- `category`: one of supported labels
- `confidence`: deterministic confidence score in `[0.0, 1.0]`
- `matched_rules`: regex patterns that matched

### 4.3 `FailureAnalysis`
Composite object:
- `failure`: `ParsedFailure`
- `classification`: `ClassificationResult`

### 4.4 `AnalysisReport`
Top-level payload:
- `analysis_id`
- `source_filename`
- `total_tests_seen`
- `total_failures`
- `failures`: list of `FailureAnalysis`

All models expose `to_dict()` for JSON responses.

---

## 5. End-to-End Workflow

### Step 1: Upload
- User opens `/` and uploads a `.html` report.
- `POST /upload` reads file bytes and decodes as UTF-8 with replacement fallback.

### Step 2: Analysis
- `analyze_pytest_html(html, filename)` is called.
- Parser extracts failures and metadata.
- Classifier assigns category/confidence to each failure.
- `AnalysisReport` is created with generated `analysis_id`.

### Step 3: Storage
- Report stored in thread-safe in-memory dictionary keyed by `analysis_id`.

### Step 4: Dashboard
- User redirected to `/results/<analysis_id>`.
- Table displays failures with classification, confidence, and links.
- Client-side filters apply instantly:
  - category
  - status
  - minimum confidence
  - test-name substring

### Step 5: Detail + Export
- `/results/<analysis_id>/failure/<failure_id>` shows traceback/logs.
- JSON exports:
  - full: `/results/<analysis_id>/export.json`
  - per failure: `/results/<analysis_id>/failure/<failure_id>.json`

---

## 6. Parser Design and Extraction Strategy

Parser entrypoint:
- `parse_pytest_html_report(html_content) -> (failures, total_tests_seen)`

### 6.1 Status Normalization
`_normalize_status()` converts variants into normalized tokens:
- Fail: `failed`, `fail` -> `failed`
- Error: `error`, `err` -> `error`
- Pass: `passed`, `pass` -> `passed`
- Skip: `skipped`, `skip` -> `skipped`

### 6.2 Duration Parsing
`_parse_duration()` handles values like:
- `12.02`
- `12.02s`
- `350ms`

Outputs seconds as float.

### 6.3 Multi-Layout Failure Discovery
The parser supports multiple report layouts:

1. Standard pytest-html row/sibling structure
- Reads `<tr class="failed">` / `<tr class="error">` rows.
- Extracts test name/duration from `.col-name` and `.col-duration`.
- Collects traceback/logs from row and following sibling detail rows.

2. `data-test` detached detail blocks
- Reads nodes like `.traceback[data-test]` and `.log[data-test]`.
- Maps text back to matching test names.

3. Card layout (`report_ui_b_card_layout.html` style)
- Reads `.card[data-nodeid]` and `.mono` sections.
- Uses first `.mono` as traceback and remaining as logs.

4. Mixed table + anchor detail layout (`report_ui_c_mixed_tables_tabs.html` style)
- Reads status badges (`PASS/FAIL/ERROR`) from table rows.
- Resolves detail links (`href="#tc2"`) to `.mono[id]` blocks.
- Splits traceback/log using `LOG:` marker via `_split_traceback_and_logs()`.

5. Grid fallback (`[data-status]` rows)
- If no failures found through table parsing, parser reads status/test/duration from sibling nodes in grid-like layouts.

### 6.4 Total Test Counting
- Increments when normalized status is recognized.
- Ignores header rows (rows without `<td>`).
- Falls back to `len(parsed_failures)` if no count could be inferred.

---

## 7. Classification System

Classifier entrypoint:
- `classify_failure(failure: ParsedFailure) -> ClassificationResult`

### 7.1 Categories
- `UI_LOCATOR`
- `UI_TIMEOUT`
- `UI_STALE`
- `UI_INTERACTABILITY`
- `ASSERTION_FAILURE`
- `API_FAILURE`
- `AUTH_SESSION`
- `ENVIRONMENT`
- `TEST_DATA`
- `FLAKY_SUSPECT`
- `UNKNOWN`

### 7.2 Deterministic Rule Matching
- Rules are ordered and regex-based.
- Each rule has:
  - category
  - base confidence
  - positive patterns
  - optional negative patterns

Matching process:
1. Build searchable text from traceback/logs/raw snippet/status.
2. Perform explicit auth pre-check (401/403/token/session markers) to avoid generic assertion misclassification.
3. Iterate rule list in order.
4. First matched rule without negative hits wins.
5. Apply confidence adjustments in special cases.

### 7.3 Special Behaviors
- Auth precedence: explicit auth signals force `AUTH_SESSION`.
- UI rules can also consider test name for context (`UI_*` only).
- Non-UI categories avoid test-name-based false positives.
- Long unknown failures (`duration > 120s`) become `FLAKY_SUSPECT` (0.65).
- Fully unmatched failures become `UNKNOWN` (0.5).

---

## 8. Web Routes

### 8.1 UI Routes
- `GET /`
  - Upload form.

- `POST /upload`
  - Accepts report file.
  - Runs analysis.
  - Stores report and redirects to results.

- `GET /results/<analysis_id>`
  - Dashboard table + filter controls.

- `GET /results/<analysis_id>/failure/<failure_id>`
  - Detailed failure view.

### 8.2 API/Export Routes
- `GET /results/<analysis_id>/export.json`
  - Full analysis as JSON.

- `GET /results/<analysis_id>/failure/<failure_id>.json`
  - Single failure payload as JSON.

---

## 9. Frontend Behavior

### 9.1 Upload Page
- File input accepts `.html` and `text/html`.
- Submits form multipart to `/upload`.

### 9.2 Results Page
- Server renders rows with data attributes (`data-category`, `data-status`, etc.).
- JavaScript `applyFilters()` toggles row visibility in-browser.
- No backend filter roundtrip required.

### 9.3 Detail Page
- Shows metadata, category/confidence, matched rules.
- Shows full traceback and captured logs in `<pre>` blocks.

---

## 10. Testing Strategy

### 10.1 Parser Tests (`tests/test_parser.py`)
Coverage includes:
- standard table + sibling detail extraction
- detached `data-test` traceback/log blocks
- UI B card layout parsing
- UI C mixed table + anchor detail parsing
- duration extraction and total count accuracy

### 10.2 Classifier Tests (`tests/test_classifier.py`)
Coverage includes:
- UI locator classification
- API failure classification
- auth precedence over generic assertion
- flaky fallback based on duration
- unknown fallback when no rule matches

### 10.3 Expected Test Command
- `pytest -q`

---

## 11. Current Limitations

1. In-memory storage
- Analysis data is lost on server restart.
- Not shared across multiple server instances.

2. Heuristic parsing
- HTML parser is robust but still heuristic for highly custom reports.
- Unsupported edge layouts may require adding new selectors.

3. Deterministic classifier only
- No learned model and no adaptive feedback loop.

4. No auth/user isolation
- Single-process app without user accounts.

---

## 12. Extension Points

1. Persistence upgrade
- Replace in-memory store with SQLite/PostgreSQL.

2. Better parser plugins
- Add per-layout adapters keyed by report signatures.

3. Rich export formats
- CSV/Excel exports in addition to JSON.

4. Triage tooling
- Add root-cause suggestions, ownership mapping, and issue-linking.

5. Confidence tuning
- Add weighted scoring or rule hit counts for finer confidence calibration.

---

## 13. Local Run and Usage

1. Create environment:
- `python3 -m venv .venv`
- `source .venv/bin/activate`

2. Install dependencies:
- `pip install -r requirements.txt`

3. Run app:
- `flask --app app.py run`

4. Open UI:
- `http://127.0.0.1:5000`

5. Run tests:
- `pytest -q`

---

## 14. Request-to-Implementation Traceability

Requested capability -> Implemented in code:
- Upload pytest-html self-contained report -> `app.py` upload route + `templates/upload.html`
- Parse failed/error + duration + traceback + logs -> `failed_test_analyzer/parser.py`
- Deterministic categorization + confidence -> `failed_test_analyzer/classifier.py`
- Dashboard + filters -> `templates/results.html` + client JS filters
- Failure detail page -> `templates/detail.html`
- JSON full/per-failure exports -> `app.py` export routes + model serializers
- Sample reports -> `samples/*.html`
- Unit tests for parse/classify -> `tests/test_parser.py`, `tests/test_classifier.py`

---

## 15. Summary

The application is a rule-based, format-tolerant pytest failure analytics dashboard.
It is intentionally lightweight (Flask + BeautifulSoup + vanilla frontend), easy to run locally, and extensible for additional report formats and persistence backends.

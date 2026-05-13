# Failed Test Analyzer
## Super Simple and Complete Project Guide

This guide is written in very easy language.
It explains everything about the project from start to end.
If you know basic Python, you can understand this project fully.

---

## 1. What Is This Project?

Imagine you have a class test report.
Some students passed, some failed.
Now imagine this is for computer tests (automated tests).

This app does the same kind of checking:
- It reads a **pytest HTML report file**.
- It finds only the tests that **failed** or had **errors**.
- It reads details like:
  - test name
  - how long it took
  - traceback (error story)
  - logs (extra messages)
- It decides what kind of failure it is.
- It shows all this in a web dashboard.
- It can also give data in JSON format.

Project name: **Failed Test Analyzer**

---

## 2. What Problem Does It Solve?

When a big test run fails, reports can be huge.
Reading each failure one by one is slow.

This tool helps by:
- showing only failed/error tests
- grouping failures by category
- giving confidence score
- making it easy to filter and inspect

So debugging is faster.

---

## 3. Main Features

1. Upload one pytest-html report (`.html`).
2. Parse failed/error test cases.
3. Extract:
   - duration
   - traceback
   - captured logs
4. Classify each failure using fixed rules.
5. Show results in a table dashboard with filters.
6. Show one detailed page per failure.
7. Export full analysis JSON.
8. Export one-failure JSON.
9. Includes sample reports and unit tests.

---

## 4. Libraries Used (and Why)

### 4.1 Flask
File dependency: `Flask==3.0.3`

Why:
- Builds the web app.
- Creates routes like `/upload`, `/results/...`.
- Renders HTML templates.

In simple words:
Flask is the **shopkeeper** that receives requests and sends pages.

### 4.2 BeautifulSoup
File dependency: `beautifulsoup4==4.12.3`

Why:
- Reads and navigates HTML report files.
- Finds tags like `<tr>`, `<div class="traceback">`, etc.

In simple words:
BeautifulSoup is the **magnifying glass** used to inspect the HTML page.

### 4.3 pytest
File dependency: `pytest==8.3.2`

Why:
- Runs automated unit tests.
- Verifies parser and classifier work correctly.

In simple words:
pytest is the **teacher** checking whether our code answers are correct.

### 4.4 Python Standard Library
The project also uses built-in Python modules:
- `dataclasses`: clean data objects
- `uuid`: unique analysis IDs
- `threading.Lock`: safe shared memory access
- `re`: regex text matching for rules

---

## 5. Folder and File Tour

### Main files
- `app.py`
  - Web routes (upload page, results page, details page, JSON exports)

### Core package
- `failed_test_analyzer/models.py`
  - Data structures used everywhere
- `failed_test_analyzer/parser.py`
  - Reads report HTML and extracts failures
- `failed_test_analyzer/classifier.py`
  - Rule-based category + confidence
- `failed_test_analyzer/analysis.py`
  - Connects parser + classifier
- `failed_test_analyzer/storage.py`
  - Saves analysis in memory

### UI files
- `templates/base.html`
- `templates/upload.html`
- `templates/results.html`
- `templates/detail.html`
- `static/style.css`

### Test files
- `tests/test_parser.py`
- `tests/test_classifier.py`
- `tests/conftest.py`

### Sample input reports
- `samples/pytest_report_sample_1.html`
- `samples/pytest_report_sample_2.html`
- `samples/report_assertion_failed.html`
- `samples/report_ui_a_table_rows.html`
- `samples/report_ui_b_card_layout.html`
- `samples/report_ui_c_mixed_tables_tabs.html`

---

## 6. Big Picture: How the App Works

Think of a factory line:

1. User uploads report.
2. Parser reads report and picks failures.
3. Classifier labels each failure type.
4. Store keeps result in memory.
5. Dashboard shows all failures.
6. User opens details or downloads JSON.

That is the full flow.

---

## 7. Web Routes Explained (Very Clearly)

All routes are in `app.py`.

### `GET /`
- Opens upload page.
- Shows file chooser.

### `POST /upload`
- Receives uploaded HTML file.
- Decodes text from file bytes.
- Runs `analyze_pytest_html(...)`.
- Saves report in memory store.
- Redirects to `/results/<analysis_id>`.

### `GET /results/<analysis_id>`
- Loads saved analysis.
- Builds category and status filter options.
- Renders results table page.

### `GET /results/<analysis_id>/failure/<failure_id>`
- Opens detail page for one failure.
- Shows traceback and logs.

### `GET /results/<analysis_id>/export.json`
- Returns full analysis JSON.

### `GET /results/<analysis_id>/failure/<failure_id>.json`
- Returns one failure JSON.

---

## 8. Data Models (Like Small Boxes of Data)

In `models.py`, we have 4 dataclasses.

### 8.1 `ParsedFailure`
Stores raw extracted failure info:
- `failure_id`
- `status`
- `test_name`
- `duration_seconds`
- `traceback`
- `captured_logs`
- `raw_snippet`

### 8.2 `ClassificationResult`
Stores classification result:
- `category`
- `confidence`
- `matched_rules`

### 8.3 `FailureAnalysis`
Combines:
- one `ParsedFailure`
- one `ClassificationResult`

### 8.4 `AnalysisReport`
Top-level object:
- `analysis_id`
- `source_filename`
- `total_tests_seen`
- `total_failures`
- list of `FailureAnalysis`

All have `to_dict()` so they can become JSON.

---

## 9. Parser Deep Explanation (Most Important Part)

Parser file: `failed_test_analyzer/parser.py`

Main function:
- `parse_pytest_html_report(html_content)`

It returns:
- list of failures
- total tests seen

### 9.1 Why parsing is hard
Different reports can have different HTML layouts.
Some keep details in table rows.
Some keep details in separate cards.
Some keep details in tabs and anchor blocks.

So parser must support many patterns.

### 9.2 Status normalization
Function: `_normalize_status(raw)`

Converts many words into standard words:
- fail/failed -> `failed`
- err/error -> `error`
- pass/passed -> `passed`
- skip/skipped -> `skipped`

This keeps logic clean.

### 9.3 Duration parsing
Function: `_parse_duration(text)`

Handles:
- `12.02`
- `12.02s`
- `300ms`

Returns seconds as float.

### 9.4 Text collection helper
Function: `_text_from_candidates(container, selectors)`

Given CSS selectors, it:
- finds matching nodes
- gets clean text
- avoids duplicates
- joins into one string

### 9.5 Traceback and logs split helper
Function: `_split_traceback_and_logs(detail_text)`

Some reports put traceback + logs in one block.
This function checks for `LOG:` marker and splits into:
- traceback part
- logs part

### 9.6 Row status detection
Function: `_status_from_row(row)`

It checks:
- row CSS classes (`failed`, `error`)
- status text in table cells
- status badges (`PASS`, `FAIL`, `ERROR`)

It also ignores header rows that have no `<td>`.

### 9.7 Layouts currently supported

#### Layout A: standard pytest row + detail sibling rows
- failure in `<tr class="failed">`/`<tr class="error">`
- details in nearby rows or `pre` blocks

#### Layout B: detached detail blocks with `data-test`
- traceback/log sections outside main table
- linked using matching test name keys

#### Layout C: card layout (`data-nodeid`)
- summary in grid
- details in `.card[data-nodeid]`
- `.mono` blocks inside card

#### Layout D: mixed table + tab anchors
- result rows have links like `href="#tc2"`
- full details in `<div id="tc2" class="mono">...`

#### Layout E: data-status grid fallback
- if no failures parsed from tables, uses `[data-status]` blocks

### 9.8 Final parser output
For every failure row found, parser creates a `ParsedFailure` object.

---

## 10. Classifier Deep Explanation

Classifier file: `failed_test_analyzer/classifier.py`

Main function:
- `classify_failure(failure)`

It uses deterministic rules (regex patterns).
No machine learning model is used.

### 10.1 Categories supported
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

### 10.2 Rule format
Each rule has:
- category
- base confidence
- positive patterns
- negative patterns (optional)

### 10.3 How it decides
1. Build searchable text from traceback/logs/raw snippet/status.
2. First do special auth check for `401`, `403`, `token expired`, etc.
3. Go through rules in order.
4. First matching rule wins.
5. Apply special confidence adjustments.
6. If nothing matches and duration is very high (>120s), mark flaky suspect.
7. Else mark unknown.

### 10.4 Why confidence is deterministic
Confidence is set by rule values and some adjustments.
So same input always gives same output.

---

## 11. Analysis Orchestrator

File: `failed_test_analyzer/analysis.py`

Function: `analyze_pytest_html(html_content, source_filename)`

It does three steps:
1. parse failures
2. classify each failure
3. return one `AnalysisReport`

It also generates unique `analysis_id` using UUID.

---

## 12. Storage Explained

File: `failed_test_analyzer/storage.py`

Class: `InMemoryAnalysisStore`

It stores reports in a dictionary in RAM.
- key: `analysis_id`
- value: `AnalysisReport`

Uses `threading.Lock` for safe access.

Important limitation:
- Data disappears when app restarts.

---

## 13. Frontend Pages Explained

### 13.1 `upload.html`
- File input + submit button.
- User picks report HTML and uploads.

### 13.2 `results.html`
- Shows summary numbers.
- Displays failure table.
- Adds client-side filter controls.

Filters:
- Category
- Status
- Min confidence
- Test name search

Filtering is done with plain JavaScript by hiding/showing rows.

### 13.3 `detail.html`
- Shows one failure.
- Displays full traceback and full captured logs.
- Links to one-failure JSON export.

### 13.4 `style.css`
- Basic styling for cards, table, forms, and code blocks.

---

## 14. JSON Output Structure

### 14.1 Full export
Route:
- `/results/<analysis_id>/export.json`

Contains:
- report metadata
- full failure list
- each failure + its classification

### 14.2 Single failure export
Route:
- `/results/<analysis_id>/failure/<failure_id>.json`

Contains:
- report identifiers
- one failure analysis object

---

## 15. Testing (How We Prove It Works)

### 15.1 Parser tests
In `tests/test_parser.py`, tests verify:
- standard layout parsing
- data-test detail extraction
- UI B card layout parsing
- UI C mixed tab/table parsing
- durations and totals

### 15.2 Classifier tests
In `tests/test_classifier.py`, tests verify:
- UI locator rule
- API failure rule
- auth precedence rule
- flaky fallback rule
- unknown fallback

### 15.3 Import reliability
`tests/conftest.py` adds project root to `sys.path` so imports work reliably.

---

## 16. How to Run the Project

1. Open terminal in project folder.
2. Create virtual environment:
   - `python3 -m venv .venv`
3. Activate it:
   - `source .venv/bin/activate`
4. Install dependencies:
   - `pip install -r requirements.txt`
5. Run app:
   - `flask --app app.py run`
6. Open browser:
   - `http://127.0.0.1:5000`

---

## 17. How to Run Tests

- `pytest -q`

If pytest import errors happen, make sure you run from project root and venv is active.

---

## 18. Real-Life Example Walkthrough

Suppose you upload a report with this failure:
- test: `tests/test_cart.py::test_click_checkout`
- traceback includes `ElementClickInterceptedException`
- logs show retries

What app does:
1. Parser sees status `FAIL` -> normalized to `failed`.
2. Parser extracts traceback and logs from detail section.
3. Classifier sees `click intercepted` pattern.
4. Category becomes `UI_INTERACTABILITY`.
5. Confidence becomes high (rule-based).
6. Dashboard row shows this failure.
7. Detail page shows full traceback/logs.
8. JSON export includes same information.

---

## 19. Current Limitations (Honest Section)

1. Storage is only in memory.
2. No user login/auth system.
3. Very unusual custom report HTML may still need new parser selectors.
4. Confidence is not ML probability; it is fixed rule confidence.

---

## 20. How to Improve in Future

1. Add database (SQLite/PostgreSQL) for persistent history.
2. Add CSV and Excel export.
3. Add trend dashboard across multiple runs.
4. Add ownership mapping (which team owns which failure).
5. Add smarter scoring using weighted rule hits.

---

## 21. Quick Glossary

- **pytest**: Python testing framework.
- **pytest-html report**: HTML file containing test run results.
- **traceback**: error path showing where failure happened.
- **log**: debug/info/warn/error text printed during test run.
- **parser**: code that reads and extracts data from input text/HTML.
- **classifier**: code that labels failure type.
- **JSON**: structured text data format.

---

## 22. Final Summary in One Paragraph

Failed Test Analyzer is a Python Flask web app that reads pytest HTML reports, extracts failed/error tests, parses traceback and logs even across multiple report layouts, classifies each failure into deterministic categories with confidence scores, and shows results in a filterable dashboard with detailed pages and JSON exports. The code is organized into clear modules (parser, classifier, models, analysis, storage), tested with pytest, and designed to be easy to run and extend.


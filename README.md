# Failed Test Analyzer

A web app for analyzing self-contained `pytest-html` reports.

## Features

- Upload a `pytest-html` report (`.html`).
- Parse failed/error tests and extract:
  - test name
  - status
  - duration
  - traceback
  - captured logs
- Deterministic failure classification with confidence score:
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
- Dashboard with filters (category, status, minimum confidence, test name search).
- Failure detail page.
- JSON export:
  - full analysis
  - per-failure
- Includes sample reports and unit tests.

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app run
```

Open: <http://127.0.0.1:5000>

## Test

```bash
pytest
```

## Samples

- `samples/pytest_report_sample_1.html`
- `samples/pytest_report_sample_2.html`

## Notes

The parser is designed for common `pytest-html` structures and handles row + sibling detail blocks typically found in self-contained reports.

from failed_test_analyzer.classifier import classify_failure
from failed_test_analyzer.models import ParsedFailure


def _failure(name: str, traceback: str, logs: str = "", duration: float | None = 1.0) -> ParsedFailure:
    return ParsedFailure(
        failure_id="f1",
        status="failed",
        test_name=name,
        duration_seconds=duration,
        traceback=traceback,
        captured_logs=logs,
        raw_snippet="",
    )


def test_classifies_ui_locator() -> None:
    failure = _failure(
        "tests/ui/test_checkout.py::test_button",
        'NoSuchElementException: Unable to locate element: [id="checkout"]',
    )

    result = classify_failure(failure)

    assert result.category == "UI_LOCATOR"
    assert result.confidence >= 0.9


def test_classifies_api_failure() -> None:
    failure = _failure(
        "tests/api/test_orders.py::test_create",
        "requests.exceptions.HTTPError: 500 Server Error",
        "response status code 500",
    )

    result = classify_failure(failure)

    assert result.category == "API_FAILURE"
    assert result.confidence >= 0.85


def test_prefers_auth_session_over_generic_api() -> None:
    failure = _failure(
        "tests/auth/test_refresh.py::test_refresh",
        "AssertionError: expected 200 but got 401 Unauthorized",
        "token expired",
    )

    result = classify_failure(failure)

    assert result.category == "AUTH_SESSION"
    assert result.confidence >= 0.9


def test_falls_back_to_flaky_on_long_unknown() -> None:
    failure = _failure(
        "tests/misc/test_random.py::test_eventual",
        "Unhandled issue with no obvious marker",
        "",
        duration=180.0,
    )

    result = classify_failure(failure)

    assert result.category == "FLAKY_SUSPECT"
    assert result.confidence == 0.65


def test_unknown_when_no_rules_match() -> None:
    failure = _failure(
        "tests/misc/test_unknown.py::test_unknown",
        "Something odd happened",
        duration=5.0,
    )

    result = classify_failure(failure)

    assert result.category == "UNKNOWN"
    assert result.confidence == 0.5

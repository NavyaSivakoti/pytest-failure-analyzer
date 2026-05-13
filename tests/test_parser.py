from pathlib import Path

from failed_test_analyzer.parser import parse_pytest_html_report


def _load_sample(name: str) -> str:
    return Path("samples", name).read_text(encoding="utf-8")


def test_parse_extracts_failures_and_logs_sample_1() -> None:
    html = _load_sample("pytest_report_sample_1.html")

    failures, total = parse_pytest_html_report(html)

    assert total == 3
    assert len(failures) == 2

    first = failures[0]
    assert first.status == "failed"
    assert "test_checkout_button_click" in first.test_name
    assert first.duration_seconds == 8.22
    assert "NoSuchElementException" in first.traceback
    assert "locator=checkout-btn" in first.captured_logs

    second = failures[1]
    assert second.status == "error"
    assert second.duration_seconds == 2.05
    assert "HTTPError" in second.traceback
    assert "status code 500" in second.captured_logs


def test_parse_extracts_multiple_failures_sample_2() -> None:
    html = _load_sample("pytest_report_sample_2.html")

    failures, total = parse_pytest_html_report(html)

    assert total == 2
    assert len(failures) == 2
    assert failures[0].duration_seconds == 121.4
    assert "session expired" in failures[0].captured_logs
    assert "StaleElementReferenceException" in failures[1].traceback


def test_parse_extracts_tracebacks_from_data_test_detail_blocks() -> None:
    html = _load_sample("report_assertion_failed.html")

    failures, total = parse_pytest_html_report(html)

    assert total == 15
    assert len(failures) == 15
    assert "NoSuchElementException" in failures[0].traceback
    assert "Retrying click(#checkout)" in failures[0].captured_logs


def test_parse_ui_b_card_layout_report() -> None:
    html = _load_sample("report_ui_b_card_layout.html")

    failures, total = parse_pytest_html_report(html)

    assert total == 4
    assert len(failures) == 2
    assert failures[0].test_name == "tests/test_checkout.py::test_checkout_payment"
    assert "TimeoutException" in failures[0].traceback
    assert "504 from /api/payment/init" in failures[0].captured_logs
    assert failures[1].test_name == "tests/test_search.py::test_stale_results_click"
    assert "StaleElementReferenceException" in failures[1].traceback


def test_parse_ui_c_mixed_tables_tabs_report() -> None:
    html = _load_sample("report_ui_c_mixed_tables_tabs.html")

    failures, total = parse_pytest_html_report(html)

    assert total == 6
    assert len(failures) == 3
    assert failures[0].test_name == "tests/test_cart.py::test_click_checkout"
    assert "ElementClickInterceptedException" in failures[0].traceback
    assert "Retrying click(#checkout)" in failures[0].captured_logs
    assert failures[1].test_name == "tests/test_upload.py::test_bad_xpath_selector"
    assert "InvalidSelectorException" in failures[1].traceback
    assert failures[2].status == "error"
    assert "SessionNotCreatedException" in failures[2].traceback

from __future__ import annotations

import uuid

from .classifier import classify_failure
from .models import AnalysisReport, FailureAnalysis
from .parser import parse_pytest_html_report


def analyze_pytest_html(html_content: str, source_filename: str) -> AnalysisReport:
    parsed_failures, total_tests_seen = parse_pytest_html_report(html_content)
    analyzed = [
        FailureAnalysis(failure=failure, classification=classify_failure(failure))
        for failure in parsed_failures
    ]

    return AnalysisReport(
        analysis_id=str(uuid.uuid4()),
        source_filename=source_filename,
        total_tests_seen=total_tests_seen,
        total_failures=len(analyzed),
        failures=analyzed,
    )

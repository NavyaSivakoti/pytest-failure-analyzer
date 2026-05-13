from __future__ import annotations

import re
from collections.abc import Sequence

from .models import ClassificationResult, ParsedFailure

CATEGORIES = (
    "UI_LOCATOR",
    "UI_TIMEOUT",
    "UI_STALE",
    "UI_INTERACTABILITY",
    "ASSERTION_FAILURE",
    "API_FAILURE",
    "AUTH_SESSION",
    "ENVIRONMENT",
    "TEST_DATA",
    "FLAKY_SUSPECT",
    "UNKNOWN",
)


RULES: list[tuple[str, float, tuple[str, ...], tuple[str, ...]]] = [
    (
        "UI_LOCATOR",
        0.95,
        (
            r"NoSuchElementException",
            r"Unable to locate element",
            r"locator",
            r"element not found",
            r"queryselector",
            r"css selector",
            r"xpath",
        ),
        (),
    ),
    (
        "UI_TIMEOUT",
        0.95,
        (
            r"TimeoutException",
            r"timed out",
            r"wait timed out",
            r"exceeded timeout",
            r"wait for",
        ),
        (),
    ),
    (
        "UI_STALE",
        0.96,
        (
            r"StaleElementReferenceException",
            r"stale element",
            r"element is not attached",
        ),
        (),
    ),
    (
        "UI_INTERACTABILITY",
        0.95,
        (
            r"ElementClickInterceptedException",
            r"ElementNotInteractableException",
            r"not interactable",
            r"click intercepted",
            r"other element would receive the click",
        ),
        (),
    ),
    (
        "ASSERTION_FAILURE",
        0.92,
        (
            r"AssertionError",
            r"assert .* == .*",
            r"E\s+assert",
            r"expected .* but got",
        ),
        (),
    ),
    (
        "API_FAILURE",
        0.9,
        (
            r"HTTPError",
            r"requests\.exceptions",
            r"status code\s*[45]\d\d",
            r"\b5\d\d\b",
            r"\b4\d\d\b",
            r"connection reset by peer",
            r"readtimeout",
        ),
        (),
    ),
    (
        "AUTH_SESSION",
        0.93,
        (
            r"401",
            r"403",
            r"unauthorized",
            r"forbidden",
            r"token expired",
            r"invalid token",
            r"session expired",
            r"login required",
        ),
        (),
    ),
    (
        "ENVIRONMENT",
        0.9,
        (
            r"ConnectionRefusedError",
            r"FileNotFoundError",
            r"DNS",
            r"Name or service not known",
            r"No space left on device",
            r"Permission denied",
            r"ModuleNotFoundError",
            r"ImportError",
        ),
        (),
    ),
    (
        "TEST_DATA",
        0.86,
        (
            r"KeyError",
            r"ValueError",
            r"data mismatch",
            r"invalid fixture",
            r"missing test data",
            r"index out of range",
            r"could not parse",
        ),
        (r"AssertionError",),
    ),
    (
        "FLAKY_SUSPECT",
        0.78,
        (
            r"intermittent",
            r"retry",
            r"passed on retry",
            r"race condition",
            r"random",
            r"nondeterministic",
            r"transient",
        ),
        (),
    ),
]


def _matches_all(patterns: Sequence[str], haystack: str) -> list[str]:
    matched: list[str] = []
    for pattern in patterns:
        if re.search(pattern, haystack, flags=re.IGNORECASE | re.DOTALL):
            matched.append(pattern)
    return matched


def classify_failure(failure: ParsedFailure) -> ClassificationResult:
    searchable = "\n".join(
        [
            failure.traceback,
            failure.captured_logs,
            failure.raw_snippet,
            failure.status,
        ]
    )
    searchable_with_name = "\n".join(
        [
            failure.test_name,
            failure.traceback,
            failure.captured_logs,
            failure.raw_snippet,
            failure.status,
        ]
    )

    # Prioritize explicit auth/session markers before generic assertion patterns.
    auth_markers = _matches_all(
        (
            r"\b401\b",
            r"\b403\b",
            r"unauthorized",
            r"forbidden",
            r"token expired",
            r"invalid token",
            r"session expired",
            r"login required",
        ),
        searchable,
    )
    if auth_markers:
        return ClassificationResult(
            category="AUTH_SESSION",
            confidence=0.94,
            matched_rules=auth_markers,
        )

    for category, confidence, positive_patterns, negative_patterns in RULES:
        haystack = searchable_with_name if category.startswith("UI_") else searchable
        positives = _matches_all(positive_patterns, haystack)
        negatives = _matches_all(negative_patterns, haystack)
        if positives and not negatives:
            adjusted_confidence = confidence

            if category in {"API_FAILURE", "AUTH_SESSION"}:
                if re.search(r"\b(401|403)\b", searchable):
                    category = "AUTH_SESSION"
                    adjusted_confidence = max(adjusted_confidence, 0.94)

            if category == "ASSERTION_FAILURE" and re.search(
                r"(?:UI|selenium|playwright|locator|element)", searchable, re.IGNORECASE
            ):
                adjusted_confidence = 0.84

            return ClassificationResult(
                category=category,
                confidence=round(min(adjusted_confidence, 0.99), 2),
                matched_rules=positives,
            )

    if failure.duration_seconds and failure.duration_seconds > 120:
        return ClassificationResult(
            category="FLAKY_SUSPECT",
            confidence=0.65,
            matched_rules=["duration>120s"],
        )

    return ClassificationResult(category="UNKNOWN", confidence=0.5, matched_rules=[])

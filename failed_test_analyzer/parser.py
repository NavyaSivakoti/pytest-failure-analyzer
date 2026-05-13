from __future__ import annotations

import re
from bs4 import BeautifulSoup, Tag

from .models import ParsedFailure

FAILURE_STATUSES = {"failed", "error"}
PASSING_STATUSES = {"passed", "pass", "skipped", "skip", "xfailed", "xpassed"}


def _normalize_status(raw: str) -> str:
    token = raw.strip().lower()
    if token in {"failed", "fail"}:
        return "failed"
    if token in {"error", "err"}:
        return "error"
    if token in {"passed", "pass"}:
        return "passed"
    if token in {"skipped", "skip"}:
        return "skipped"
    return ""


def _parse_duration(text: str) -> float | None:
    cleaned = text.strip().lower()
    if not cleaned:
        return None

    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(ms|s|sec|secs|seconds)?", cleaned)
    if not match:
        return None

    value = float(match.group(1))
    unit = match.group(2) or "s"
    if unit == "ms":
        return value / 1000.0
    return value


def _text_from_candidates(container: Tag, selectors: list[str]) -> str:
    parts: list[str] = []
    seen: set[int] = set()
    for selector in selectors:
        for node in container.select(selector):
            marker = id(node)
            if marker in seen:
                continue
            seen.add(marker)
            text = node.get_text("\n", strip=True)
            if text:
                parts.append(text)
    return "\n\n".join(parts).strip()


def _split_traceback_and_logs(detail_text: str) -> tuple[str, str]:
    text = detail_text.strip()
    if not text:
        return "", ""

    log_match = re.search(r"\nLOG:\s*\n", text, flags=re.IGNORECASE)
    if log_match:
        split_at = log_match.start()
        trace = text[:split_at].strip()
        logs = text[log_match.end() :].strip()
        return trace, logs

    if "traceback" in text.lower():
        return text, ""

    return "", text


def _status_from_row(row: Tag) -> str:
    if row.find("td") is None:
        return ""

    classes = {cls.lower() for cls in row.get("class", [])}
    if "failed" in classes:
        return "failed"
    if "error" in classes:
        return "error"

    for cell in row.find_all(["td", "th"]):
        status_text = _normalize_status(cell.get_text(" ", strip=True))
        if status_text:
            return status_text

    status_badge = row.select_one("[data-status], .status")
    if status_badge:
        status_text = _normalize_status(status_badge.get_text(" ", strip=True))
        if status_text:
            return status_text

    badge_classes = set()
    for node in row.select(".s-fail, .s-err, .s-pass, .s-skip"):
        badge_classes.update(cls.lower() for cls in node.get("class", []))
    if "s-fail" in badge_classes:
        return "failed"
    if "s-err" in badge_classes:
        return "error"
    if "s-pass" in badge_classes:
        return "passed"
    if "s-skip" in badge_classes:
        return "skipped"

    return ""


def parse_pytest_html_report(html_content: str) -> tuple[list[ParsedFailure], int]:
    soup = BeautifulSoup(html_content, "html.parser")
    result_rows = soup.select("tr")
    parsed: list[ParsedFailure] = []
    total_tests_seen = 0
    tracebacks_by_test: dict[str, str] = {}
    logs_by_test: dict[str, str] = {}

    for node in soup.select(
        ".traceback[data-test], .longrepr[data-test], .exception[data-test], .failure[data-test], pre[data-test]"
    ):
        if not isinstance(node, Tag):
            continue
        test_key = (node.get("data-test") or "").strip()
        if not test_key:
            continue
        text = node.get_text("\n", strip=True)
        if text:
            existing = tracebacks_by_test.get(test_key, "")
            tracebacks_by_test[test_key] = "\n\n".join(filter(None, [existing, text]))

    for node in soup.select(
        ".captured[data-test], .stdout[data-test], .stderr[data-test], .logs[data-test], .log[data-test], pre[data-test]"
    ):
        if not isinstance(node, Tag):
            continue
        test_key = (node.get("data-test") or "").strip()
        if not test_key:
            continue
        text = node.get_text("\n", strip=True)
        if text:
            existing = logs_by_test.get(test_key, "")
            logs_by_test[test_key] = "\n\n".join(filter(None, [existing, text]))

    for card in soup.select(".card[data-nodeid], [data-nodeid].card"):
        if not isinstance(card, Tag):
            continue
        test_key = (card.get("data-nodeid") or "").strip()
        if not test_key:
            continue
        monos = [node.get_text("\n", strip=True) for node in card.select(".mono") if node.get_text("\n", strip=True)]
        if monos:
            # Card layout: first mono is usually traceback, second mono usually logs.
            existing_tb = tracebacks_by_test.get(test_key, "")
            tracebacks_by_test[test_key] = "\n\n".join(filter(None, [existing_tb, monos[0]]))
            if len(monos) > 1:
                existing_logs = logs_by_test.get(test_key, "")
                logs_by_test[test_key] = "\n\n".join(filter(None, [existing_logs, "\n\n".join(monos[1:])]))

    detail_by_anchor: dict[str, str] = {}
    for node in soup.select(".mono[id]"):
        if not isinstance(node, Tag):
            continue
        anchor = (node.get("id") or "").strip()
        if anchor:
            detail_by_anchor[anchor] = node.get_text("\n", strip=True)

    global_log_text = _text_from_candidates(
        soup, [".captured", ".stdout", ".stderr", ".logs", ".log"]
    )

    for idx, row in enumerate(result_rows):
        if not isinstance(row, Tag):
            continue

        status = _status_from_row(row)
        row_classes = {cls.lower() for cls in row.get("class", [])}
        if status:
            total_tests_seen += 1
        elif row_classes.intersection(PASSING_STATUSES):
            total_tests_seen += 1

        if status not in FAILURE_STATUSES:
            continue

        test_name_cell = row.select_one("td.col-name") or row.select_one("td.test-name")
        if not test_name_cell:
            tds = row.find_all("td")
            test_name_cell = tds[1] if len(tds) > 1 else None

        duration_cell = row.select_one("td.col-duration") or row.select_one("td.duration")
        if not duration_cell:
            tds = row.find_all("td")
            duration_cell = tds[-1] if tds else None

        test_name = (
            test_name_cell.get_text(" ", strip=True)
            if test_name_cell
            else f"unknown_test_{idx + 1}"
        )
        if "::" not in test_name:
            for td in row.find_all("td"):
                text = td.get_text(" ", strip=True)
                if "::" in text:
                    test_name = text
                    break
        duration = _parse_duration(
            duration_cell.get_text(" ", strip=True) if duration_cell else ""
        )

        raw_fragments = [str(row)]

        traceback_text = _text_from_candidates(
            row,
            [
                ".traceback",
                ".longrepr",
                ".exception",
                ".failure",
                "td.col-links a",
            ],
        )
        if not traceback_text:
            traceback_text = _text_from_candidates(row, ["pre"])

        captured_logs = _text_from_candidates(
            row,
            [
                ".captured",
                ".stdout",
                ".stderr",
                ".logs",
                ".log",
                "pre",
            ],
        )

        sibling = row.find_next_sibling("tr")
        while sibling and isinstance(sibling, Tag):
            sibling_classes = {cls.lower() for cls in sibling.get("class", [])}
            if sibling_classes.intersection(
                {"failed", "error", "passed", "skipped", "xfailed", "xpassed"}
            ):
                break

            raw_fragments.append(str(sibling))
            sibling_traceback = _text_from_candidates(
                sibling,
                [
                    ".traceback",
                    ".longrepr",
                    ".exception",
                    ".failure",
                ],
            )
            sibling_logs = _text_from_candidates(
                sibling,
                [
                    ".captured",
                    ".stdout",
                    ".stderr",
                    ".logs",
                    ".log",
                ],
            )
            if not sibling_traceback:
                sibling_traceback = _text_from_candidates(sibling, ["pre"])
            if not sibling_logs:
                sibling_logs = _text_from_candidates(
                    sibling,
                    [".captured", ".stdout", ".stderr", ".logs", ".log", "pre"],
                )

            if sibling_traceback:
                if not traceback_text:
                    traceback_text = sibling_traceback
                else:
                    captured_logs = "\n\n".join(
                        filter(None, [captured_logs, sibling_traceback])
                    )
            if sibling_logs:
                captured_logs = "\n\n".join(filter(None, [captured_logs, sibling_logs]))

            sibling = sibling.find_next_sibling("tr")

        if not traceback_text:
            traceback_text = tracebacks_by_test.get(test_name, "")
        if not captured_logs:
            captured_logs = logs_by_test.get(test_name, "")

        detail_link = row.select_one('a[href^="#"]')
        if detail_link and isinstance(detail_link, Tag):
            href = detail_link.get("href", "").strip()
            if href.startswith("#"):
                detail_text = detail_by_anchor.get(href[1:], "")
                if detail_text:
                    detail_tb, detail_logs = _split_traceback_and_logs(detail_text)
                    if detail_tb and not traceback_text:
                        traceback_text = detail_tb
                    if detail_logs and not captured_logs:
                        captured_logs = detail_logs
                    if not traceback_text and not captured_logs:
                        # Keep backward-compatible behavior for unknown block formats.
                        traceback_text = detail_text
        if not captured_logs and global_log_text:
            captured_logs = global_log_text

        parsed.append(
            ParsedFailure(
                failure_id=f"failure_{len(parsed) + 1}",
                status=status,
                test_name=test_name,
                duration_seconds=duration,
                traceback=traceback_text,
                captured_logs=captured_logs,
                raw_snippet="\n".join(raw_fragments),
            )
        )

    if not parsed:
        grid_status_nodes = soup.select("[data-status]")
        for node in grid_status_nodes:
            if not isinstance(node, Tag):
                continue
            status = _normalize_status(node.get_text(" ", strip=True))
            if status:
                total_tests_seen += 1
            if status not in FAILURE_STATUSES:
                continue

            test_node = node.find_next_sibling()
            while test_node and isinstance(test_node, Tag) and not test_node.get("data-nodeid"):
                test_node = test_node.find_next_sibling()
            if not test_node or not isinstance(test_node, Tag):
                continue
            test_name = (test_node.get("data-nodeid") or test_node.get_text(" ", strip=True)).strip()

            duration_node = test_node.find_next_sibling()
            duration_seconds = _parse_duration(duration_node.get_text(" ", strip=True) if duration_node else "")

            traceback_text = tracebacks_by_test.get(test_name, "")
            captured_logs = logs_by_test.get(test_name, "") or global_log_text

            parsed.append(
                ParsedFailure(
                    failure_id=f"failure_{len(parsed) + 1}",
                    status=status,
                    test_name=test_name or f"unknown_test_{len(parsed) + 1}",
                    duration_seconds=duration_seconds,
                    traceback=traceback_text,
                    captured_logs=captured_logs,
                    raw_snippet=str(node),
                )
            )

    if total_tests_seen == 0:
        total_tests_seen = len(parsed)

    return parsed, total_tests_seen

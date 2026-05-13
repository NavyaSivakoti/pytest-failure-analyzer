from __future__ import annotations

from threading import Lock

from .models import AnalysisReport


class InMemoryAnalysisStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._items: dict[str, AnalysisReport] = {}

    def save(self, report: AnalysisReport) -> None:
        with self._lock:
            self._items[report.analysis_id] = report

    def get(self, analysis_id: str) -> AnalysisReport | None:
        with self._lock:
            return self._items.get(analysis_id)


store = InMemoryAnalysisStore()

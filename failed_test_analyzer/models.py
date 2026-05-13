from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ParsedFailure:
    failure_id: str
    status: str
    test_name: str
    duration_seconds: float | None
    traceback: str
    captured_logs: str
    raw_snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ClassificationResult:
    category: str
    confidence: float
    matched_rules: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class FailureAnalysis:
    failure: ParsedFailure
    classification: ClassificationResult

    def to_dict(self) -> dict[str, Any]:
        return {
            "failure": self.failure.to_dict(),
            "classification": self.classification.to_dict(),
        }


@dataclass
class AnalysisReport:
    analysis_id: str
    source_filename: str
    total_tests_seen: int
    total_failures: int
    failures: list[FailureAnalysis]

    def to_dict(self) -> dict[str, Any]:
        return {
            "analysis_id": self.analysis_id,
            "source_filename": self.source_filename,
            "total_tests_seen": self.total_tests_seen,
            "total_failures": self.total_failures,
            "failures": [item.to_dict() for item in self.failures],
        }

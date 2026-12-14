from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    task_id: str
    category: str
    prompt: str
    expected_output: str


@dataclass(frozen=True)
class EvaluationResult:
    task_id: str
    expected_output: str
    actual_output: str | None
    passed: bool
    duration_ms: float
    failure_reason: str | None = None
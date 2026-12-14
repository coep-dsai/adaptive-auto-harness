from .schemas import Task, EvaluationResult


def evaluate(
    task: Task,
    actual_output: str,
    duration_ms: float,
) -> EvaluationResult:

    passed = (
        actual_output.strip().casefold()
        == task.expected_output.strip().casefold()
    )

    return EvaluationResult(
        task_id=task.task_id,
        expected_output=task.expected_output,
        actual_output=actual_output,
        passed=passed,
        duration_ms=duration_ms,
        failure_reason=None if passed else "incorrect_output",
    )


def calculate_success_rate(
    results: list[EvaluationResult],
) -> float:

    if not results:
        return 0.0

    passed = sum(result.passed for result in results)

    return (passed / len(results)) * 100
import time

from .agent import MockAgent
from .evaluation import evaluate
from .schemas import Task, EvaluationResult


def run_experiment(
    tasks: list[Task],
    agent: MockAgent,
) -> list[EvaluationResult]:
    """Execute an agent against a collection of tasks."""

    results = []

    for task in tasks:

        start_time = time.perf_counter()

        try:
            actual_output = agent.run(task.prompt)

        except Exception as error:

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            result = EvaluationResult(
                task_id=task.task_id,
                expected_output=task.expected_output,
                actual_output=None,
                passed=False,
                duration_ms=duration_ms,
                failure_reason=f"agent_error: {error}",
            )

        else:

            duration_ms = (
                time.perf_counter() - start_time
            ) * 1000

            if not isinstance(actual_output, str):

                result = EvaluationResult(
                    task_id=task.task_id,
                    expected_output=task.expected_output,
                    actual_output=None,
                    passed=False,
                    duration_ms=duration_ms,
                    failure_reason="invalid_output_type",
                )

            else:

                result = evaluate(
                    task=task,
                    actual_output=actual_output,
                    duration_ms=duration_ms,
                )

        results.append(result)

        status = "PASS" if result.passed else "FAIL"

        print(f"[{status}] {task.task_id}")

    return results
import json
import time

from dataclasses import asdict
from pathlib import Path

from .agent import MockAgent
from .evaluation import evaluate, calculate_success_rate
from .loader import load_tasks
from .schemas import EvaluationResult


def run_experiment(
    dataset_path: str | Path,
) -> list[EvaluationResult]:
    """Run the mock agent against every task in a dataset."""

    tasks = load_tasks(dataset_path)
    agent = MockAgent()

    results = []

    print("=" * 45)
    print("       Adaptive Auto Harness v0.1")
    print("=" * 45)

    print(f"Dataset     : {dataset_path}")
    print(f"Agent       : {agent.__class__.__name__}")
    print(f"Total Tasks : {len(tasks)}")
    print()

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

            result = evaluate(
                task=task,
                actual_output=actual_output,
                duration_ms=duration_ms,
            )

        results.append(result)

        status = "PASS" if result.passed else "FAIL"

        print(f"[{status}] {task.task_id}")

    return results


def print_summary(results: list[EvaluationResult]) -> None:
    """Print evaluation summary."""

    total = len(results)
    passed = sum(result.passed for result in results)
    failed = total - passed

    success_rate = calculate_success_rate(results)

    total_duration = sum(
        result.duration_ms for result in results
    )

    print()
    print("-" * 45)
    print(f"Total Tasks    : {total}")
    print(f"Passed         : {passed}")
    print(f"Failed         : {failed}")
    print(f"Success Rate   : {success_rate:.2f}%")
    print(f"Agent Duration : {total_duration:.4f} ms")
    print("-" * 45)


def save_results(
    results: list[EvaluationResult],
    output_path: str | Path,
) -> None:
    """Save evaluation results as JSON."""

    path = Path(output_path)

    path.parent.mkdir(parents=True, exist_ok=True)

    report = {
        "total_tasks": len(results),
        "passed": sum(result.passed for result in results),
        "failed": sum(not result.passed for result in results),
        "success_rate": calculate_success_rate(results),
        "results": [
            asdict(result) for result in results
        ],
    }

    with path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print(f"\nResults saved to {path}")
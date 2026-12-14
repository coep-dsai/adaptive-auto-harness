import json

from dataclasses import asdict
from pathlib import Path

from .evaluation import calculate_success_rate
from .schemas import EvaluationResult, ExperimentMetadata


def calculate_metrics(
    results: list[EvaluationResult],
) -> dict:
    """Calculate aggregate experiment metrics."""

    total = len(results)

    passed = sum(
        result.passed for result in results
    )

    failed = total - passed

    total_duration = sum(
        result.duration_ms for result in results
    )

    average_duration = (
        total_duration / total if total else None
    )

    return {
        "total_tasks": total,
        "passed": passed,
        "failed": failed,
        "success_rate": calculate_success_rate(results),
        "total_duration_ms": total_duration,
        "average_duration_ms": average_duration,
    }


def print_summary(
    results: list[EvaluationResult],
) -> None:
    """Print a human-readable experiment summary."""

    metrics = calculate_metrics(results)

    print()
    print("-" * 50)
    print("EXPERIMENT SUMMARY")
    print("-" * 50)

    print(f"Total Tasks     : {metrics['total_tasks']}")
    print(f"Passed          : {metrics['passed']}")
    print(f"Failed          : {metrics['failed']}")
    print(f"Success Rate    : {metrics['success_rate']:.2f}%")

    print(
        f"Total Duration  : "
        f"{metrics['total_duration_ms']:.4f} ms"
    )

    average = metrics["average_duration_ms"]

    if average is not None:
        print(f"Average Latency : {average:.4f} ms")
    else:
        print("Average Latency : N/A")

    print("-" * 50)


def save_results(
    results: list[EvaluationResult],
    metadata: ExperimentMetadata,
    output_dir: str | Path,
) -> Path:
    """Save a structured experiment report."""

    directory = Path(output_dir)

    directory.mkdir(parents=True, exist_ok=True)

    output_path = directory / f"{metadata.run_id}.json"

    report = {
        "report_version": "1.0",
        "metadata": asdict(metadata),
        "metrics": calculate_metrics(results),
        "results": [
            asdict(result) for result in results
        ],
    }

    with output_path.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    return output_path
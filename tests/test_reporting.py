import json

import pytest

from auto_harness.reporting import (
    calculate_metrics,
    save_results,
)

from auto_harness.schemas import (
    EvaluationResult,
    ExperimentMetadata,
)


def create_results():

    return [
        EvaluationResult(
            task_id="task_001",
            expected_output="4",
            actual_output="4",
            passed=True,
            duration_ms=10.0,
        ),
        EvaluationResult(
            task_id="task_002",
            expected_output="6",
            actual_output="5",
            passed=False,
            duration_ms=20.0,
            failure_reason="incorrect_output",
        ),
    ]


def create_metadata():

    return ExperimentMetadata(
        run_id="test_run_001",
        experiment_name="unit_test",
        timestamp="2026-01-01T00:00:00+00:00",
        dataset_path="test.json",
        dataset_version="1.0",
        agent_name="MockAgent",
        harness_version="0.1.0",
    )


def test_calculate_metrics():

    metrics = calculate_metrics(create_results())

    assert metrics["total_tasks"] == 2
    assert metrics["passed"] == 1
    assert metrics["failed"] == 1
    assert metrics["success_rate"] == 50.0
    assert metrics["total_duration_ms"] == 30.0
    assert metrics["average_duration_ms"] == 15.0


def test_empty_metrics():

    metrics = calculate_metrics([])

    assert metrics["total_tasks"] == 0
    assert metrics["average_duration_ms"] is None


def test_save_results(tmp_path):

    output_path = save_results(
        results=create_results(),
        metadata=create_metadata(),
        output_dir=tmp_path,
    )

    assert output_path.exists()

    with output_path.open(encoding="utf-8") as file:
        report = json.load(file)

    assert report["metadata"]["run_id"] == "test_run_001"
    assert report["metrics"]["success_rate"] == 50.0
    assert len(report["results"]) == 2


def test_prevent_overwrite(tmp_path):

    save_results(
        create_results(),
        create_metadata(),
        tmp_path,
    )

    with pytest.raises(FileExistsError):

        save_results(
            create_results(),
            create_metadata(),
            tmp_path,
        )
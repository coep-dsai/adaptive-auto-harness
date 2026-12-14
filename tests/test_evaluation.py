from auto_harness.schemas import Task
from auto_harness.evaluation import (
    evaluate,
    calculate_success_rate,
)


def create_task():
    return Task(
        task_id="test_001",
        category="arithmetic",
        prompt="What is 2 + 2?",
        expected_output="4",
    )


def test_correct_answer():
    task = create_task()

    result = evaluate(task, "4", 0.1)

    assert result.passed is True
    assert result.failure_reason is None


def test_incorrect_answer():
    task = create_task()

    result = evaluate(task, "5", 0.1)

    assert result.passed is False
    assert result.failure_reason == "incorrect_output"


def test_whitespace_handling():
    task = create_task()

    result = evaluate(task, "  4  ", 0.1)

    assert result.passed is True


def test_case_insensitive():
    task = Task(
        task_id="test_002",
        category="geography",
        prompt="Capital of India?",
        expected_output="New Delhi",
    )

    result = evaluate(task, "new delhi", 0.1)

    assert result.passed is True


def test_success_rate():
    task = create_task()

    results = [
        evaluate(task, "4", 0.1),
        evaluate(task, "5", 0.1),
    ]

    assert calculate_success_rate(results) == 50.0


def test_empty_results():
    assert calculate_success_rate([]) == 0.0
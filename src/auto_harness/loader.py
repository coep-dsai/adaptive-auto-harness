import json

from pathlib import Path

from .schemas import Task


def load_dataset(
    file_path: str | Path,
) -> tuple[str, list[Task]]:
    """Load a dataset and return its version and tasks."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Dataset not found: {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError("Dataset must be a JSON object")

    if not isinstance(data.get("tasks"), list):
        raise ValueError("Dataset must contain a tasks list")

    dataset_version = data.get("dataset_version")

    if dataset_version != "1.0":
        raise ValueError("Unsupported dataset version")

    tasks = []
    seen_ids = set()

    required_fields = {
        "task_id",
        "category",
        "prompt",
        "expected_output",
    }

    for index, item in enumerate(data["tasks"]):

        if not isinstance(item, dict):
            raise ValueError(
                f"Task at index {index} must be an object"
            )

        if set(item) != required_fields:
            raise ValueError(
                f"Invalid task fields at index {index}"
            )

        for field in required_fields:
            value = item[field]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"Invalid {field} at task index {index}"
                )

        task = Task(**item)

        if task.task_id in seen_ids:
            raise ValueError(
                f"Duplicate task ID: {task.task_id}"
            )

        seen_ids.add(task.task_id)
        tasks.append(task)

    return dataset_version, tasks


def load_tasks(file_path: str | Path) -> list[Task]:
    """Load tasks without returning dataset metadata."""

    _, tasks = load_dataset(file_path)

    return tasks
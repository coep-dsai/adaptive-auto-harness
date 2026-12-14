import json
from pathlib import Path

from .schemas import Task


def load_tasks(file_path: str | Path) -> list[Task]:
    """Load and validate tasks from a JSON dataset."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise ValueError("Invalid dataset format: missing tasks list")

    if data.get("dataset_version") != "1.0":
        raise ValueError("Unsupported dataset version")

    tasks = []
    seen_ids = set()

    for item in data["tasks"]:
        task = Task(**item)

        if task.task_id in seen_ids:
            raise ValueError(f"Duplicate task ID: {task.task_id}")

        seen_ids.add(task.task_id)
        tasks.append(task)

    return tasks
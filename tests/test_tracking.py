from datetime import datetime

from auto_harness.tracking import (
    generate_run_id,
    get_timestamp,
)


def test_run_ids_are_unique():

    first_id = generate_run_id()
    second_id = generate_run_id()

    assert first_id != second_id


def test_run_id_is_string():

    run_id = generate_run_id()

    assert isinstance(run_id, str)
    assert len(run_id) > 0


def test_timestamp_is_valid():

    timestamp = get_timestamp()

    parsed = datetime.fromisoformat(timestamp)

    assert parsed.tzinfo is not None
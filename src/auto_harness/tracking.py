from datetime import datetime, timezone
from uuid import uuid4


def generate_run_id() -> str:
    """Generate a unique experiment run identifier."""

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    unique_id = uuid4().hex[:8]

    return f"{timestamp}_{unique_id}"


def get_timestamp() -> str:
    """Return the current UTC timestamp in ISO 8601 format."""

    return datetime.now(timezone.utc).isoformat()
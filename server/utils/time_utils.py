"""Parse optional time values"""

from datetime import datetime, time


def parse_optional_time(value, field: str) -> time | None:
    """
    Parse an HH:MM string. None or empty string returns None.
    Raises ValueError if invalid.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if not isinstance(value, str):
        raise ValueError(f"Invalid {field} format. Use HH:MM.")
    try:
        return datetime.strptime(value.strip(), "%H:%M").time()
    except ValueError:
        raise ValueError(f"Invalid {field} format. Use HH:MM.") from None


def validate_times(start_time, end_time) -> None:
    if start_time is not None and end_time is not None and start_time >= end_time:
        raise ValueError("Start Time must be before End Time")

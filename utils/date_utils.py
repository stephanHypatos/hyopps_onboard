"""
Date utility functions
"""

from datetime import datetime, date
from typing import Optional, Union


def format_date(date_value: Optional[Union[str, date, datetime]], format_pattern: str = "%B %d, %Y") -> str:
    """
    Format a date value to string

    Args:
        date_value: Date to format (string, date, or datetime)
        format_pattern: Format pattern (default: "January 15, 2026")

    Returns:
        Formatted date string or empty string if None
    """
    if date_value is None:
        return ""

    if isinstance(date_value, str):
        # Try to parse string date
        try:
            date_value = datetime.strptime(date_value, "%Y-%m-%d").date()
        except ValueError:
            return date_value  # Return as-is if can't parse

    if isinstance(date_value, datetime):
        date_value = date_value.date()

    if isinstance(date_value, date):
        return date_value.strftime(format_pattern)

    return str(date_value)


def get_current_date(format_pattern: str = "%B %d, %Y") -> str:
    """Get current date formatted"""
    return datetime.now().strftime(format_pattern)


def parse_date(date_string: str, format_pattern: str = "%Y-%m-%d") -> Optional[date]:
    """
    Parse date string to date object

    Args:
        date_string: Date string to parse
        format_pattern: Expected format pattern

    Returns:
        Date object or None if parsing fails
    """
    if not date_string:
        return None

    try:
        return datetime.strptime(date_string, format_pattern).date()
    except ValueError:
        return None


def get_timestamp() -> str:
    """Get current timestamp for filenames"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")

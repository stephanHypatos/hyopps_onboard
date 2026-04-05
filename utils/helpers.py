"""
General utility helper functions
"""

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, List


def sanitize_filename(filename: str) -> str:
    """
    Sanitize string for use in filename

    Args:
        filename: String to sanitize

    Returns:
        Safe filename string
    """
    # Remove or replace unsafe characters
    safe = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Replace spaces with underscores
    safe = safe.replace(' ', '_')
    # Remove multiple consecutive underscores
    safe = re.sub(r'_+', '_', safe)
    # Trim underscores from start and end
    safe = safe.strip('_')
    return safe


def calculate_file_checksum(file_path: Path) -> str:
    """
    Calculate MD5 checksum of a file

    Args:
        file_path: Path to file

    Returns:
        MD5 checksum hex string
    """
    md5_hash = hashlib.md5()

    with open(file_path, 'rb') as f:
        for chunk in iter(lambda: f.read(4096), b""):
            md5_hash.update(chunk)

    return md5_hash.hexdigest()


def get_file_size(file_path: Path) -> int:
    """
    Get file size in bytes

    Args:
        file_path: Path to file

    Returns:
        File size in bytes
    """
    return file_path.stat().st_size


def format_list_as_bullets(items: List[str]) -> str:
    """
    Format list of strings as bulleted list

    Args:
        items: List of strings

    Returns:
        Formatted string with bullets
    """
    return "\n".join(f"• {item}" for item in items)


def format_list_as_numbered(items: List[str]) -> str:
    """
    Format list of strings as numbered list

    Args:
        items: List of strings

    Returns:
        Formatted string with numbers
    """
    return "\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


def dict_to_formatted_string(data: Dict[str, Any], indent: int = 0) -> str:
    """
    Format dictionary as readable string

    Args:
        data: Dictionary to format
        indent: Indentation level

    Returns:
        Formatted string
    """
    lines = []
    prefix = "  " * indent

    for key, value in data.items():
        if isinstance(value, dict):
            lines.append(f"{prefix}{key}:")
            lines.append(dict_to_formatted_string(value, indent + 1))
        elif isinstance(value, list):
            lines.append(f"{prefix}{key}: {', '.join(str(v) for v in value)}")
        else:
            lines.append(f"{prefix}{key}: {value}")

    return "\n".join(lines)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to maximum length

    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated

    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix

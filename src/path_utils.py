from __future__ import annotations


def safe_path_component(value: str, default: str = "exam") -> str:
    """Return a filesystem-safe path component."""
    sanitized = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in value.strip())
    sanitized = sanitized.strip("_")
    return sanitized or default

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.utils import timezone


def get_setting(name: str, default: Any) -> Any:
    return getattr(settings, name, default)


def get_int_setting(name: str, default: int, minimum: int = 1) -> int:
    value = int(get_setting(name, default))
    return max(value, minimum)


def get_float_setting(name: str, default: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    value = float(get_setting(name, default))
    return min(max(value, minimum), maximum)


def duration_to_seconds(duration: timedelta | None, default_seconds: int) -> float:
    if duration is None:
        return float(default_seconds)
    return max(duration.total_seconds(), 0.0)


def elapsed_time(started_at, completed_at=None) -> timedelta:
    completed = completed_at or timezone.now()
    return completed - started_at

"""Time utilities for 5-minute tick based simulation."""


def tick_to_minutes(tick: int, dt_min: int) -> int:
    """Convert tick index to minutes since midnight."""
    return tick * dt_min


def minutes_to_hhmm(total_min: int) -> str:
    """Convert minutes since midnight to HH:MM format."""
    hh = total_min // 60
    mm = total_min % 60
    return f"{hh:02d}:{mm:02d}"


def tick_to_hhmm(tick: int, dt_min: int) -> str:
    """Convert tick index directly to HH:MM string."""
    return minutes_to_hhmm(tick_to_minutes(tick, dt_min))


def is_tick_in_window(tick: int, dt_min: int, start_hhmm: str, end_hhmm: str) -> bool:
    """Check if tick timestamp is within [start, end) window in same day."""
    start_h, start_m = map(int, start_hhmm.split(":"))
    end_h, end_m = map(int, end_hhmm.split(":"))

    current_min = tick_to_minutes(tick, dt_min)
    start_min = start_h * 60 + start_m
    end_min = end_h * 60 + end_m
    return start_min <= current_min < end_min

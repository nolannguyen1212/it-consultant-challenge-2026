from datetime import date, datetime

from lookout.shared.model import DeliveryWindow


def short_day(value: date) -> str:
    return f"{value:%a} {value.day} {value:%b}"


def day_and_time(value: datetime) -> str:
    return f"{short_day(value.date())} {value:%H:%M}"


def long_day(value: date) -> str:
    return f"{value:%A} {value.day} {value:%b}"


def window_label(window: DeliveryWindow) -> str:
    return f"{window.start:%H:%M}–{window.end:%H:%M}"

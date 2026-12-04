from datetime import date, timedelta


def weekdays_between(start: date, end: date):
    """Yield every Monday-Friday date from start to end (inclusive)."""
    current = start
    while current <= end:
        if current.weekday() < 5:
            yield current
        current += timedelta(days=1)

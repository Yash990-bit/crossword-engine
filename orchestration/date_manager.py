from __future__ import annotations

from datetime import date, timedelta


def validate_training_dates(dates: list[date]) -> None:
    if len(dates) != 5:
        raise ValueError(f"Expected exactly 5 training dates, got {len(dates)}")
    if len(set(dates)) != 5:
        raise ValueError("All 5 training dates must be distinct")


def validate_final_dates(
    final_dates: list[date],
    training_dates: list[date],
    submission_date: date,
) -> None:
    if len(final_dates) != 3:
        raise ValueError(f"Expected exactly 3 final dates, got {len(final_dates)}")
    if len(set(final_dates)) != 3:
        raise ValueError("All 3 final dates must be distinct")
    overlap = set(final_dates) & set(training_dates)
    if overlap:
        raise ValueError(f"Final dates must not overlap training dates: {sorted(d.isoformat() for d in overlap)}")
    day_before = submission_date - timedelta(days=1)
    if day_before not in final_dates:
        raise ValueError(
            f"Final dates must include submission_date - 1 day ({day_before.isoformat()})"
        )

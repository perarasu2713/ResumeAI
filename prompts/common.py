"""Shared prompt helpers."""

from datetime import date


def today_text():
    """Today's date for prompts, e.g. '10 December 2026'.

    AI models do not know the current date. Without it they may call
    recent dates "in the future", as seen in Day 1 testing.
    """

    return date.today().strftime("%d %B %Y").lstrip("0")


def date_context():
    return (
        f"TODAY'S DATE: {today_text()}. Treat every date on or before "
        "today as past or current, never as a future date."
    )

"""
Live Gemini connection check.

Skipped by default. Run it on purpose with:
    python -m pytest -m live tests/test_gemini_connection.py -v -s
"""

import pytest

from services.gemini_service import check_gemini_connection


@pytest.mark.live
def test_live_gemini_connection():

    response = check_gemini_connection()

    print("\nGemini response:", response)

    assert "working" in response.lower()

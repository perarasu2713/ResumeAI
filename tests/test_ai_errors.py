"""Offline tests for user-friendly error messages."""

import pytest
from google.genai import errors

from services.ai_errors import AIServiceError, friendly_error_message


def _api_error(code):
    return errors.APIError(code, {"error": {"code": code, "message": "x"}})


@pytest.mark.parametrize(
    "code, expected_phrase",
    [
        (429, "usage limit"),
        (503, "overloaded"),
        (401, "authentication"),
        (403, "permission"),
        (404, "not found"),
    ],
)
def test_api_errors_map_to_friendly_messages(code, expected_phrase):

    assert expected_phrase in friendly_error_message(_api_error(code))


def test_ai_service_error_keeps_its_user_message():

    error = AIServiceError("Clear message", technical_detail="secret detail")

    assert friendly_error_message(error) == "Clear message"


def test_validation_errors_are_shown_as_written():

    assert friendly_error_message(ValueError("Upload a PDF.")) == "Upload a PDF."


def test_unknown_errors_hide_technical_details():

    message = friendly_error_message(RuntimeError("Traceback: secret internals"))

    assert "secret" not in message
    assert "try again" in message

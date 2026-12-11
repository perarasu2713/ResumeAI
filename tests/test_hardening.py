"""Tests for Milestone 7 safeguards: usage limits, crash guard, config banner."""

import pytest
from streamlit.testing.v1 import AppTest

from services import usage_limiter
from services.ai_errors import AIServiceError


# ---------- usage limiter ----------

def test_limiter_counts_requests_and_blocks_at_the_limit(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "3")
    monkeypatch.setenv("AI_COOLDOWN_SECONDS", "0")
    state = {}

    for _ in range(3):
        usage_limiter.check_and_record(state)

    assert usage_limiter.remaining(state) == 0

    with pytest.raises(AIServiceError, match="all 3 AI requests"):
        usage_limiter.check_and_record(state)


def test_cooldown_blocks_rapid_repeat_requests(monkeypatch):

    monkeypatch.setenv("AI_COOLDOWN_SECONDS", "3")
    state = {}

    usage_limiter.check_and_record(state, now=100.0)

    with pytest.raises(AIServiceError, match="wait a few seconds"):
        usage_limiter.check_and_record(state, now=101.0)

    usage_limiter.check_and_record(state, now=104.0)
    assert state[usage_limiter.COUNT_KEY] == 2


def test_zero_means_unlimited(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "0")
    monkeypatch.setenv("AI_COOLDOWN_SECONDS", "0")
    state = {}

    for _ in range(100):
        usage_limiter.check_and_record(state)

    assert usage_limiter.remaining(state) is None


def test_invalid_settings_fall_back_to_defaults(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "lots")

    assert usage_limiter.session_limit() == usage_limiter.DEFAULT_SESSION_LIMIT


def test_no_limit_outside_streamlit():
    """Scripts and live tests are never blocked."""

    for _ in range(100):
        usage_limiter.check_and_record()


def test_blocked_request_never_reaches_gemini(monkeypatch):

    from services import gemini_service

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def blocked():
        raise AIServiceError("limit reached")

    called = []
    monkeypatch.setattr(gemini_service, "check_and_record", blocked)
    monkeypatch.setattr(gemini_service.genai, "Client", lambda api_key: called.append(1))

    with pytest.raises(AIServiceError):
        gemini_service.generate_text("prompt")

    assert called == []


# ---------- app-level safeguards ----------

def test_page_crash_shows_friendly_message(monkeypatch):

    import modules.dashboard

    def broken():
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(modules.dashboard, "render_dashboard", broken)

    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()

    assert not app.exception
    errors = " ".join(e.value for e in app.error)
    assert "Something went wrong on this page" in errors
    assert "secret internal detail" not in errors


def test_missing_api_key_shows_configuration_banner(monkeypatch):

    from config import settings

    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setattr(settings, "_read_streamlit_secret", lambda name: "")

    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()

    assert any("GEMINI_API_KEY" in w.value for w in app.warning)


def test_sidebar_shows_remaining_requests(monkeypatch):

    monkeypatch.setenv("AI_SESSION_LIMIT", "40")

    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state[usage_limiter.COUNT_KEY] = 5
    app.run()

    bodies = " ".join(element.proto.body for element in app.sidebar.get("html"))
    assert "<b>35</b> of 40" in bodies


def test_import_panel_stays_open_inline_not_in_a_popover():
    """Phones close pop-ups when the file picker opens, so uploads use an inline panel."""
    app = AppTest.from_file("app.py", default_timeout=30)
    app.session_state["nav_page"] = "Personal Information"
    app.run()

    app.button(key="pf_import_toggle").click().run()
    assert not app.exception
    assert app.session_state["pf_panel"] == "import"
    assert app.button(key="pf_import_go").disabled  # nothing uploaded yet

    app.run()  # a rerun (as after choosing a file) keeps the panel open
    assert app.session_state["pf_panel"] == "import"

    app.button(key="pf_import_close").click().run()
    assert app.session_state["pf_panel"] is None


def test_dashboard_import_button_opens_the_upload_panel():
    app = AppTest.from_file("app.py", default_timeout=30)
    app.run()
    app.button(key="hero_import").click().run()
    assert not app.exception
    assert app.session_state["nav_page"] == "Personal Information"
    assert app.session_state["pf_panel"] == "import"


def test_resume_type_is_detected_from_contents_when_phone_hides_the_name():
    from io import BytesIO
    from docx import Document
    from reportlab.pdfgen import canvas
    from services.resume_parser import detect_resume_kind, extract_resume_text

    pdf = BytesIO(); c = canvas.Canvas(pdf); c.drawString(100, 750, "Aarav Sharma Python Developer"); c.save()
    doc = BytesIO(); d = Document(); d.add_paragraph("Aarav Sharma Python Developer"); d.save(doc)

    assert detect_resume_kind("Resume", pdf.getvalue()) == "pdf"
    assert detect_resume_kind("document:1234", doc.getvalue()) == "docx"
    assert detect_resume_kind("photo.jpg", b"\xff\xd8\xff\xe0 not a resume") is None

    class Upload:
        def __init__(self, name, data):
            self.name, self._data = name, data

        def getvalue(self):
            return self._data

    assert "Aarav Sharma" in extract_resume_text(Upload("Resume", pdf.getvalue()))
    assert "Aarav Sharma" in extract_resume_text(Upload("Resume", doc.getvalue()))
    with pytest.raises(ValueError, match="PDF or Word"):
        extract_resume_text(Upload("photo.jpg", b"\xff\xd8\xff\xe0 not a resume"))
    with pytest.raises(ValueError, match=r"\.doc"):
        extract_resume_text(Upload("old.doc", b"\xd0\xcf\x11\xe0 old word"))

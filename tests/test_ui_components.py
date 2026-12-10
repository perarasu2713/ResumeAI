"""Security tests: user and AI text must never become HTML."""

from components import ui


def test_clean_escapes_html():

    assert ui.clean("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"


def test_pill_escapes_text_and_rejects_unknown_tone():

    html = ui.pill("<b>x</b>", tone="evil")

    assert "&lt;b&gt;" in html
    assert "rai-pill-neutral" in html

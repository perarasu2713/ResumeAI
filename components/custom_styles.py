"""
ResumeAI design system v2: professional, product-grade and accessible.

Patterns taken from leading resume products and SaaS design research:
- Zety / Resume Now: a bold brand hero band with white text, amber
  pill call-to-action buttons and a strip of headline numbers.
- Canva: calm editorial sections, icon-led feature lists, numbered
  "how it works" steps and one consistent action colour.
- Modern SaaS dashboards (Linear, Stripe, Vercel): restrained colour
  used for meaning, hierarchy from spacing and type weight, quiet
  navigation grouped by task, segmented tabs.
- WCAG 2.2 AA: 4.5:1 text contrast, visible keyboard focus,
  reduced motion respected.

Only appearance lives here. No widget keys, routing or logic change.
"""

import streamlit as st


COLORS = {
    "background": "#f6f7fb",
    "surface": "#ffffff",
    "border": "#e4e7ee",
    "primary": "#4f46e5",
    "primary_dark": "#4338ca",
    "success": "#0f9f8f",
    "warning": "#d97706",
    "danger": "#dc2626",
    "text": "#0f172a",
    "muted": "#5b6578",
}


_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    --bg: #f6f7fb;
    --surface: #ffffff;
    --surface-2: #f8f9fc;
    --surface-3: #f1f3f9;
    --border: #e4e7ee;
    --border-strong: #cfd5e2;
    --primary: #4f46e5;
    --primary-dark: #4338ca;
    --primary-soft: #eef0ff;
    --brand-a: #3730a3;
    --brand-b: #2563eb;
    --accent: #fbbf24;
    --accent-dark: #f59e0b;
    --success: #0f9f8f;
    --success-soft: #e7f7f5;
    --warning: #b45309;
    --warning-soft: #fff6e5;
    --danger: #dc2626;
    --text: #0f172a;
    --text-2: #334155;
    --muted: #5b6578;
    --radius: 16px;
    --radius-sm: 12px;
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
    --shadow-md: 0 1px 3px rgba(15, 23, 42, 0.06), 0 8px 20px -8px rgba(15, 23, 42, 0.12);
    --shadow-lg: 0 2px 6px rgba(15, 23, 42, 0.05), 0 24px 48px -16px rgba(15, 23, 42, 0.22);
    --ring: 0 0 0 3px rgba(79, 70, 229, 0.28);
}

/* ================= Base ================= */

html, body, .stApp, button, input, textarea, select {
    font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}

.stApp { background: var(--bg); color: var(--text); }

[data-testid="stHeader"] { background: transparent; }

.main .block-container,
[data-testid="stMainBlockContainer"] {
    max-width: 1240px;
    padding-top: 2.6rem;
    padding-bottom: 3rem;
}

h1, h2, h3, h4 {
    color: var(--text) !important;
    letter-spacing: -0.018em;
    font-weight: 700 !important;
}

p, li, label { color: var(--text-2); }

hr { border-color: var(--border) !important; }

a { color: var(--primary) !important; text-underline-offset: 3px; }

::selection { background: #dcdfff; }

/* ================= Sidebar ================= */

[data-testid="stSidebar"] {
    background: var(--surface);
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding-top: 0.4rem; }

[data-testid="stSidebar"] [role="radiogroup"] { gap: 1px; }

[data-testid="stSidebar"] [role="radiogroup"] > label {
    position: relative;
    width: 100%;
    padding: 8px 12px;
    border-radius: 10px;
    transition: background 0.15s ease;
    cursor: pointer;
}

[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child { display: none; }

[data-testid="stSidebar"] [role="radiogroup"] > label p {
    color: #475569 !important;
    font-weight: 500;
    font-size: 14px;
}

[data-testid="stSidebar"] [role="radiogroup"] > label:hover { background: var(--surface-3); }

[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
    background: var(--primary-soft);
    box-shadow: inset 3px 0 0 var(--primary);
}

[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) p {
    color: var(--primary-dark) !important;
    font-weight: 600;
}

[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:focus-visible) { box-shadow: var(--ring); }

/* Navigation group labels are generated in components/sidebar.py */

/* ================= Buttons ================= */

.stButton button p,
.stDownloadButton button p,
.stFormSubmitButton button p,
.stLinkButton a p,
[data-testid="stPopover"] button p { color: inherit !important; }

.stButton button,
.stDownloadButton button,
.stFormSubmitButton button,
.stLinkButton > a {
    border-radius: 999px;
    min-height: 42px;
    padding-left: 18px;
    padding-right: 18px;
    font-weight: 600;
    transition: background 0.15s ease, box-shadow 0.15s ease, transform 0.15s ease, border-color 0.15s ease;
}

.stButton button[kind="primary"],
.stFormSubmitButton button[kind="primaryFormSubmit"],
.stDownloadButton button[kind="primary"] {
    background: linear-gradient(135deg, var(--primary) 0%, var(--brand-b) 100%);
    border: 1px solid var(--primary-dark);
    color: #ffffff;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08), 0 6px 16px -6px rgba(79, 70, 229, 0.6);
}

.stButton button[kind="primary"]:hover,
.stFormSubmitButton button[kind="primaryFormSubmit"]:hover,
.stDownloadButton button[kind="primary"]:hover {
    background: linear-gradient(135deg, var(--primary-dark) 0%, #1d4ed8 100%);
    color: #ffffff;
    box-shadow: 0 2px 4px rgba(15, 23, 42, 0.08), 0 10px 22px -8px rgba(79, 70, 229, 0.7);
}

.stButton button[kind="secondary"],
.stDownloadButton button[kind="secondary"],
.stFormSubmitButton button[kind="secondaryFormSubmit"],
.stLinkButton > a {
    background: var(--surface);
    border: 1px solid var(--border-strong);
    color: var(--text-2);
    box-shadow: var(--shadow-sm);
}

.stButton button[kind="secondary"]:hover,
.stDownloadButton button[kind="secondary"]:hover,
.stLinkButton > a:hover {
    border-color: var(--primary);
    color: var(--primary-dark);
    background: var(--primary-soft);
}

.stButton button[kind="tertiary"] { color: var(--muted); min-height: 32px; }

.stButton button:disabled,
.stDownloadButton button:disabled { opacity: 0.55; transform: none; box-shadow: none; }

.stButton button:focus-visible,
.stDownloadButton button:focus-visible,
.stFormSubmitButton button:focus-visible,
.stLinkButton > a:focus-visible {
    outline: none;
    box-shadow: var(--ring);
}

/* Popover (menu) buttons match secondary buttons */
[data-testid="stPopover"] > div > button,
[data-testid="stPopover"] button[data-testid="stPopoverButton"] {
    border-radius: 999px;
    min-height: 42px;
    font-weight: 600;
    background: var(--surface);
    border: 1px solid var(--border-strong);
    color: var(--text-2);
    box-shadow: var(--shadow-sm);
}

[data-testid="stPopover"] > div > button:hover,
[data-testid="stPopover"] button[data-testid="stPopoverButton"]:hover {
    border-color: var(--primary);
    color: var(--primary-dark);
    background: var(--primary-soft);
}

/* Pills and segmented controls (colour picker, filters) */
[data-testid="stButtonGroup"] button {
    border-radius: 999px !important;
    font-weight: 500;
}

/* ================= Inputs ================= */

.stTextInput input,
.stTextArea textarea,
.stNumberInput input,
.stDateInput input,
[data-baseweb="select"] > div {
    background: var(--surface) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
}

[data-baseweb="input"],
[data-baseweb="textarea"],
[data-baseweb="select"] > div { border-radius: 10px !important; }

[data-baseweb="input"]:focus-within,
[data-baseweb="textarea"]:focus-within,
[data-baseweb="select"] > div:focus-within {
    border-color: var(--primary) !important;
    box-shadow: var(--ring);
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder { color: #8a94a6 !important; opacity: 1; }

[data-testid="stWidgetLabel"] p { font-weight: 600; color: var(--text-2); font-size: 13.5px; }

[data-testid="stFileUploaderDropzone"] {
    background: var(--surface-2);
    border: 1.5px dashed var(--border-strong);
    border-radius: var(--radius-sm);
    transition: border-color 0.15s ease, background 0.15s ease;
}

[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--primary); background: var(--primary-soft); }

/* ================= Native containers ================= */

[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"] { border-radius: var(--radius) !important; }

[data-testid="stForm"],
div[data-testid="stVerticalBlock"][class*="st-key-"] { scroll-margin-top: 80px; }

[data-testid="stForm"] {
    background: var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
    padding: 1.4rem;
}

[data-testid="stExpander"] details {
    background: var(--surface);
    border: 1px solid var(--border) !important;
    border-radius: var(--radius-sm) !important;
    box-shadow: var(--shadow-sm);
}

[data-testid="stExpander"] summary { padding: 12px 16px; }
[data-testid="stExpander"] summary:hover { background: var(--surface-2); }
[data-testid="stExpander"] summary p { font-weight: 600; color: var(--text); }

[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px 18px;
    box-shadow: var(--shadow-sm);
}

[data-testid="stProgress"] > div > div { border-radius: 99px; }

[data-testid="stPopoverBody"] { border-radius: var(--radius-sm); box-shadow: var(--shadow-lg); }

/* Segmented tabs (Zety-style switcher) */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px;
    padding: 5px;
    background: var(--surface-3);
    border: 1px solid var(--border);
    border-radius: 14px;
    width: fit-content;
    max-width: 100%;
    flex-wrap: nowrap;
    overflow-x: auto;
    scrollbar-width: thin;
}

.stTabs [data-baseweb="tab"] {
    height: auto;
    padding: 7px 16px;
    border-radius: 10px;
    white-space: nowrap;
    flex-shrink: 0;
    background: transparent;
    transition: background 0.15s ease;
}

.stTabs [data-baseweb="tab"]:hover { background: rgba(255, 255, 255, 0.7); }
.stTabs [data-baseweb="tab"] p { color: var(--muted); font-weight: 500; font-size: 14px; }
.stTabs [aria-selected="true"] { background: var(--surface) !important; box-shadow: var(--shadow-md); }
.stTabs [aria-selected="true"] p { color: var(--text) !important; font-weight: 600; }
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] { display: none; }
.stTabs [data-baseweb="tab-panel"] { padding-top: 18px; }

[data-testid="stAlert"] { border-radius: var(--radius-sm); }

[data-testid="stDataFrame"] { border-radius: var(--radius-sm); overflow: hidden; border: 1px solid var(--border); }

/* Sticky right column in split-screen editors */
[data-testid="stColumn"]:has(.rai-sticky) {
    position: sticky;
    top: 4.5rem;
    align-self: flex-start;
}

/* Career Profile: the form card stretches to the height of the
   preview column, so no empty gap is left under short tabs. */
[data-testid="stColumn"]:has(.st-key-profile_form) {
    display: flex;
    flex-direction: column;
}
[data-testid="stColumn"]:has(.st-key-profile_form) > [data-testid="stVerticalBlock"] {
    flex: 1 1 auto;
}
[data-testid="stLayoutWrapper"]:has(> .st-key-profile_form) {
    flex: 1 1 auto;
    display: flex;
    flex-direction: column;
}
.st-key-profile_form {
    flex: 1 1 auto;
    background: var(--surface, #ffffff);
    border: 1px solid var(--border);
    border-radius: var(--radius, 14px);
    padding: 18px 22px 22px;
    box-shadow: var(--shadow-sm, 0 1px 2px rgba(16, 24, 40, 0.05));
}
/* The live preview fits the screen, so the sticky panel stays in view */
[data-testid="stColumn"]:has(.rai-sticky) .rai-paper {
    max-height: max(340px, calc(100vh - 470px));
}

/* Sidebar account card */
.rai-account {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    margin: 4px 0 8px;
    border: 1px solid var(--border);
    border-radius: 12px;
    background: var(--surface);
}
.rai-account-avatar {
    flex: none;
    width: 34px;
    height: 34px;
    border-radius: 50%;
    background: linear-gradient(135deg, #4f46e5, #7c3aed);
    color: #fff;
    font-weight: 700;
    font-size: 13px;
    display: flex;
    align-items: center;
    justify-content: center;
}
.rai-account-text { min-width: 0; line-height: 1.25; }
.rai-account-text b { display: block; font-size: 13.5px; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rai-account-text span { display: block; font-size: 11.5px; color: var(--muted, #667085); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Account badge and fixed account buttons in the sidebar */
.rai-account { position: relative; }
.rai-account-text { flex: 1; }
.rai-account-badge {
    flex: none;
    font-size: 10.5px;
    font-weight: 700;
    color: var(--primary-dark);
    background: var(--primary-soft);
    border-radius: 999px;
    padding: 3px 8px;
}
.st-key-account_actions { margin: 0 0 6px; }
.st-key-account_actions .stButton button { min-height: 36px; padding: 0 10px; font-size: 13px; box-shadow: none; }

/* Account Settings page: equal, fixed cards */
div[class*="st-key-acc_card_"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    box-shadow: var(--shadow-sm);
    padding: 22px 24px 22px;
    margin-bottom: 16px;
}
div[class*="st-key-acc_card_"] [data-testid="stForm"] { border: 0; padding: 0; }
.rai-acc-head { display: flex; gap: 14px; align-items: flex-start; margin-bottom: 6px; }
.rai-acc-icon {
    flex: none; width: 42px; height: 42px; border-radius: 12px; display: grid; place-items: center;
    font-size: 20px; background: var(--primary-soft);
}
.rai-acc-head.danger .rai-acc-icon { background: #fef3f2; }
.rai-acc-head h3 { margin: 0; font-size: 17px; color: var(--text); font-weight: 700; padding: 0; }
.rai-acc-head p { margin: 3px 0 0; color: var(--muted); font-size: 13.5px; }
.rai-acc-rows { margin-top: 10px; border-top: 1px solid var(--border); }
.rai-acc-row {
    display: flex; justify-content: space-between; gap: 16px; padding: 11px 0;
    border-bottom: 1px solid var(--border); font-size: 14px;
}
.rai-acc-row span { color: var(--muted); }
.rai-acc-row b { color: var(--text); font-weight: 600; text-align: right; overflow-wrap: anywhere; }
.rai-acc-note { color: var(--muted); font-size: 13px; line-height: 1.55; margin: 10px 0 6px; }
.st-key-acc_card_danger { border-color: #fecdca; }
.st-key-acc_card_danger .stButton button[kind="primary"] {
    background: #d92d20; border-color: #b42318; box-shadow: none;
}
.st-key-acc_card_danger .stButton button[kind="primary"]:hover { background: #b42318; }
.st-key-acc_card_danger .stButton button:disabled { background: #fda29b; border-color: #fda29b; color: #fff; }

/* Equal-height cards: a card that is the only item in a column fills the
   row height, so cards in one row always line up. */
[data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { height: 100%; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:only-child:has(.rai-card),
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:only-child:has(.rai-card) > [data-testid="stHtml"] {
    flex: 1 1 auto;
    height: 100%;
}

/* ================= Page header (banner) ================= */

.rai-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--primary-dark);
}

.rai-page-header {
    position: relative;
    display: flex;
    align-items: center;
    gap: 18px;
    margin-bottom: 26px;
    padding: 22px 26px;
    border-radius: 20px;
    background:
        radial-gradient(520px 200px at 100% 0%, rgba(37, 99, 235, 0.10) 0%, transparent 70%),
        radial-gradient(420px 180px at 0% 100%, rgba(79, 70, 229, 0.07) 0%, transparent 70%),
        var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
    overflow: hidden;
}

.rai-page-header::after {
    content: "";
    position: absolute;
    inset: 0 0 auto 0;
    height: 3px;
    background: linear-gradient(90deg, var(--primary), var(--brand-b), #06b6d4);
}

.rai-page-icon {
    display: grid;
    place-items: center;
    flex-shrink: 0;
    width: 58px;
    height: 58px;
    border-radius: 16px;
    font-size: 27px;
    background: linear-gradient(145deg, #ffffff, var(--primary-soft));
    border: 1px solid #dfe3ff;
    box-shadow: 0 8px 18px -10px rgba(79, 70, 229, 0.55);
}

.rai-page-title {
    font-size: 28px;
    font-weight: 700;
    color: var(--text);
    letter-spacing: -0.025em;
    margin: 4px 0 4px;
    line-height: 1.2;
}

.rai-page-subtitle {
    color: var(--muted);
    font-size: 14.5px;
    line-height: 1.6;
    margin: 0;
    max-width: 820px;
}

/* ================= Cards ================= */

.rai-card {
    position: relative;
    height: 100%;
    padding: 20px;
    border-radius: var(--radius);
    background: var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
    transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
}

.rai-card:hover { box-shadow: var(--shadow-md); border-color: #d6dbe7; }

.rai-feature { min-height: 196px; margin-bottom: 4px; }
.rai-stat { min-height: 150px; }

.rai-card-icon {
    display: grid;
    place-items: center;
    width: 46px;
    height: 46px;
    border-radius: 13px;
    font-size: 21px;
    margin-bottom: 14px;
    background: var(--primary-soft);
    border: 1px solid #e1e4ff;
}

.rai-tone-build, .rai-tone-improve, .rai-tone-search { position: relative; }

.rai-tone-build .rai-tag, .rai-tone-improve .rai-tag, .rai-tone-search .rai-tag {
    position: absolute;
    top: 2px;
    right: 0;
    margin: 0;
}

.st-key-hero_band .stButton button, .st-key-cta_band .stButton button { white-space: nowrap; padding-left: 15px; padding-right: 15px; }
.st-key-hero_actions { flex-wrap: wrap; row-gap: 10px; column-gap: 10px; margin-top: 6px; }

.rai-tone-build .rai-card-icon { background: #eef0ff; border-color: #e1e4ff; }
.rai-tone-improve .rai-card-icon { background: #e7f7f5; border-color: #c9ece7; }
.rai-tone-search .rai-card-icon { background: #fff6e5; border-color: #fde7bf; }

.rai-card-title { font-size: 16px; font-weight: 700; color: var(--text); margin-bottom: 6px; letter-spacing: -0.01em; }
.rai-card-text { font-size: 13.5px; line-height: 1.6; color: var(--muted); }

.rai-tag {
    display: inline-block;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    padding: 2px 8px;
    border-radius: 99px;
    margin-left: 6px;
    vertical-align: 2px;
}

.rai-tag-ai { color: var(--primary-dark); background: var(--primary-soft); }
.rai-tag-instant { color: #0b7d71; background: var(--success-soft); }

/* Clickable tool cards: a keyed container holds the text and its button */
div[class*="st-key-tool_card_"] {
    height: 100%;
    padding: 20px 20px 16px;
    border-radius: var(--radius);
    background: var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
    transition: box-shadow 0.2s ease, transform 0.2s ease, border-color 0.2s ease;
    justify-content: space-between;
}

div[class*="st-key-tool_card_"]:hover {
    box-shadow: var(--shadow-md);
    border-color: #c9cff0;
}

div[class*="st-key-tool_card_"] .stButton button {
    background: transparent;
    border: 1px solid var(--border);
    color: var(--primary-dark);
    box-shadow: none;
}

div[class*="st-key-tool_card_"]:hover .stButton button {
    background: var(--primary-soft);
    border-color: #cfd3ff;
}

/* ================= Stats and meters ================= */

.rai-stat-label { font-size: 12.5px; font-weight: 600; color: var(--muted); }

.rai-stat-value {
    font-size: 27px;
    font-weight: 700;
    color: var(--text);
    margin: 8px 0 4px;
    letter-spacing: -0.025em;
    font-variant-numeric: tabular-nums;
}

.rai-stat-hint { font-size: 12.5px; color: var(--muted); }

.rai-meter {
    height: 8px;
    border-radius: 99px;
    background: #edf0f5;
    overflow: hidden;
    margin-top: 12px;
}

.rai-meter > span { display: block; height: 100%; border-radius: 99px; background: var(--primary); }
.rai-meter.good > span { background: linear-gradient(90deg, #10b981, var(--success)); }
.rai-meter.fair > span { background: linear-gradient(90deg, #fbbf24, #f59e0b); }
.rai-meter.low > span { background: linear-gradient(90deg, #f87171, #ef4444); }

/* ================= Pills ================= */

.rai-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: 99px;
    font-size: 12px;
    font-weight: 600;
    border: 1px solid transparent;
    line-height: 1.5;
}

.rai-pill-success { color: #0b7d71; background: var(--success-soft); border-color: #c6ebe6; }
.rai-pill-warning { color: var(--warning); background: var(--warning-soft); border-color: #fde3b5; }
.rai-pill-neutral { color: #475569; background: #f2f4f7; border-color: var(--border); }
.rai-pill-primary { color: var(--primary-dark); background: var(--primary-soft); border-color: #dcdfff; }

/* ================= Section titles, empty states, notices ================= */

.rai-section-title {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
    margin: 36px 0 14px;
}

.rai-section-title h3 { margin: 0 !important; font-size: 20px !important; letter-spacing: -0.02em; }
.rai-section-title span { color: var(--muted); font-size: 13.5px; }

.rai-empty {
    text-align: center;
    padding: 40px 24px;
    border-radius: var(--radius);
    border: 1.5px dashed var(--border-strong);
    background:
        radial-gradient(300px 120px at 50% 0%, rgba(79, 70, 229, 0.06), transparent 70%),
        var(--surface);
}

.rai-empty-icon {
    display: inline-grid;
    place-items: center;
    width: 60px;
    height: 60px;
    border-radius: 18px;
    font-size: 28px;
    margin-bottom: 12px;
    background: var(--primary-soft);
}

.rai-empty-title { color: var(--text); font-weight: 700; font-size: 16.5px; margin-bottom: 4px; }
.rai-empty-text { color: var(--muted); font-size: 13.5px; max-width: 520px; margin: 0 auto; line-height: 1.6; }

.rai-notice {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 12px 16px;
    border-radius: var(--radius-sm);
    background: #f2f6ff;
    border: 1px solid #d9e5ff;
    color: #1e3a8a;
    font-size: 13px;
    line-height: 1.6;
}

/* ================= Score panel (profile strength) ================= */

.rai-score { display: flex; align-items: center; gap: 16px; }

.rai-ring {
    --value: 0;
    --ring: var(--primary);
    flex-shrink: 0;
    width: 86px;
    height: 86px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    background: conic-gradient(var(--ring) calc(var(--value) * 1%), #edf0f5 0);
}

.rai-ring > div {
    width: 68px;
    height: 68px;
    border-radius: 50%;
    background: var(--surface);
    display: grid;
    place-items: center;
    font-weight: 700;
    font-size: 20px;
    color: var(--text);
    font-variant-numeric: tabular-nums;
}

.rai-score-title { font-weight: 700; color: var(--text); font-size: 15px; }
.rai-score-label { font-size: 13px; color: var(--muted); margin-top: 2px; }

.rai-cat { margin-top: 12px; }
.rai-cat-row { display: flex; justify-content: space-between; font-size: 12.5px; color: var(--text-2); margin: 9px 0 4px; }
.rai-cat-row b { font-weight: 600; color: var(--muted); }
.rai-cat .rai-meter { height: 6px; margin-top: 0; }

.rai-tips { margin-top: 14px; border-top: 1px solid var(--border); padding-top: 12px; }
.rai-tips-title { font-size: 11.5px; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase; color: var(--muted); margin-bottom: 6px; }

.rai-tip {
    display: flex;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 0;
    font-size: 13px;
    color: var(--text-2);
    border-bottom: 1px dashed #e9ecf2;
}

.rai-tip:last-child { border-bottom: none; }
.rai-tip b { color: var(--success); font-weight: 700; white-space: nowrap; }

/* ================= Resume paper preview ================= */

.rai-paper {
    background: #ffffff;
    border: 1px solid var(--border);
    border-radius: 8px;
    box-shadow: var(--shadow-lg);
    padding: 28px 28px 32px;
    font-size: 11.5px;
    line-height: 1.5;
    color: #1d2939;
    max-height: 660px;
    overflow-y: auto;
}

.rai-paper-name { font-size: 20px; font-weight: 800; color: #101828; letter-spacing: -0.01em; }
.rai-paper-headline { font-size: 12px; color: var(--primary); font-weight: 600; margin-top: 2px; }
.rai-paper-contact { font-size: 10.5px; color: var(--muted); margin-top: 6px; word-break: break-word; }

.rai-paper h5 {
    font-size: 10.5px !important;
    font-weight: 700 !important;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--primary) !important;
    border-bottom: 1px solid var(--border);
    padding-bottom: 3px;
    margin: 14px 0 6px !important;
}

.rai-paper .rai-entry { margin-bottom: 7px; }
.rai-paper .rai-entry-head { display: flex; justify-content: space-between; gap: 8px; font-weight: 600; color: #101828; }
.rai-paper .rai-entry-head span { font-weight: 400; color: var(--muted); white-space: nowrap; }
.rai-paper .rai-entry-sub { color: var(--muted); }
.rai-paper ul { margin: 3px 0 0 16px; padding: 0; }
.rai-paper li { margin: 1px 0; color: #1d2939; font-size: 11.5px; }
.rai-paper-empty { color: #98a2b3; font-style: italic; }

/* ================= Dashboard hero band (Zety / Resume Now style) ================= */

.st-key-hero_band {
    position: relative;
    padding: 40px 42px 30px;
    border-radius: 24px;
    background:
        radial-gradient(600px 300px at 95% -10%, rgba(255, 255, 255, 0.18) 0%, transparent 60%),
        radial-gradient(500px 260px at -5% 110%, rgba(6, 182, 212, 0.25) 0%, transparent 60%),
        linear-gradient(130deg, var(--brand-a) 0%, var(--primary) 45%, var(--brand-b) 100%);
    box-shadow: 0 24px 50px -24px rgba(55, 48, 163, 0.65);
    overflow: hidden;
    gap: 0.6rem;
}

.st-key-hero_band p, .st-key-hero_band label { color: #ffffff; }

.rai-hero-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    border-radius: 99px;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.28);
    color: #ffffff;
    font-size: 12.5px;
    font-weight: 600;
}

.rai-hero-title {
    font-size: 42px;
    line-height: 1.12;
    font-weight: 800;
    letter-spacing: -0.035em;
    color: #ffffff;
    margin: 16px 0 14px;
}

.rai-hero-title span {
    color: var(--accent);
    background: linear-gradient(90deg, #fde68a, var(--accent));
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.rai-hero-text { color: #e0e7ff; font-size: 16px; line-height: 1.65; max-width: 560px; }

.rai-hero-ticks { display: flex; flex-wrap: wrap; gap: 8px 18px; margin: 18px 0 6px; }
.rai-hero-ticks span { color: #ffffff; font-size: 13.5px; font-weight: 500; }
.rai-hero-ticks b { color: var(--accent); margin-right: 6px; }

/* Hero buttons: amber primary pill, white secondary, outline tertiary */
.st-key-hero_start button {
    font-size: 14.5px !important;
    background: var(--accent) !important;
    border: 1px solid var(--accent) !important;
    color: #1f2937 !important;
    min-height: 50px;
    font-size: 15px;
    box-shadow: 0 10px 24px -10px rgba(251, 191, 36, 0.9) !important;
}

.st-key-hero_start button:hover { background: #fcd34d !important; }

.st-key-hero_import button {
    font-size: 14.5px !important;
    background: #ffffff !important;
    border: 1px solid #ffffff !important;
    color: var(--brand-a) !important;
    min-height: 50px;
    font-size: 15px;
}

.st-key-hero_import button:hover { background: #eef2ff !important; }

.st-key-hero_ats button {
    font-size: 14.5px !important;
    background: rgba(255, 255, 255, 0.08) !important;
    border: 1px solid rgba(255, 255, 255, 0.55) !important;
    color: #ffffff !important;
    min-height: 50px;
    font-size: 15px;
    box-shadow: none !important;
}

.st-key-hero_ats button:hover { background: rgba(255, 255, 255, 0.18) !important; }

.st-key-hero_band button:focus-visible { box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.6) !important; }

/* Headline numbers strip */
.rai-hero-stats {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-top: 22px;
    padding-top: 22px;
    border-top: 1px solid rgba(255, 255, 255, 0.2);
}

.rai-hero-stats b {
    display: block;
    color: #ffffff;
    font-size: 26px;
    font-weight: 700;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
}

.rai-hero-stats span { color: #c7d2fe; font-size: 12.5px; line-height: 1.45; }

/* Layered resume illustration */
.rai-docs { position: relative; height: 330px; perspective: 1200px; }

.rai-doc {
    position: absolute;
    width: 220px;
    height: 292px;
    background: #ffffff;
    border-radius: 10px;
    padding: 18px 16px;
    box-shadow: 0 30px 60px -20px rgba(15, 23, 42, 0.55);
}

.rai-doc-back { right: 2%; top: 30px; transform: rotateY(-18deg) rotateZ(5deg) scale(0.9); opacity: 0.92; }

.rai-doc-front {
    right: 28%;
    top: 10px;
    transform: rotateY(12deg) rotateZ(-3deg);
}

.rai-doc .l { height: 6px; border-radius: 4px; background: #e9ecf3; margin: 7px 0; }
.rai-doc .l.h { height: 11px; width: 62%; background: #1d2939; }
.rai-doc .l.a { width: 40%; background: var(--primary); opacity: 0.85; }
.rai-doc .l.s { width: 34%; height: 5px; background: var(--primary); opacity: 0.6; margin-top: 14px; }
.rai-doc .l.w80 { width: 80%; } .rai-doc .l.w90 { width: 90%; } .rai-doc .l.w70 { width: 70%; } .rai-doc .l.w60 { width: 60%; }

.rai-badge {
    position: absolute;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 9px 13px;
    border-radius: 14px;
    background: #ffffff;
    box-shadow: 0 18px 36px -14px rgba(15, 23, 42, 0.5);
    font-size: 12.5px;
    font-weight: 600;
    color: var(--text);
}

.rai-badge small { display: block; font-weight: 500; color: var(--muted); font-size: 11px; }
.rai-badge-score { left: 0; bottom: 30px; }
.rai-badge-ai { right: 0; top: 0; }
.rai-badge .dot { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; font-size: 15px; background: var(--success-soft); }
.rai-badge .dot.p { background: var(--primary-soft); }

@keyframes rai-float { 0%, 100% { transform: rotateY(12deg) rotateZ(-3deg) translateY(0); } 50% { transform: rotateY(12deg) rotateZ(-3deg) translateY(-8px); } }

/* Closing call-to-action band (Resume Now style) */
.st-key-cta_band {
    margin-top: 34px;
    padding: 34px 38px;
    border-radius: 22px;
    background:
        radial-gradient(500px 220px at 100% 0%, rgba(37, 99, 235, 0.45) 0%, transparent 65%),
        linear-gradient(120deg, #1e1b4b 0%, #312e81 100%);
    box-shadow: 0 20px 44px -22px rgba(30, 27, 75, 0.8);
}

.rai-cta-title { color: #ffffff; font-size: 26px; font-weight: 700; letter-spacing: -0.025em; line-height: 1.25; }
.rai-cta-text { color: #c7d2fe; font-size: 14.5px; margin-top: 6px; line-height: 1.6; }

.st-key-cta_start button {
    background: var(--accent) !important;
    border: 1px solid var(--accent) !important;
    color: #1f2937 !important;
    min-height: 50px;
    font-size: 15px;
}

.st-key-cta_start button:hover { background: #fcd34d !important; }

/* ================= Workflow steps (Canva "how it works") ================= */

.rai-steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; counter-reset: step; }

.rai-step {
    position: relative;
    padding: 18px 18px 16px;
    border-radius: var(--radius);
    background: var(--surface);
    border: 1px solid var(--border);
    box-shadow: var(--shadow-sm);
}

.rai-step-number {
    display: grid;
    place-items: center;
    width: 34px;
    height: 34px;
    border-radius: 50%;
    font-size: 13px;
    font-weight: 700;
    color: var(--muted);
    background: var(--surface-3);
    border: 1px solid var(--border);
    margin-bottom: 12px;
}

.rai-step-title { font-weight: 700; color: var(--text); margin: 0 0 3px; font-size: 15px; }
.rai-step-state { font-size: 12.5px; color: var(--muted); }

.rai-step-done { border-color: #bfe7e1; }
.rai-step-done .rai-step-number { background: var(--success); border-color: var(--success); color: #ffffff; }
.rai-step-done .rai-step-state { color: #0b7d71; font-weight: 600; }

.rai-step-current { border-color: var(--primary); box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.1), var(--shadow-md); }
.rai-step-current .rai-step-number { background: var(--primary); border-color: var(--primary); color: #ffffff; }
.rai-step-current .rai-step-state { color: var(--primary-dark); font-weight: 600; }

/* ================= Sidebar brand and progress ================= */

.rai-brand { display: flex; align-items: center; gap: 11px; padding: 2px 4px 18px; }

.rai-brand-mark {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    display: grid;
    place-items: center;
    background: linear-gradient(135deg, var(--primary), var(--brand-b));
    color: #ffffff;
    font-weight: 800;
    font-size: 16px;
    box-shadow: 0 6px 14px -5px rgba(79, 70, 229, 0.7);
}

.rai-brand-name { font-size: 19px; font-weight: 800; color: var(--text); letter-spacing: -0.025em; line-height: 1; }
.rai-brand-name span { color: var(--primary); }
.rai-brand-tag { font-size: 11px; color: var(--muted); margin-top: 4px; }

.rai-nav-label { font-size: 10.5px; font-weight: 700; letter-spacing: 0.09em; color: #8a94a6; margin: 4px 0 8px 12px; }

.rai-progress-card { padding: 14px; border-radius: var(--radius-sm); background: var(--surface-2); border: 1px solid var(--border); }
.rai-progress-head { display: flex; justify-content: space-between; align-items: baseline; font-size: 12.5px; font-weight: 600; color: var(--text); }
.rai-progress-head b { color: var(--primary-dark); font-variant-numeric: tabular-nums; }
.rai-progress-card .rai-meter { height: 6px; margin: 8px 0 8px; }
.rai-progress-row { display: flex; justify-content: space-between; font-size: 12.5px; color: #475569; padding: 4px 0; }
.rai-progress-row b { font-weight: 600; }
.rai-ok { color: var(--success); }
.rai-todo { color: #8a94a6; }

.rai-footer { text-align: center; color: #8a94a6; font-size: 12px; padding: 18px 0 4px; line-height: 1.8; }

/* ================= Responsive and accessibility ================= */

@media (max-width: 1100px) {
    .rai-hero-title { font-size: 36px; }
}

@media (max-width: 900px) {
    .st-key-hero_band { padding: 28px 22px 24px; }
    .rai-hero-title { font-size: 31px; }
    .rai-docs { height: 250px; }
    .rai-doc { width: 170px; height: 226px; }
    .rai-hero-stats { grid-template-columns: repeat(2, 1fr); }
    .rai-steps { grid-template-columns: repeat(2, 1fr); }
    .st-key-cta_band { padding: 26px 22px; }
    [data-testid="stColumn"]:has(.rai-sticky) { position: static; }
    .st-key-profile_form { padding: 14px 14px 18px; }
    [data-testid="stColumn"]:has(.rai-sticky) .rai-paper { max-height: 560px; }
}

@media (max-width: 560px) {
    [data-testid="stMainBlockContainer"] { padding-top: 3.4rem; }
    .rai-steps { grid-template-columns: 1fr; }
    .rai-page-header { padding: 18px; gap: 14px; }
    .rai-page-icon { width: 48px; height: 48px; font-size: 22px; }
    .rai-page-title { font-size: 22px; }
    .rai-hero-title { font-size: 27px; }
    .rai-docs { display: none; }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
}

footer { visibility: hidden; }
</style>
"""


def apply_custom_styles():
    """Inject the global design system into the page."""

    st.html(_CSS)

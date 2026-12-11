"""
Public Privacy Policy page.

Open to everyone, with or without an account, at
https://resumeai-perarasu.streamlit.app/?page=privacy
Google requires this link before "Continue with Google" can be
published for all users.
"""

import streamlit as st


LAST_UPDATED = "11 December 2026"
CONTACT_EMAIL = "arasumnps2005@gmail.com"

SECTIONS = [
    ("Who we are",
     "ResumeAI is an AI resume and cover letter builder created as an internship project for "
     "Wyntrix Innovation OPC Private Limited. This policy explains what the app stores, why, and the "
     "choices you have."),
    ("What we collect",
     "<ul>"
     "<li><b>Account details:</b> your name and email address. If you sign up with a password, only a "
     "salted, one-way scrypt hash of it is stored, never the password itself.</li>"
     "<li><b>Google sign-in:</b> if you choose Continue with Google, Google shares your name and email "
     "address with ResumeAI. We do not receive your Google password and do not access your Gmail, Drive "
     "or any other Google data.</li>"
     "<li><b>Your work:</b> the career profile you enter and the documents and results you create in the "
     "app, such as resumes, cover letters, analyses, saved versions and your job tracker.</li>"
     "</ul>"),
    ("How we use it",
     "Only to run the features you use: to sign you in, to show your saved work when you return, and to "
     "generate documents and feedback. We do not sell your data, show advertising or use your data for "
     "marketing."),
    ("AI processing",
     "When you use an AI feature, the text needed for that request (for example your profile and a job "
     "description) is sent to Google's Gemini API. If Gemini is overloaded or out of quota, the request may "
     "be sent to the backup provider Groq instead. These providers process the text under their own terms. "
     "On free tiers, providers may use submitted content to improve their services, so please do not enter "
     "sensitive data such as ID or bank numbers. Instant tools work without sending your text to any AI."),
    ("Where it is stored",
     "Accounts and saved work are kept in a secured database (Supabase) that only the app's server can "
     "reach. Each account can see only its own work. The app is hosted on Streamlit Community Cloud."),
    ("How long we keep it",
     "Your data is kept while your account exists. You can delete your account at any time from "
     "<b>Settings → Delete account</b>; this permanently removes your account and all saved work."),
    ("Your choices",
     "You can view and edit your profile and documents in the app, download copies as PDF, Word or text, "
     "and delete your account. For any other request about your data, contact us at the email below."),
    ("Cookies",
     "The app uses only the cookies needed to keep you signed in. There are no tracking or advertising "
     "cookies."),
    ("Changes and contact",
     f"If this policy changes, the date above is updated. Questions: "
     f'<a href="mailto:{CONTACT_EMAIL}">{CONTACT_EMAIL}</a>.'),
]


def is_privacy_request():
    try:
        return str(st.query_params.get("page", "")).lower() == "privacy"
    except Exception:
        return False


def render_privacy_policy():

    st.html(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
        [data-testid="stExpandSidebarButton"] { display: none !important; }
        [data-testid="stMainBlockContainer"] { max-width: 860px; padding-top: 2.6rem; }
        .rai-policy { background:#fff; border:1px solid #e4e7ee; border-radius:20px; padding:36px 40px;
            box-shadow:0 18px 50px -34px rgba(15,23,42,.35); color:#1f2937; font-size:15px; line-height:1.65; }
        .rai-policy .logo { display:flex; align-items:center; gap:10px; font-weight:700; font-size:18px; color:#101828; }
        .rai-policy .logo i { font-style:normal; width:34px; height:34px; border-radius:10px; background:#4f46e5;
            color:#fff; display:grid; place-items:center; }
        .rai-policy h1 { font-size:30px; margin:22px 0 4px; color:#101828; letter-spacing:-.01em; }
        .rai-policy .date { color:#667085; font-size:13.5px; margin-bottom:10px; }
        .rai-policy h2 { font-size:18px; margin:24px 0 6px; color:#1e1b4b; }
        .rai-policy ul { padding-left:20px; margin:6px 0; } .rai-policy li { margin-bottom:6px; }
        .rai-policy a { color:#4338ca; }
        @media (max-width: 700px) { .rai-policy { padding:24px 20px; } }
        </style>
        """
    )

    body = "".join(
        f"<h2>{title}</h2>" + (text if text.startswith("<ul>") else f"<p>{text}</p>")
        for title, text in SECTIONS
    )

    st.html(
        f"""
        <div class="rai-policy">
            <div class="logo"><i>R</i>ResumeAI</div>
            <h1>Privacy Policy</h1>
            <div class="date">Last updated: {LAST_UPDATED}</div>
            {body}
            <p style="margin-top:28px;"><a href="/" target="_self">← Back to ResumeAI</a></p>
        </div>
        """
    )

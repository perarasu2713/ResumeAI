<div align="center">

# 📄 ResumeAI

### AI resume, cover letter and job-search workspace

Build an ATS-friendly resume from your own facts, tailor it to any job, check it like a recruiter,<br>
practise the interview and track every application, all in one app.

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.56-FF4B4B?logo=streamlit&logoColor=white)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini-4285F4?logo=google&logoColor=white)
![Tests](https://img.shields.io/badge/tests-374%20passing-16a34a)
![ATS](https://img.shields.io/badge/templates-10%20ATS--friendly-4f46e5)

**[🚀 Live demo](#-live-demo)** · **[✨ Features](#-features)** · **[🖼️ Screenshots](#️-screenshots)** · **[⚙️ Run locally](#️-run-locally)** · **[☁️ Deploy](#️-deploy-to-streamlit-community-cloud)**

<img src="docs/screenshots/01-dashboard.png" alt="ResumeAI dashboard" width="900">

</div>

---

## 📌 About the project

**ResumeAI** was built during a 15-day internship at **Wyntrix Innovation OPC Private Limited** as a client project.
The client asked for an AI resume and cover letter generator with skill suggestions, multiple templates,
PDF and Word downloads, a user-friendly interface and documentation. ResumeAI delivers all of these and adds
a complete job-search toolkit modelled on leading products such as Zety, Resume Now, Teal, Jobscan and Canva.

**Core principle: the AI writes and advises, the code verifies.** ResumeAI never invents qualifications,
experience, employers or numbers. Every score is clearly labelled as an estimate, not an official ATS result.

| | |
|---|---|
| **Pages** | 20 workspace pages, grouped into Build · Improve · Job search |
| **Templates** | 10 ATS-friendly designs × 7 colour themes, identical in preview, PDF and Word |
| **AI tools** | 7 Gemini-powered tools, with automatic retries and an optional backup provider |
| **Instant tools** | 8 tools that work without any AI: fast, free and always available |
| **Quality** | 374 automated tests · Python 3.11 · secrets never stored in code |

---

## 🚀 Live demo

> **Live app:** **[resumeai-mahisha.streamlit.app](https://resumeai-mahisha.streamlit.app)**
>
> Use **More → Load sample profile** on the Career Profile page to try every feature with a fictional candidate.

---

## ✨ Features

### ✅ Client requirements

| # | Requirement | How ResumeAI delivers it |
|---|---|---|
| 1 | **User input form** | Split-screen Career Profile editor with 7 tabs (contact, target job, education, experience, projects, skills, more), live resume preview, profile-strength score, save/open profile file and **import from an existing resume** |
| 2 | **Resume generation** | Gemini writes an ATS-friendly resume tailored to the target job, using only the profile's facts, with a preview, text editor and **Improve with AI** for single bullets |
| 3 | **Cover letter generation** | Cover Letter Studio with tone, length and highlight choices, and a letterhead matching the resume design |
| 4 | **Skill suggestions** | Skill-gap analysis against a job description, with a prioritised learning roadmap and a PDF report |
| 5 | **Multiple templates** | 10 designs (Simple, Modern, Creative, Formal) in 7 colours, filterable, with smart one-page fit |
| 6 | **PDF and Word download** | Print-ready PDF, editable Word (.docx) and plain text for every document, with embedded open-licence fonts |
| 7 | **User-friendly interface** | Product-grade design with a dashboard, grouped navigation, progress tracking and mobile-friendly layouts |
| 8 | **Documentation** | This README, a test plan, inline code documentation and client progress reports |

### 🤖 AI tools (Google Gemini)

- **AI Resume Builder:** tailored, ATS-friendly resume in a strict format that every template can render.
- **Cover Letter Studio:** personalised letter for a company, role and job description.
- **Skill Gap Intelligence:** matched and missing skills plus a learning roadmap with time estimates.
- **ATS & HR Review:** 15 rule-based checks, keyword coverage computed in code, and a three-reviewer AI panel (ATS parser, recruiter, hiring manager), with the job description's keywords highlighted.
- **Interview Coach:** questions built from your resume and job, then STAR-method scoring of your typed answer and a stronger version that uses only your facts.
- **Career Messages:** LinkedIn headline and About section, plus 5 types of job-search email in 4 tones.
- **Resume import:** reads an existing PDF or Word resume and fills in the profile.

### ⚡ Instant tools (no AI needed)

- **Phrase Library:** ready-to-adapt summaries, bullet points and skills for 14 job titles, added to your profile in one click. Anything you must supply is a `[placeholder]`.
- **Resume Examples:** searchable gallery of example resumes and cover letters (fictional candidates), viewable in every template.
- **Resume Checker:** grades every achievement bullet for action verbs, results, length, pronouns, passive voice and clichés.
- **Job Match:** offline match report with required and nice-to-have skills, from a built-in library of about 150 skills.
- **Version History:** save, restore and compare (line-by-line diff) tailored resumes for each application.
- **Job Tracker:** pipeline board (Saved → Applied → Interview → Offer / Rejected), follow-up reminders, calendar with `.ics` export, and CSV import and export.
- **Apply-Ready Kit:** pre-submit checklist with a readiness score, then **one ZIP** with resume (PDF, Word, text), cover letter, portfolio website and checklist.
- **Portfolio Website:** turns the profile into a one-page personal website, ready for GitHub Pages.

### 🛡️ Reliability, safety and privacy

- **Resilient AI:** retries across models with back-off, a 15-second time budget, and clear messages for quota (429) and overload (503) errors.
- **Optional backup AI:** when Gemini's daily quota is used up, requests go to **Groq** (only if `GROQ_API_KEY` is set), and the app tells the user honestly.
- **Usage protection:** per-session AI request limit and cooldown.
- **Truthfulness rules:** every prompt forbids invented facts, and the Apply-Ready check blocks leftover `[placeholders]`.
- **Safe output:** all user and AI text is HTML-escaped; portfolio links allow only `http(s)`, `mailto:` and `tel:`.
- **No database:** data stays in the browser session; users download their files.

---

## 🖼️ Screenshots

> All screenshots use the fictional sample profile **Aarav Sharma**.

| Dashboard tools | Career Profile editor |
|---|---|
| <img src="docs/screenshots/02-dashboard-tools.png" width="440"> | <img src="docs/screenshots/03-career-profile.png" width="440"> |
| **AI Resume Builder** | **10 resume templates** |
| <img src="docs/screenshots/04-resume-builder.png" width="440"> | <img src="docs/screenshots/05-templates.png" width="440"> |
| **ATS & HR Review** | **Cover Letter Studio** |
| <img src="docs/screenshots/06-ats-review.png" width="440"> | <img src="docs/screenshots/07-cover-letter.png" width="440"> |
| **Interview Coach** | **Job Tracker** |
| <img src="docs/screenshots/08-interview-coach.png" width="440"> | <img src="docs/screenshots/09-job-tracker.png" width="440"> |
| **Calendar and .ics export** | **Phrase Library** |
| <img src="docs/screenshots/10-job-calendar.png" width="440"> | <img src="docs/screenshots/11-phrase-library.png" width="440"> |
| **Resume Examples** | **Apply-Ready Kit** |
| <img src="docs/screenshots/12-resume-examples.png" width="440"> | <img src="docs/screenshots/13-apply-ready-kit.png" width="440"> |
| **Portfolio Website** | **Resume Checker** |
| <img src="docs/screenshots/14-portfolio-website.png" width="440"> | <img src="docs/screenshots/15-resume-checker.png" width="440"> |
| **Job Match** | **Mobile layout** |
| <img src="docs/screenshots/16-job-match.png" width="440"> | <img src="docs/screenshots/17-mobile.png" width="200"> |

---

## 🔄 How it works

### User workflow

```mermaid
flowchart LR
    A[👤 Career Profile<br>enter or import] --> B[📄 Generate resume]
    B --> C[🎨 Choose template<br>and colour]
    B --> D[✉️ Tailor cover letter]
    C --> E[🎯 ATS review<br>and Resume Checker]
    D --> E
    E --> F[🚀 Apply-Ready Kit<br>one ZIP]
    F --> G[📋 Job Tracker<br>follow-ups]
    G --> H[🎤 Interview Coach]
```

### Document pipeline: one model, three outputs

```mermaid
flowchart LR
    P[Profile<br>session state] --> PR[Prompt builder<br>truthfulness rules + today's date]
    PR --> AI[AI gateway<br>generate_text]
    AI --> MD[Resume Markdown<br>strict contract]
    MD --> N[normalize_resume_markdown]
    N --> DM[Document model<br>entries · skills · bullets]
    DM --> HTML[Live HTML preview]
    DM --> PDF[PDF<br>ReportLab]
    DM --> DOCX[Word<br>python-docx]
```

Because the preview, PDF and Word file are all drawn from the same document model and template definition,
**what users see is what they download**.

### AI request flow

```mermaid
flowchart TD
    R[AI button clicked] --> L{Session limit<br>and cooldown OK?}
    L -- no --> M1[Friendly limit message]
    L -- yes --> G1[Gemini primary model]
    G1 -- ok --> OK[✅ Answer]
    G1 -- 429 / 5xx / timeout --> G2[Fallback and extra models,<br>retry rounds with back-off]
    G2 -- ok --> OK
    G2 -- quota used up 429 --> Q{GROQ_API_KEY set?}
    Q -- yes --> GR[Groq backup model] --> OK2[✅ Answer + 🔁 honest notice]
    Q -- no --> M2[Clear quota message]
    G2 -- still overloaded after 15 s --> M3[Overloaded message,<br>inputs kept]
```

---

## 🏗️ Architecture

```text
ResumeAI/
├── app.py                  # Entry point: page config, sidebar, routing, crash guard
├── config/settings.py      # Settings from .env or Streamlit secrets (Gemini, Groq, limits)
├── components/             # Interface building blocks
│   ├── custom_styles.py    #   Design system (CSS): hero band, cards, tabs, buttons
│   ├── sidebar.py          #   Grouped navigation and progress
│   ├── template_preview.py #   HTML rendering of resume templates
│   └── ui.py               #   Page header, cards, pills, empty states, notices
├── modules/                # One file per page (Dashboard, Resume Builder, Job Tracker, ...)
├── services/               # Business logic, independent of the interface
│   ├── gemini_service.py   #   Single AI gateway: retries, model chain, time budget, backup
│   ├── groq_service.py     #   Optional backup provider (OpenAI-compatible API)
│   ├── resume_document.py  #   Markdown → document model
│   ├── pdf_export.py       #   PDF rendering (ReportLab), smart one-page fit
│   ├── docx_export.py      #   Word rendering (python-docx)
│   ├── template_registry.py#   10 templates, 7 colour themes
│   ├── ats_checks.py       #   15 deterministic ATS checks
│   └── ...                 #   Job match, tracker, phrase library, kit, portfolio, ...
├── prompts/                # Prompt builders with truthfulness and format rules
├── assets/fonts/           # Carlito and Caladea (SIL Open Font Licence)
├── scripts/                # check_gemini.py, list_gemini_models.py
├── tests/                  # 374 offline tests (pytest), plus optional live tests
└── docs/                   # Test plan and screenshots
```

**Design decisions**

- **Layered:** pages in `modules/`, logic in `services/`, AI instructions in `prompts/`. Services never import Streamlit, so they are fully unit-tested.
- **One AI gateway:** every AI call goes through `services/gemini_service.generate_text`, so retries, limits and the backup provider apply everywhere.
- **Session-state profile:** `st.session_state["user_profile"]` is the single source of truth for every tool.

---

## 🧰 Tech stack

| Area | Technology |
|---|---|
| Language | Python 3.11 |
| Web framework | Streamlit 1.56 |
| AI | Google Gemini via `google-genai`; optional Groq backup (OpenAI-compatible REST) |
| PDF | ReportLab, pypdf |
| Word | python-docx |
| Data | pydantic, json-repair |
| Testing | pytest, Streamlit AppTest |
| Fonts | Carlito and Caladea (metric-compatible with Calibri and Cambria, SIL OFL) |

---

## ⚙️ Run locally

### 1. Prerequisites

- Python **3.11**
- A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)
- _(Optional)_ a free **Groq API key** from [console.groq.com/keys](https://console.groq.com/keys) for the backup AI

### 2. Clone and install

**Windows (PowerShell)**

```powershell
git clone https://github.com/perarasu2713/ResumeAI.git
cd ResumeAI
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux**

```bash
git clone https://github.com/perarasu2713/ResumeAI.git
cd ResumeAI
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure

Copy `.env.example` to `.env` and add your key:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
GEMINI_FALLBACK_MODEL=gemini-3.6-flash
```

> `.env` is listed in `.gitignore` and must never be committed.

### 4. Run

```bash
streamlit run app.py
```

Then check your AI configuration at any time:

```bash
python scripts/check_gemini.py
```

### Configuration reference

| Setting | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | _(required)_ | Google Gemini API key |
| `GEMINI_MODEL` / `GEMINI_FALLBACK_MODEL` | see `.env.example` | Primary and fallback models |
| `GEMINI_EXTRA_MODELS` | empty | Extra comma-separated backup models (text models only) |
| `GEMINI_THINKING_LEVEL` | `minimal` | Reasoning depth; `minimal` is fastest |
| `GEMINI_RETRY_ROUNDS` | `3` | Retry rounds across all models |
| `GEMINI_TIMEOUT_SECONDS` | `25` | Time limit for one reply |
| `GEMINI_TIME_BUDGET_SECONDS` | `15` | No new attempt starts after this |
| `AI_SESSION_LIMIT` / `AI_COOLDOWN_SECONDS` | `40` / `3` | Per-session AI usage protection |
| `GROQ_API_KEY` | empty (off) | Optional backup AI, used only when Gemini's quota is used up |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Backup model |

---

## 🧪 Testing

```bash
pip install -r requirements-dev.txt
python -m pytest -q            # 374 offline tests, no API key or internet needed
python -m pytest -m live -q    # optional: real Gemini calls (uses your quota)
```

The suite covers settings, the AI gateway (retries, model chain, time budget, quota and backup), every template in PDF and Word,
ATS checks, profile import, the instant tools, HTML escaping and Streamlit page smoke tests.
Network calls to Gemini and Groq are faked in offline tests. A manual checklist is in [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md).

---

## ☁️ Deploy to Streamlit Community Cloud

1. Push this repository to GitHub (without `.env`).
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub and click **Create app**.
3. Choose this repository, branch `main` and main file `app.py`.
4. Open **Advanced settings**, choose **Python 3.11**, and paste your secrets:

   ```toml
   GEMINI_API_KEY = "your_gemini_api_key"
   GEMINI_MODEL = "gemini-3.8-flash"
   GEMINI_FALLBACK_MODEL = "gemini-3.6-flash"
   GEMINI_THINKING_LEVEL = "minimal"
   # Optional backup AI
   GROQ_API_KEY = "your_groq_api_key"
   GROQ_MODEL = "openai/gpt-oss-120b"
   ```

5. Click **Deploy**, then open the public URL and test every page.

---

## 🔒 Responsible AI and privacy

- ResumeAI uses only the facts the user enters. Prompts forbid invented experience, employers, certifications and numbers.
- Phrase Library content uses `[placeholders]` for anything the user must supply, and the Apply-Ready check flags any left behind.
- Scores (ATS, match, readiness, interview) are **estimates**, not results from a commercial ATS.
- Text sent to AI goes to Google Gemini (and to Groq only when the backup is switched on and Gemini's quota is used up). On free tiers, providers may use submitted content to improve their products, so users are advised not to enter sensitive data such as ID numbers.
- No database: data is kept only in the browser session.

---

## 🧭 Known limitations

- **Free AI quotas:** the free Gemini tier allows a limited number of requests per day, shared by all users of one key. Enabling billing removes this limit.
- **Session storage:** profiles, trackers and versions are lost when the browser tab closes unless downloaded.
- **Backup quality:** Groq backup answers may be weaker than Gemini's; the app labels them so users review them.

## 🗺️ Roadmap

- User accounts with **Google sign-in** and saved data (for example Supabase), with data deletion on request
- Drag-and-drop section ordering
- Resume translation (for example Tamil and Hindi)
- Shareable online resume link
- Admin dashboard with usage statistics

---

## 🙏 Acknowledgements

- [Streamlit](https://streamlit.io), [Google Gemini](https://ai.google.dev), [Groq](https://groq.com)
- [ReportLab](https://www.reportlab.com), [python-docx](https://python-docx.readthedocs.io), [pypdf](https://pypdf.readthedocs.io)
- Fonts: Carlito (© tyPoland Łukasz Dziedzic) and Caladea (© Huerta Tipográfica), under the [SIL Open Font Licence](assets/fonts/OFL-LICENSE.txt)
- UX research: Zety, Resume Now, Teal, Jobscan, Canva, Resume Worded, Kickresume

## 👤 Author

**Perarasu M** · B.Tech Information Technology · [GitHub @perarasu2713](https://github.com/perarasu2713)

Developed during an internship at **Wyntrix Innovation OPC Private Limited**.

## 📄 Licence

This project was developed for Wyntrix Innovation OPC Private Limited. All rights reserved unless the client grants
another licence. Bundled fonts are licensed separately under the SIL Open Font Licence.

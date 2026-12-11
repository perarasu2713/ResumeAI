<div align="center">

# 📄 ResumeAI

### AI resume, cover letter and job-search workspace, with secure accounts

Build an ATS-friendly resume from your own facts, tailor it to any job, check it like a recruiter,<br>
practise the interview and track every application. Sign in with email or Google, and your work is saved to your account.

[![Live app](https://img.shields.io/badge/Live%20app-resumeai--perarasu.streamlit.app-FF4B4B?logo=streamlit&logoColor=white)](https://resumeai-perarasu.streamlit.app)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.56-FF4B4B?logo=streamlit&logoColor=white)
![Google Gemini](https://img.shields.io/badge/AI-Gemini%20%2B%20Groq%20backup-4285F4?logo=google&logoColor=white)
![Auth](https://img.shields.io/badge/Sign--in-Email%20%7C%20Google-0F9D58?logo=google&logoColor=white)
![Database](https://img.shields.io/badge/Database-Supabase-3ECF8E?logo=supabase&logoColor=white)
![Tests](https://img.shields.io/badge/tests-411%20passing-16a34a)
![Templates](https://img.shields.io/badge/templates-10%20ATS--friendly-4f46e5)

**[🚀 Live app](#-live-app)** · **[✨ Features](#-features)** · **[🔐 Accounts](#-accounts-and-authentication)** · **[🖼️ Screenshots](#️-screenshots)** · **[⚙️ Run locally](#️-run-locally)** · **[☁️ Deploy](#️-deployment-end-to-end)** · **[🧩 Challenges](#-challenges-and-solutions)**

<img src="docs/screenshots/18-login.png" alt="ResumeAI login page with email and Google sign-in" width="900">

</div>

---

## 📌 About the project

**ResumeAI** was built during a 14-day internship at **Wyntrix Innovation OPC Private Limited** as a client project.
The client asked for an AI resume and cover letter generator with skill suggestions, multiple templates,
PDF and Word downloads, a user-friendly interface and documentation. ResumeAI delivers all of these, then adds
a complete job-search toolkit modelled on leading products (Zety, Resume Now, Teal, Jobscan, Canva) and
**secure user accounts** with email or Google sign-in, so every user's work is private and saved between visits.

**Core principle: the AI writes and advises, the code verifies.** ResumeAI never invents qualifications,
experience, employers or numbers. Every score is clearly labelled as an estimate, not an official ATS result.

| | |
|---|---|
| **Pages** | 18 workspace pages in Build · Improve · Job search, plus Account Settings, login and a public Privacy Policy |
| **Accounts** | Email + password or **Continue with Google**; each user's work auto-saves to a Supabase database |
| **Templates** | 10 ATS-friendly designs × 7 colour themes, identical in preview, PDF and Word |
| **AI tools** | 7 Gemini-powered tools, with automatic retries and a Groq backup when Gemini is busy or out of quota |
| **Instant tools** | 8 tools that work without any AI: fast, free and always available |
| **Quality** | 411 automated tests · Python 3.11 · secrets never stored in code |

---

## 🚀 Live app

> **🌐 [resumeai-perarasu.streamlit.app](https://resumeai-perarasu.streamlit.app)**
>
> 1. Click **Continue with Google**, or choose **Create account** and sign up with email and password.
> 2. Open **Personal Information → More → Load sample profile** to try every feature with a fictional candidate.
> 3. Your work saves automatically. Log out, log back in from any device, and it is all still there.
>
> 🔒 **Privacy Policy:** [resumeai-perarasu.streamlit.app/?page=privacy](https://resumeai-perarasu.streamlit.app/?page=privacy)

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
| 7 | **User-friendly interface** | Product-grade design system, dashboard, grouped navigation, progress tracking, equal-height card grids and mobile-friendly layouts |
| 8 | **Documentation** | This README, an accounts setup guide, a test plan, inline code documentation and weekly client reports |

### 🔐 Accounts and personal workspace

- **Professional login page** with **Log in** and **Create account**, plus **Continue with Google**.
- **Private workspace per user:** profile, resumes, cover letters, analyses, job tracker, saved versions and template choice are **saved automatically** and restored at the next login.
- **Account Settings page:** account details, change password, log out and **delete account with all saved data**.
- **Public Privacy Policy** page (required by Google for public sign-in), linked from the login page.

### 🤖 AI tools (Google Gemini)

- **AI Resume Builder:** tailored, ATS-friendly resume in a strict format that every template can render.
- **Cover Letter Studio:** personalised letter for a company, role and job description.
- **Skill Gap Intelligence:** matched and missing skills plus a learning roadmap with time estimates.
- **ATS & HR Review:** 15 rule-based checks, keyword coverage computed in code, and a three-reviewer AI panel (ATS parser, recruiter, hiring manager), with the job description's keywords highlighted.
- **Interview Coach:** questions built from your resume and job, then STAR-method scoring of your typed answer and a stronger version that uses only your facts.
- **Career Messages:** LinkedIn headline and About section, plus 5 types of job-search email in 4 tones.
- **Resume import:** reads an existing PDF or Word resume and fills in the profile.

### ⚡ Instant tools (no AI needed)

- **Phrase Library:** ready-to-adapt summaries, bullet points and skills for 14 job titles. Anything you must supply is a `[placeholder]`.
- **Resume Examples:** searchable gallery of example resumes and cover letters (fictional candidates), viewable in every template.
- **Resume Checker:** grades every achievement bullet for action verbs, results, length, pronouns, passive voice and clichés.
- **Job Match:** offline match report with required and nice-to-have skills, from a built-in library of about 150 skills.
- **Version History:** save, restore and compare (line-by-line diff) tailored resumes for each application.
- **Job Tracker:** pipeline board (Saved → Applied → Interview → Offer / Rejected), follow-up reminders, calendar with `.ics` export, and CSV import and export.
- **Apply-Ready Kit:** pre-submit checklist with a readiness score, then **one ZIP** with resume (PDF, Word, text), cover letter, portfolio website and checklist.
- **Portfolio Website:** turns the profile into a one-page personal website, ready for GitHub Pages.

### 🛡️ Reliability, safety and privacy

- **Resilient AI:** retries across models with back-off, a 15-second time budget, a 25-second timeout and clear messages for quota (429) and overload (503) errors.
- **Backup AI:** when Gemini is **out of quota or still overloaded after retries**, the same request goes to **Groq** (if `GROQ_API_KEY` is set), and the app tells the user honestly with a notice.
- **Usage protection:** per-session AI request limit and cooldown.
- **Truthfulness rules:** every prompt forbids invented facts, and the Apply-Ready check blocks leftover `[placeholders]`.
- **Safe output:** all user and AI text is HTML-escaped; portfolio links allow only `http(s)`, `mailto:` and `tel:`.

---

## 🔐 Accounts and authentication

```mermaid
flowchart TD
    V[Visitor opens the app] --> P{"?page=privacy"}
    P -- yes --> PP[Public Privacy Policy<br>no login needed]
    P -- no --> S{Logged in?}
    S -- yes --> W[Load saved workspace<br>from database]
    S -- no --> L[Login page]
    L --> E[Email + password]
    L --> G[Continue with Google]
    E --> H{scrypt hash<br>matches?}
    H -- no --> X[Same error for wrong email or password<br>5 failures = 60 s wait]
    H -- yes --> W
    G --> GO[Google OAuth / OpenID Connect<br>st.login + Authlib]
    GO --> W
    W --> A[18 workspace pages]
    A --> AS[Auto-save after every change<br>only when something changed]
    AS --> DB[(Supabase Postgres<br>app_users · workspaces)]
```

| Security measure | How it is implemented |
|---|---|
| **Password storage** | Salted **scrypt** hash (Python standard library), never the password itself; constant-time comparison |
| **Brute-force brake** | After 5 failed attempts the session waits 60 seconds; wrong email and wrong password give the same message |
| **Google sign-in** | Streamlit's built-in OpenID Connect (`st.login`) with Authlib; only name and email are used |
| **Workspace isolation** | Work is keyed by `provider:email`, so a password account can never open a Google user's workspace |
| **Database access** | Supabase **secret key** used only on the server; Row Level Security on with no public policies |
| **Browser hints** | `autocomplete` set on every field, so password managers update saved passwords correctly |
| **Account deletion** | Settings → Delete account removes the account and all saved work |
| **Local development** | Without Supabase settings the app uses a local SQLite file (`data/resumeai.db`, ignored by Git) |

Full setup steps: [`docs/ACCOUNTS_SETUP.md`](docs/ACCOUNTS_SETUP.md) · Database schema: [`docs/supabase_schema.sql`](docs/supabase_schema.sql)

---

## 🖼️ Screenshots

> All screenshots use the fictional sample profile **Aarav Sharma**.

| Login with email or Google | Create account |
|---|---|
| <img src="docs/screenshots/18-login.png" width="440"> | <img src="docs/screenshots/19-sign-up.png" width="440"> |
| **Account Settings** | **Public Privacy Policy** |
| <img src="docs/screenshots/20-account-settings.png" width="440"> | <img src="docs/screenshots/21-privacy-policy.png" width="440"> |
| **Dashboard** | **Dashboard tools** |
| <img src="docs/screenshots/01-dashboard.png" width="440"> | <img src="docs/screenshots/02-dashboard-tools.png" width="440"> |
| **Career Profile editor** | **AI Resume Builder** |
| <img src="docs/screenshots/03-career-profile.png" width="440"> | <img src="docs/screenshots/04-resume-builder.png" width="440"> |
| **10 resume templates** | **ATS & HR Review** |
| <img src="docs/screenshots/05-templates.png" width="440"> | <img src="docs/screenshots/06-ats-review.png" width="440"> |
| **Cover Letter Studio** | **Interview Coach** |
| <img src="docs/screenshots/07-cover-letter.png" width="440"> | <img src="docs/screenshots/08-interview-coach.png" width="440"> |
| **Job Tracker** | **Calendar and .ics export** |
| <img src="docs/screenshots/09-job-tracker.png" width="440"> | <img src="docs/screenshots/10-job-calendar.png" width="440"> |
| **Phrase Library** | **Resume Examples** |
| <img src="docs/screenshots/11-phrase-library.png" width="440"> | <img src="docs/screenshots/12-resume-examples.png" width="440"> |
| **Apply-Ready Kit** | **Portfolio Website** |
| <img src="docs/screenshots/13-apply-ready-kit.png" width="440"> | <img src="docs/screenshots/14-portfolio-website.png" width="440"> |
| **Resume Checker** | **Job Match** |
| <img src="docs/screenshots/15-resume-checker.png" width="440"> | <img src="docs/screenshots/16-job-match.png" width="440"> |
| **Mobile: dashboard** | **Mobile: login** |
| <img src="docs/screenshots/17-mobile.png" width="200"> | <img src="docs/screenshots/22-login-mobile.png" width="200"> |

---

## 🔄 How it works

### User workflow

```mermaid
flowchart LR
    S[🔐 Sign in<br>email or Google] --> A[👤 Career Profile<br>enter or import]
    A --> B[📄 Generate resume]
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
    G1 -- 429 / 5xx / timeout --> G2[Fallback model,<br>retry rounds with back-off]
    G2 -- ok --> OK
    G2 -- quota used up or still overloaded --> Q{GROQ_API_KEY set?}
    Q -- yes --> GR[Groq backup model] --> OK2[✅ Answer + 🔁 honest notice]
    Q -- no --> M2[Clear quota or overload message<br>inputs kept]
```

---

## 🏗️ Architecture

```text
ResumeAI/
├── app.py                    # Entry point: page config, login gate, sidebar, routing, auto-save
├── config/settings.py        # Settings from .env or Streamlit secrets (Gemini, Groq, Supabase, Google)
├── components/               # Interface building blocks
│   ├── custom_styles.py      #   Design system (CSS): cards, grids, tabs, buttons, account styles
│   ├── sidebar.py            #   Grouped navigation, account card, progress
│   ├── account_menu.py       #   Fixed Settings / Log out buttons in the sidebar
│   ├── template_preview.py   #   HTML rendering of resume templates
│   └── ui.py                 #   Page header, cards, pills, empty states, notices
├── modules/                  # One file per page
│   ├── login.py              #   Login / sign-up page, Google button, login gate
│   ├── account_settings.py   #   Account details, change password, delete account
│   ├── privacy_policy.py     #   Public Privacy Policy (?page=privacy)
│   └── ...                   #   Dashboard, Resume Builder, ATS, Job Tracker, ...
├── services/                 # Business logic, independent of the interface
│   ├── auth_service.py       #   scrypt hashing, sign-up, log-in, lockout, change/delete account
│   ├── storage_service.py    #   Supabase REST store, or local SQLite store
│   ├── workspace_service.py  #   Snapshot, save-if-changed and restore of each user's work
│   ├── gemini_service.py     #   Single AI gateway: retries, model chain, time budget, backup
│   ├── groq_service.py       #   Backup provider (OpenAI-compatible API)
│   ├── resume_document.py    #   Markdown → document model
│   ├── pdf_export.py         #   PDF rendering (ReportLab), smart one-page fit
│   ├── docx_export.py        #   Word rendering (python-docx)
│   ├── template_registry.py  #   10 templates, 7 colour themes
│   ├── ats_checks.py         #   15 deterministic ATS checks
│   └── ...                   #   Job match, tracker, phrase library, kit, portfolio, ...
├── prompts/                  # Prompt builders with truthfulness and format rules
├── assets/fonts/             # Carlito and Caladea (SIL Open Font Licence)
├── scripts/                  # check_gemini.py, list_gemini_models.py, setup_google_login.py
├── tests/                    # 411 offline tests (pytest), plus optional live tests
└── docs/                     # Accounts setup, Supabase schema, test plan, screenshots
```

**Design decisions**

- **Layered:** pages in `modules/`, logic in `services/`, AI instructions in `prompts/`. Services never import Streamlit, so they are fully unit-tested.
- **One AI gateway:** every AI call goes through `services/gemini_service.generate_text`, so retries, limits and the backup provider apply everywhere.
- **Login gate before everything:** `require_login()` runs before the sidebar; without a user only the login page (or the public privacy page) is drawn.
- **Save only what changed:** a fingerprint of the user's work is compared after every interaction, so the database is written only when something changed.
- **Two storage back ends, one interface:** Supabase in the cloud, SQLite on a laptop, so the app runs locally with zero setup.

---

## 🧰 Tech stack

| Area | Technology |
|---|---|
| Language | Python 3.11 |
| Web framework | Streamlit 1.56 |
| AI | Google Gemini via `google-genai`; Groq backup (OpenAI-compatible REST via `requests`) |
| Authentication | Email + password (scrypt, Python standard library); Google OpenID Connect via `st.login` + Authlib |
| Database | Supabase Postgres via its REST API (production) · SQLite (local development) |
| PDF | ReportLab, pypdf |
| Word | python-docx |
| Data | pydantic, json-repair |
| Testing | pytest, Streamlit AppTest |
| Hosting | Streamlit Community Cloud |
| Fonts | Carlito and Caladea (metric-compatible with Calibri and Cambria, SIL OFL) |

---

## ⚙️ Run locally

### 1. Prerequisites

- Python **3.11**
- A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)
- _(Optional)_ a free **Groq API key** from [console.groq.com/keys](https://console.groq.com/keys) for the backup AI
- _(Optional)_ a free **Supabase** project to share accounts with the live app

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

Copy `.env.example` to `.env` and add your keys:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key            # optional backup AI
SUPABASE_URL=https://your-project.supabase.co   # optional: leave both empty to use a local file
SUPABASE_SECRET_KEY=sb_secret_your_key
```

> `.env`, `.streamlit/secrets.toml` and `data/` are listed in `.gitignore` and must never be committed.

**Optional: Continue with Google on your laptop.** After creating a Google OAuth client (see [Deployment, step 3](#step-3--google-sign-in-google-cloud)), run:

```bash
python scripts/setup_google_login.py
```

It asks for the Client ID, Client secret and your local port, then writes `.streamlit/secrets.toml` for you.

### 4. Run

```bash
streamlit run app.py --server.port 8502
```

Open `http://localhost:8502`, create an account (or continue with Google) and start building. Check your AI configuration at any time:

```bash
python scripts/check_gemini.py
```

### Configuration reference

| Setting | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | _(required)_ | Google Gemini API key |
| `GEMINI_MODEL` / `GEMINI_FALLBACK_MODEL` | `gemini-3.8-flash` / `gemini-3.6-flash` | Primary and fallback models |
| `GEMINI_THINKING_LEVEL` | `minimal` | Reasoning depth; `minimal` is fastest |
| `GEMINI_RETRY_ROUNDS` | `3` | Retry rounds across all models |
| `GEMINI_TIMEOUT_SECONDS` / `GEMINI_TIME_BUDGET_SECONDS` | `25` / `15` | Time limit for one reply / no new attempt after this |
| `AI_SESSION_LIMIT` / `AI_COOLDOWN_SECONDS` | `40` / `3` | Per-session AI usage protection |
| `GROQ_API_KEY` | empty (off) | Backup AI when Gemini is out of quota or overloaded |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Backup model |
| `SUPABASE_URL` / `SUPABASE_SECRET_KEY` | empty | Cloud database for accounts and saved work (required on Streamlit Cloud) |
| `RESUMEAI_DB_PATH` | `data/resumeai.db` | Local SQLite file used when Supabase is not set |
| `[auth]` + `[auth.google]` (secrets.toml) | not set | Turns on **Continue with Google** |

---

## ☁️ Deployment end to end

```mermaid
flowchart LR
    DEV[Laptop<br>code + .env] -->|git push| GH[GitHub<br>code only, no secrets]
    GH -->|auto redeploy| SC[Streamlit Community Cloud]
    SEC[(Streamlit Secrets<br>Gemini · Groq · Supabase · Google)] --> SC
    SC --> LIVE[🌐 resumeai-perarasu.streamlit.app]
    LIVE <--> SB[(Supabase<br>accounts + work)]
    LIVE <--> GO[Google sign-in]
    LIVE --> AI[Gemini / Groq]
```

**The app was deployed once. Every `git push` to `main` redeploys the same link automatically in 2–3 minutes.**

### Step 1 · Supabase (database)

1. Create a free project at [supabase.com](https://supabase.com).
2. **SQL Editor → New query**, paste [`docs/supabase_schema.sql`](docs/supabase_schema.sql), click **Run**. This creates `app_users` and `workspaces` with Row Level Security on.
3. Copy the **Project URL** and a **Secret key** (`sb_secret_…`) from **Project Settings → API Keys**. Never use the publishable key here.

### Step 2 · Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io), **Create app**, choose this repository, branch `main`, main file `app.py`.
2. **Advanced settings → Python 3.11.**
3. **Secrets** (plain keys first, `[auth]` tables last):

   ```toml
   GEMINI_API_KEY = "your_gemini_api_key"
   GROQ_API_KEY = "your_groq_api_key"
   SUPABASE_URL = "https://your-project.supabase.co"
   SUPABASE_SECRET_KEY = "your_supabase_secret_key"

   [auth]
   redirect_uri = "https://resumeai-perarasu.streamlit.app/oauth2callback"
   cookie_secret = "a_long_random_string"

   [auth.google]
   client_id = "your_client_id.apps.googleusercontent.com"
   client_secret = "your_client_secret"
   server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
   ```

### Step 3 · Google sign-in (Google Cloud)

1. [console.cloud.google.com](https://console.cloud.google.com) → create a project → **Google Auth Platform → Get started** (app name, support email, **External**, contact email).
2. **Clients → Create client → Web application**, with these **Authorized redirect URIs**:
   - `https://resumeai-perarasu.streamlit.app/oauth2callback`
   - `http://localhost:8502/oauth2callback` (local testing)
3. **Branding:** home page `https://resumeai-perarasu.streamlit.app`, privacy policy `https://resumeai-perarasu.streamlit.app/?page=privacy`, authorized domain, developer email → **Save**.
4. **Audience → Publish app → In production.** Anyone with a Google account can now sign in (only name and email are requested).

### Step 4 · Release checklist

```powershell
python -m pytest -q                       # 411 passed
git status                                # .env, secrets.toml, data/ must NOT appear
git add -A
git grep --cached -n -I -E "AIza[0-9A-Za-z_-]{30}|gsk_[0-9A-Za-z]{30}|GOCSPX-[0-9A-Za-z_-]{10}"   # must print nothing
git commit -m "Release"
git push                                  # live app redeploys automatically
```

Then verify on the live app: login page and Google button appear · sign-up works · **Settings** shows *Secure cloud database* · a resume generates · log out and in again keeps the work · `/?page=privacy` opens without login.

---

## 🧩 Challenges and solutions

### AI reliability

| Problem | Cause | Solution |
|---|---|---|
| "AI is busy" errors (HTTP 503) | Free Gemini models overloaded at peak times | Retry rounds across a model chain with back-off, inside a 15-second time budget |
| Slow sections | Default "thinking" made the model reason at length | Thinking level `minimal`, 25 s timeout and time budget |
| "3 attempts on 5 models" failures | Extra models included image and non-text models | Non-text models filtered automatically; extra models made optional |
| Quota exhausted (HTTP 429) | Free daily limit reached | Quota-limited models dropped from the chain, clear daily vs per-minute messages, Groq backup |
| Backup still not used when Gemini was overloaded | Backup was triggered only by 429 | Backup now also answers after retries fail with 5xx/timeouts, with an honest notice |
| Backup model "not found" | First Groq model was retired by the provider | Switched to `openai/gpt-oss-120b` and added a model check to the diagnostic script |

### Documents, templates and checks

| Problem | Cause | Solution |
|---|---|---|
| Wasted second page in PDFs | A few lines overflowed | Smart one-page fit that tightens spacing within safe limits |
| Sections split awkwardly | `KeepTogether` moved whole sections | `CondPageBreak` so a heading moves only when space is short |
| "Future dates" flagged wrongly | The model did not know today's date | Today's date added to every prompt that judges dates |
| Word files needed repair | Borders/shading written out of schema order | Elements written in the order the Word schema requires |
| Job Match read "rest" as REST APIs | Case-insensitive match | Exact-case aliases for ambiguous skills |
| Resume Checker graded language lines | Every line treated as a bullet | Non-achievement sections skipped |

### Accounts, authentication and UI

| Problem | Cause | Solution |
|---|---|---|
| Change-password form jumped around and errors were hidden | Form lived inside a scrolling pop-up and cleared itself on error | Dedicated **Account Settings** page with fixed cards; fields kept on error, cleared only on success |
| New password seemed "wrong" at login | Browser autofilled the old saved password; failed change looked successful | `autocomplete` hints on every field, clear success/error messages, end-to-end test (change → log out → log in) |
| Google button showed raw, unstyled page | Inline SVG inside `<style>` was stripped by the HTML sanitiser | Google logo embedded as a base64 data URI |
| Only test users could use Google sign-in | OAuth app in *Testing* status | Added a public **Privacy Policy** page, completed Branding, published the app (*In production*) |
| Cards of different heights; buttons misaligned | Content length varied per card | Equal-height card CSS, uniform 4-column grids, fixed-height template descriptions; hover movement removed |
| Empty gap under the profile form | Preview column taller than the form | Form card stretches to the row height; preview fits the screen |
| Pages said "nothing is saved" after accounts launched | Old wording from the session-only version | All storage wording updated to match saved accounts |
| Test failed after Google was configured locally | Test read the real `secrets.toml` | Test now overrides secrets explicitly |
| Local work lost on Streamlit Cloud restart | Cloud file system is wiped on restart | Supabase database for accounts and work; SQLite only for local runs |

### Deployment and source control

| Problem | Cause | Solution |
|---|---|---|
| "Invalid format" in Streamlit Secrets | Unquoted values and stray characters | Valid TOML: one key per line, straight double quotes, `[auth]` tables last |
| Code failed only on Python 3.11 | Nested f-string syntax allowed only in 3.12+ | Rewritten and compiled with Python 3.11 before release |
| `git push` rejected ("fetch first") | README edited on GitHub | `git pull --rebase`, then push |
| `git grep … --cached` error | Option placed after the pattern | `git grep --cached …` (options before the pattern) |
| Secret scan matched the setup guide | Placeholder `sb_secret_xxx…` looked like a key | Verified as a placeholder; documentation uses obvious dummy values |
| Setup script rejected the port | A full URL was typed instead of the port number | Script asks for the number only (for example `8502`) |

---

## 🧪 Testing

```bash
pip install -r requirements-dev.txt
python -m pytest -q            # 411 offline tests, no API key or internet needed
python -m pytest -m live -q    # optional: real Gemini calls (uses your quota)
```

The suite covers settings, the AI gateway (retries, model chain, time budget, quota, overload and backup),
**accounts** (hashing, sign-up, log-in, lockout, change password, delete account, workspace save/restore,
Supabase request format, login gate, Google button, public privacy page), every template in PDF and Word,
ATS checks, profile import, the instant tools, HTML escaping and Streamlit page smoke tests.
Each test uses its own throw-away database; network calls are faked. A manual checklist is in [`docs/TEST_PLAN.md`](docs/TEST_PLAN.md).

---

## 🔒 Responsible AI and privacy

- ResumeAI uses only the facts the user enters. Prompts forbid invented experience, employers, certifications and numbers.
- Phrase Library content uses `[placeholders]` for anything the user must supply, and the Apply-Ready check flags any left behind.
- Scores (ATS, match, readiness, interview) are **estimates**, not results from a commercial ATS.
- Text sent to AI goes to Google Gemini, and to Groq only when the backup is switched on and Gemini is busy or out of quota. On free tiers, providers may use submitted content to improve their products, so users are advised not to enter sensitive data.
- Accounts and work are stored in Supabase, visible only to their owner, and can be deleted at any time from **Settings**. Full details: [Privacy Policy](https://resumeai-perarasu.streamlit.app/?page=privacy).

---

## 🧭 Known limitations

- **Free AI quotas:** the free Gemini and Groq tiers allow a limited number of requests per day, shared by all users of one key. Enabling billing removes this limit.
- **No email password reset yet:** a forgotten password is reset by the app owner (see `docs/ACCOUNTS_SETUP.md`); Google users are unaffected.
- **Free database pausing:** Supabase may pause an inactive free project; it is restored from the Supabase dashboard with no data loss.
- **Backup quality:** Groq backup answers may differ from Gemini's; the app labels them so users review them.

## 🗺️ Roadmap

- Password reset by email
- Drag-and-drop section ordering
- Resume translation (for example Tamil and Hindi)
- Shareable online resume link
- Admin dashboard with usage statistics

---

## 🙏 Acknowledgements

- [Streamlit](https://streamlit.io), [Google Gemini](https://ai.google.dev), [Groq](https://groq.com), [Supabase](https://supabase.com), [Authlib](https://authlib.org)
- [ReportLab](https://www.reportlab.com), [python-docx](https://python-docx.readthedocs.io), [pypdf](https://pypdf.readthedocs.io)
- Fonts: Carlito (© tyPoland Łukasz Dziedzic) and Caladea (© Huerta Tipográfica), under the [SIL Open Font Licence](assets/fonts/OFL-LICENSE.txt)
- UX research: Zety, Resume Now, Teal, Jobscan, Canva, Resume Worded, Kickresume

## 👤 Author

**Perarasu M** · B.Tech Information Technology · [GitHub @perarasu2713](https://github.com/perarasu2713)

Developed during an internship at **Wyntrix Innovation OPC Private Limited**.

## 📄 Licence

This project was developed for Wyntrix Innovation OPC Private Limited. All rights reserved unless the client grants
another licence. Bundled fonts are licensed separately under the SIL Open Font Licence.

# Accounts and saved work: setup guide

ResumeAI has a login page. Anyone can create a free account with email
and password, or continue with Google. Each user's work (profile, resume,
cover letter, analyses, job tracker, versions, template choice) is saved
automatically and restored the next time they log in.

| Where the app runs | Where accounts and work are saved | Setup needed |
|---|---|---|
| Your laptop, no extra settings | `data/resumeai.db` (local SQLite file, ignored by Git) | None |
| Streamlit Cloud | Free Supabase database | Part 1 below (required) |
| Either, with Google login | Same as above | Part 2 below (optional) |

> Streamlit Cloud wipes files written by the app whenever it restarts or
> you push new code. That is why the cloud version must use Supabase.

---

## Part 1: Supabase database (required for Streamlit Cloud)

1. Go to https://supabase.com, sign up, and click **New project**.
   Choose a name (for example `resumeai`), a strong database password and
   the region closest to your users (for India: **Mumbai, ap-south-1**).
2. Wait about 2 minutes for the project to start.
3. Open **SQL Editor → New query**, paste the contents of
   `docs/supabase_schema.sql`, and click **Run**. You should see
   "Success. No rows returned".
4. Open **Project Settings → API Keys** (and **Data API** for the URL) and copy:
   * the **Project URL**, like `https://abcdxyz.supabase.co`
   * a **Secret key** (`sb_secret_...`). Click *Reveal* to see it.
     On older projects this is the `service_role` key (starts with `eyJ`).
   Never use the publishable/anon key here, and never share the secret key.
5. On Streamlit Cloud: **your app → ⋮ → Settings → Secrets**, add:

   ```toml
   SUPABASE_URL = "https://abcdxyz.supabase.co"
   SUPABASE_SECRET_KEY = "sb_secret_xxxxxxxxxxxxxxxx"
   ```

   Keep your existing `GEMINI_API_KEY` (and `GROQ_API_KEY`) lines. Click **Save**.
6. To use the same database on your laptop, put the same two lines in your
   `.env` file (without the quotes and spaces: `SUPABASE_URL=https://...`).

Check: create an account on the live app, then in Supabase open
**Table Editor → app_users**. You should see your email and a long
`scrypt$...` hash, never the password itself.

---

## Part 2: "Continue with Google" (optional)

The Google button appears on the login page only when this is configured.

**Shortcut for your laptop:** after steps 1–4 below, run
`python scripts/setup_google_login.py`, paste the Client ID and secret, and
enter the port you use (for example `8502`). It writes
`.streamlit/secrets.toml` for you and prints the exact block for Streamlit Cloud.

1. Open https://console.cloud.google.com and create a project (for example `ResumeAI`).
2. Go to **Google Auth Platform** (APIs & Services → OAuth consent screen):
   * **Branding**: app name `ResumeAI`, your support email.
   * **Audience**: User type **External**. While the app is in *Testing*,
     only the test users you add can sign in. Click **Publish app** so anyone can.
3. **Clients → Create client → Web application**. Under
   **Authorized redirect URIs** add both:
   * `https://resumeai-perarasu.streamlit.app/oauth2callback`
   * `http://localhost:8501/oauth2callback`
   * `http://localhost:8502/oauth2callback` (if you run on port 8502)
4. Copy the **Client ID** and **Client secret**.
5. Make a cookie secret (any long random text). In a terminal:

   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

6. On Streamlit Cloud → **Secrets**, add (at the end, after the root-level keys):

   ```toml
   [auth]
   redirect_uri = "https://resumeai-perarasu.streamlit.app/oauth2callback"
   cookie_secret = "PASTE_THE_RANDOM_TEXT"

   [auth.google]
   client_id = "PASTE_CLIENT_ID.apps.googleusercontent.com"
   client_secret = "PASTE_CLIENT_SECRET"
   server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
   ```

   Important: `[auth]` sections must come **after** all the plain
   `NAME = "value"` lines, otherwise TOML puts those lines inside `[auth]`.

7. For your laptop, Google settings must go in `.streamlit/secrets.toml`
   (not `.env`), with `redirect_uri = "http://localhost:8501/oauth2callback"`.
   Run the app on port 8501 for Google login to work locally.
   `.streamlit/secrets.toml` is already ignored by Git.

A Google account and an email/password account are kept separate, even with
the same email address, so nobody can reach someone's Google workspace by
registering a password account with their email.

---

## How it works (for the report)

* **Passwords**: stored only as salted **scrypt** hashes (Python standard
  library). Log-in compares hashes in constant time. Wrong email and wrong
  password show the same message. After 5 failed attempts, the session waits 60 s.
* **Gate**: `modules/login.py → require_login()` runs before the sidebar.
  Without a logged-in user only the login page is drawn and the script stops.
* **Saving**: `services/workspace_service.py` takes a snapshot of the user's
  work at the end of every interaction and saves it only when it changed.
* **Storage**: `services/storage_service.py` talks to Supabase's REST API
  with `requests` (no new SDK), or to SQLite locally.
* **Account menu** (sidebar): log out, change password, delete account
  and all saved work.
* **Forgot password**: there is no email reset yet. The owner can reset a
  user by deleting their row in Supabase **app_users**; the user then signs up
  again with the same email and their saved work comes back. Do this only when
  the real user asks, and tell them to sign up again straight away.

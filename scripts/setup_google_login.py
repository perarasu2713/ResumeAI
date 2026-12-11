"""
Set up "Continue with Google" for ResumeAI on this computer.

Run from the project folder:

    python scripts/setup_google_login.py

It asks for the Client ID and Client secret from Google Cloud, creates a
random cookie secret, and writes the [auth] settings to
.streamlit/secrets.toml (kept out of Git). Existing settings in that
file are preserved; an old [auth] block is replaced.

It also prints the exact block to paste into Streamlit Cloud -> Settings
-> Secrets for the live app.
"""

import re
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / ".streamlit" / "secrets.toml"
LIVE_URL = "https://resumeai-perarasu.streamlit.app"
METADATA = "https://accounts.google.com/.well-known/openid-configuration"


def auth_block(redirect_uri, cookie_secret, client_id, client_secret):
    return (
        "[auth]\n"
        f'redirect_uri = "{redirect_uri}"\n'
        f'cookie_secret = "{cookie_secret}"\n\n'
        "[auth.google]\n"
        f'client_id = "{client_id}"\n'
        f'client_secret = "{client_secret}"\n'
        f'server_metadata_url = "{METADATA}"\n'
    )


def without_auth(text):
    """Remove any existing [auth] / [auth.*] tables, keep everything else."""

    kept, skipping = [], False

    for line in text.splitlines():
        header = re.match(r"^\s*\[([^\]]+)\]\s*$", line)

        if header:
            skipping = header.group(1).strip().split(".")[0] == "auth"

        if not skipping:
            kept.append(line)

    return "\n".join(kept).rstrip() + "\n" if kept else ""


def ask(prompt, pattern=None):
    while True:
        value = input(prompt).strip().strip('"').strip("'")
        if value and (pattern is None or re.search(pattern, value)):
            return value
        print("  That does not look right, please paste it again.")


def main():

    print("\nResumeAI - Google login setup\n")
    print("Paste the values from Google Cloud -> Google Auth Platform -> Clients.\n")

    client_id = ask("Client ID: ", r"\.apps\.googleusercontent\.com$")
    client_secret = ask("Client secret: ")
    port = input("Local port you run Streamlit on [8501]: ").strip() or "8501"

    if not port.isdigit():
        sys.exit("The port must be a number, for example 8501.")

    local_redirect = f"http://localhost:{port}/oauth2callback"
    cookie = secrets.token_hex(32)

    SECRETS.parent.mkdir(exist_ok=True)
    existing = SECRETS.read_text(encoding="utf-8") if SECRETS.exists() else ""
    base = without_auth(existing)

    SECRETS.write_text(
        (base + "\n" if base else "") + auth_block(local_redirect, cookie, client_id, client_secret),
        encoding="utf-8",
    )

    print(f"\nSaved Google login settings to {SECRETS.relative_to(ROOT)} (this file is ignored by Git).")
    print("\n1) In Google Cloud, make sure these Authorized redirect URIs are added to the client:")
    print(f"     {local_redirect}")
    print(f"     {LIVE_URL}/oauth2callback")
    print(f"\n2) Start the app on the same port:  streamlit run app.py --server.port {port}")
    print("\n3) For the live app, paste this at the END of Streamlit Cloud -> Settings -> Secrets:\n")
    print(auth_block(f"{LIVE_URL}/oauth2callback", secrets.token_hex(32), client_id, client_secret))


if __name__ == "__main__":
    main()

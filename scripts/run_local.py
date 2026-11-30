"""Run My Brain on this computer. Started by start-windows.bat / start-mac.command.

Private files live OUTSIDE the project folder, in <home>/MyBrain-data/, so the project folder
can always be uploaded to GitHub safely:
  my-brain-settings.env   password, keys, secrets
  mybrain.db              your data
  MY-SECRETS.txt          values to paste into Render and GitHub

First run asks for a login password (and optionally a Groq key). Then the app starts at
http://localhost:8000 and the browser opens.
"""
import getpass
import os
import secrets
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
DATA = Path(os.environ.get("MYBRAIN_DATA", Path.home() / "MyBrain-data"))
ENV = DATA / "my-brain-settings.env"
DB = DATA / "mybrain.db"
SECRETS_FILE = DATA / "MY-SECRETS.txt"
PORT = int(os.environ.get("PORT", "8000"))


def ask_password() -> str:
    while True:
        pw = getpass.getpass("Choose a login password (at least 10 characters, typing is hidden): ").strip()
        if len(pw) < 10:
            print("  Too short, try again.")
            continue
        if getpass.getpass("Type it again: ").strip() != pw:
            print("  They don't match, try again.")
            continue
        return pw


def first_setup() -> None:
    print("\n=== My Brain - first-time setup ===\n")
    password = ask_password()
    groq = input("Groq API key (from https://console.groq.com/keys) - paste it, or press Enter to skip for now: ").strip()
    jwt_secret = secrets.token_urlsafe(32)
    cron_secret = secrets.token_urlsafe(32)
    backup_pass = secrets.token_urlsafe(24)
    topic = f"mybrain-{secrets.token_hex(12)}"

    text = (BACKEND / ".env.example").read_text(encoding="utf-8")
    values = {
        "APP_PASSWORD": password, "GROQ_API_KEY": groq, "JWT_SECRET": jwt_secret, "CRON_SECRET": cron_secret,
        "NTFY_TOPIC": topic, "SCHEDULER_MODE": "local", "APP_URL": f"http://localhost:{PORT}/",
        "DATABASE_URL": f"sqlite:///{DB.as_posix()}",
    }
    lines = []
    for line in text.splitlines():
        key = line.split("=", 1)[0]
        lines.append(f"{key}={values[key]}" if key in values and not line.startswith("#") else line)
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")

    SECRETS_FILE.write_text(f"""MY BRAIN - PRIVATE VALUES (never share, never upload)
=====================================================
You will paste these into Render and GitHub (see DEPLOY.md).

JWT_SECRET         = {jwt_secret}
CRON_SECRET        = {cron_secret}
BACKUP_PASSPHRASE  = {backup_pass}
NTFY_TOPIC         = {topic}

APP_PASSWORD       = the password you just chose
GROQ_API_KEY       = {groq or "(not set yet)"}

To change the password or add the Groq key on this computer:
open my-brain-settings.env (in this same folder) with Notepad / TextEdit,
edit the line APP_PASSWORD=... or GROQ_API_KEY=..., save, then close and re-open My Brain.
""", encoding="utf-8")
    print(f"\nSaved. Your private files are in: {DATA}\n")
    open_folder(DATA)


def open_folder(path: Path) -> None:
    if os.environ.get("NO_BROWSER"):
        return
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            import subprocess

            subprocess.Popen(["open", str(path)])
        else:
            import subprocess

            subprocess.Popen(["xdg-open", str(path)])
    except Exception:  # noqa: BLE001
        pass


def migrate() -> None:
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    command.upgrade(cfg, "head")


def main() -> None:
    os.chdir(BACKEND)
    sys.path.insert(0, str(BACKEND))
    DATA.mkdir(parents=True, exist_ok=True)
    os.environ["MYBRAIN_ENV_FILE"] = str(ENV)  # read by app.config before anything imports it
    if not ENV.exists():
        first_setup()
    print(f"Private files: {DATA}")
    if not (ROOT / "frontend" / "dist" / "index.html").exists():
        print("Warning: frontend/dist is missing, so only the API will run.")
    migrate()

    url = f"http://localhost:{PORT}/"
    print(f"\n  My Brain is running at {url}\n  Keep this window open. Close it to stop My Brain.\n")
    if not os.environ.get("NO_BROWSER"):
        threading.Timer(2.5, lambda: webbrowser.open(url)).start()

    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=PORT, log_level="warning")


if __name__ == "__main__":
    main()

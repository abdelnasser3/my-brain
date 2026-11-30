"""Create my-brain.zip for handing the project to another GitHub account.

Builds the website first (frontend/dist is included so the friend's computer needs no Node.js).
Excludes secrets (.env, MY-SECRETS.txt, deploy.env), local databases, virtualenvs and node_modules.
Usage:  python3 scripts/make_zip.py
"""
import fnmatch
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "my-brain.zip"

EXCLUDE_DIRS = {".git", ".venv", "venv", "node_modules", "dist", "__pycache__", ".pytest_cache", ".idea", ".vscode", "backups"}
EXCLUDE_FILES = ["MY-SECRETS.txt", "deploy.env", "*.tsbuildinfo", ".env", "*.env", "*.db", "*.db-journal", "*.pyc", "*.zip", ".DS_Store", "*.json.gpg", "my-brain-backup-*.json"]
KEEP = {".env.example"}


def excluded(name: str) -> bool:
    if name in KEEP:
        return False
    return any(fnmatch.fnmatch(name, pat) for pat in EXCLUDE_FILES)


def build_frontend() -> None:
    npm = shutil.which("npm")
    if not npm:
        sys.exit("npm not found: install Node.js to build the website before zipping.")
    front = ROOT / "frontend"
    if not (front / "node_modules").exists():
        subprocess.run([npm, "ci"], cwd=front, check=True)
    env = {**os.environ, "VITE_API_URL": "", "VITE_BASE": "/"}
    subprocess.run([npm, "run", "build"], cwd=front, env=env, check=True, capture_output=True)
    for leftover in front.glob("*.tsbuildinfo"):
        leftover.unlink()
    print("Built the website (frontend/dist).")


def main() -> None:
    build_frontend()
    count = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in os.walk(ROOT):
            rel = Path(dirpath).relative_to(ROOT)
            dirnames[:] = [d for d in dirnames
                           if d not in EXCLUDE_DIRS or (d == "dist" and rel == Path("frontend"))]
            for f in filenames:
                if excluded(f):
                    continue
                path = Path(dirpath) / f
                zf.write(path, Path("my-brain") / path.relative_to(ROOT))
                count += 1
    with zipfile.ZipFile(OUT) as zf:
        names = zf.namelist()
        bad = [n for n in names if n.endswith(("/.env", ".db", "MY-SECRETS.txt", "deploy.env"))]
        if "my-brain/frontend/dist/index.html" not in names:
            bad.append("(website build missing)")
    if bad:
        OUT.unlink()
        sys.exit(f"Refusing to create zip: secret/database files found: {bad}")
    print(f"Created {OUT} ({count} files, {OUT.stat().st_size // 1024} KB). No .env or database inside.")


if __name__ == "__main__":
    main()

# My Brain — setup guide (no coding needed)

This guide is for the person who will own My Brain. Everything is double-clicks and website clicks.

**What you'll have at the end**
- My Brain on your computer: `http://localhost:8000`
- My Brain online, from anywhere (phone too): `https://<your-github-username>.github.io/my-brain/`

**What you need:** a computer (Windows or Mac), the Chrome or Edge browser, internet, and about 45 minutes the first time.

**Two folders to know**
- `my-brain` = the program. Safe to upload to GitHub.
- `MyBrain-data` = your private files (password, data, secrets). It's created automatically **outside** the program folder and is **never** uploaded.

---

## Part 1 — Run it on your computer (10 min)

1. Unzip `my-brain.zip` into a folder you'll keep, e.g. `Documents\my-brain`. Don't run it from inside the zip.
2. Open the `my-brain` folder and double-click:
   - **Windows:** `start-windows.bat`
     If a blue "Windows protected your PC" box appears: **More info** → **Run anyway**.
   - **Mac:** right-click `start-mac.command` → **Open** → **Open**.
3. A black window opens. The first time, it downloads what it needs (1–3 minutes).
4. It asks you to **choose a password** (10+ characters; nothing appears while you type, that's normal). Type it twice.
5. It asks for a **Groq API key**. Press **Enter** to skip for now.
6. Your **`MyBrain-data`** folder opens by itself (Windows: `C:\Users\<you>\MyBrain-data`, Mac: your home folder). It contains **`MY-SECRETS.txt`**; you'll copy values from it later.
7. Your browser opens My Brain. Log in with your password.

To use My Brain on your computer later: double-click the start file again. Closing the black window stops it.

## Part 2 — Phone notifications (2 min)

8. On your phone, install the **ntfy** app (Play Store / App Store).
9. In the app: **+** → type the `NTFY_TOPIC` from `MY-SECRETS.txt` → **Subscribe**.

## Part 3 — Free AI key (3 min)

10. Go to https://console.groq.com → sign in → **API Keys** → **Create API Key** → copy it.
11. In `MyBrain-data`, open **`my-brain-settings.env`** with Notepad (Mac: TextEdit) → find `GROQ_API_KEY=` → paste the key right after the `=` → save.
12. Close the black window and double-click the start file again. My Brain → **Settings** → **AI (Groq)** shows *Connected*.
13. Try it: open **Assistant** and type `صرفت 350 جنيه على أوبر النهارده`.

## Part 4 — Put it on GitHub, in the browser (10 min)

14. Go to https://github.com/new
    - Repository name: `my-brain`
    - **Public** (free hosting needs public; only the program goes there, never `MyBrain-data`)
    - Don't tick "Add a README" → **Create repository**.
15. On the new empty page, click the link **uploading an existing file**.
16. **Upload 1:** open your `my-brain` folder on the computer → drag the **`backend`** folder onto the GitHub page.
    Wait until the file list stops growing (about 57 files) → scroll down → **Commit changes**.
17. **Upload 2:** on the repository page → **Add file** → **Upload files**.
    In your `my-brain` folder, select **everything except `backend`** (Windows: `Ctrl+A`, then `Ctrl`+click `backend` to unselect it).
    - **Mac first:** in Finder press `Cmd + Shift + .` so the hidden `.github` folder and `.gitignore` file appear.

    Drag the selection onto the page → wait (about 55 files) → **Commit changes**.
18. **Check:** the repository's main page must list a **`.github`** folder.
    If it's missing: **Add file** → **Create new file** → name it `.github/workflows/deploy-pages.yml`. Open the same file from your folder with Notepad, copy all of it, paste it in → **Commit changes**. Repeat for `cron-tick.yml` and `backup.yml`.

## Part 5 — Online database (5 min)

19. https://supabase.com → **Start your project** → **Continue with GitHub**.
20. **New project** → Name: `my-brain` → Region: **Frankfurt** → database password: **letters and numbers only** → save it somewhere → **Create**.
21. When it's ready: **Connect** (top) → **Session pooler** → copy the address. It looks like:
    `postgresql://postgres.abcd:[YOUR-PASSWORD]@aws-0-eu-central-1.pooler.supabase.com:5432/postgres`
    Replace `[YOUR-PASSWORD]` (including the brackets) with the database password from step 20.

## Part 6 — Online server (10 min)

22. https://render.com → **Get Started** → **GitHub** (sign in with GitHub).
23. **New +** → **Web Service** → choose the `my-brain` repository (click **Configure account** first if it isn't listed).
24. Fill in:

    | Field | Value |
    |---|---|
    | Name | `my-brain-api` |
    | Language | Python 3 |
    | Branch | `main` |
    | Root Directory | `backend` |
    | Build Command | `pip install -r requirements.txt` |
    | Start Command | `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
    | Instance Type | **Free** |

25. **Environment Variables** → add each one:

    | Key | Value |
    |---|---|
    | `PYTHON_VERSION` | `3.12.7` |
    | `DATABASE_URL` | the address from step 21 |
    | `GROQ_API_KEY` | your Groq key |
    | `APP_PASSWORD` | your website password (10+ characters) |
    | `JWT_SECRET` | from `MY-SECRETS.txt` |
    | `CRON_SECRET` | from `MY-SECRETS.txt` |
    | `NTFY_TOPIC` | from `MY-SECRETS.txt` |
    | `FRONTEND_ORIGIN` | `https://<your-github-username>.github.io` |
    | `APP_URL` | `https://<your-github-username>.github.io/my-brain/` |
    | `SCHEDULER_MODE` | `external` |

26. **Deploy Web Service** → wait until it says **Live** (3–5 min).
27. Copy the address at the top (like `https://my-brain-api-xxxx.onrender.com`).
    Open it with `/api/health` added at the end → you should see `{"status":"ok"}`.

## Part 7 — Connect the website (5 min)

On your repository page `https://github.com/<your-github-username>/my-brain`:

28. **Settings** → **Pages** → **Source**: **GitHub Actions**.
29. **Settings** → **Secrets and variables** → **Actions**:
    - Tab **Variables** → **New repository variable** → Name `VITE_API_URL` → Value: the address from step 27.
    - Tab **Secrets** → **New repository secret**, three times:
      - `BACKEND_URL` = the address from step 27
      - `CRON_SECRET` = from `MY-SECRETS.txt`
      - `BACKUP_PASSPHRASE` = from `MY-SECRETS.txt`
30. **Actions** tab → if asked, **I understand my workflows, go ahead and enable them**.
31. Left list → **Deploy Pages** → **Run workflow** → **Run workflow**. Wait for the green ✓ (about 2 min).
32. Left list → **Cron tick** → **Run workflow**. A green ✓ means reminders are connected.

## Part 8 — Use it 🎉

33. Open `https://<your-github-username>.github.io/my-brain/` → log in with the `APP_PASSWORD` from step 25.
    The first load can take up to 50 seconds while the free server wakes up.
34. **Settings** → **Send test notification** → it arrives on your phone.
35. Phone: open the website → browser menu → **Add to Home screen**.
36. Optional, to move data from your computer to the website: computer → **Settings** → **Download backup**. Then website → **Settings** → **Restore from backup**.

The computer copy and the website copy have **separate data**. Use the website day to day.

---

## Getting a new version

1. Close the black window.
2. Unzip the new `my-brain.zip` **into the same place** → **Replace all**. Nothing in `MyBrain-data` is touched.
3. Repeat **Upload 1** and **Upload 2** (steps 16–17) on GitHub: **Add file** → **Upload files** → drag → **Commit changes**. Same-named files are replaced.
4. The website and server update by themselves in about 5 minutes.

## Changing your password

- **Computer:** `MyBrain-data/my-brain-settings.env` → edit `APP_PASSWORD=` → save → restart the start file.
- **Website:** Render → `my-brain-api` → **Environment** → edit `APP_PASSWORD` → **Save** (it restarts by itself).

## Who can see it?

- Anyone with the link sees only the **login screen**. Without the password they can't see anything.
- After 5 wrong passwords, that network is blocked for 15 minutes.
- Never share or upload anything from `MyBrain-data`, or the ntfy topic name.

## Backups (automatic)

Every night an encrypted backup of the website's data is saved for 30 days: repository → **Actions** → **Backup** → newest run → **Artifacts**.
To restore one, ask whoever set this up (it needs the `BACKUP_PASSPHRASE`).

## If something goes wrong

| Problem | Fix |
|---|---|
| Black window closes immediately | Run it again; check your internet. On Windows, make sure you unzipped first. |
| Upload page won't take the folder | Use Chrome or Edge, and drag the folder itself (the "choose your files" button can't pick folders). |
| `.github` folder missing on GitHub | Do step 18. |
| Website says "Can't reach the server" | Wait 50 s and refresh. Open the Render address + `/api/health` to check. |
| Website login gives a network error | `FRONTEND_ORIGIN` on Render must be exactly `https://<your-github-username>.github.io` (no `/` at the end). |
| Render says "Refusing to start" | `APP_PASSWORD` is shorter than 10 characters, or a secret was pasted wrong. |
| Deploy Pages was skipped | The `VITE_API_URL` variable is missing (step 29), then run it again (step 31). |
| No phone notifications | The ntfy app must be subscribed to exactly the `NTFY_TOPIC`. Use Settings → Send test notification. |

# Gaurya Farm Dashboard

A small, self-hosted Flask app that turns the Gaurya Farm "Digital Dairy
Record" Excel workbook into a login-protected web dashboard: milk
production, sales, herd composition, vendor dues, feed inventory, and
disease/treatment logs.

Upload the workbook once — it's parsed and cached on disk (`cache/data.json`),
so the dashboard keeps showing that data on every future visit until you
upload a newer file.

## Features

- **Login-protected** — nothing is visible until you sign in.
- **Upload & cache** — drop in the `.xlsx` file; it's parsed server-side
  and the result is cached, so page loads don't require re-parsing.
- **Full analysis dashboard** (`templates/index.html` + Chart.js):
  - Daily milk production (morning / evening / total)
  - Milk sold vs. self-use
  - Buttermilk & ghee production trends
  - Herd breed mix & pregnancy status
  - Cow / calf disease frequency
  - Outstanding vendor dues (top vendors table)
  - Feed inventory with low-stock flags
- **Defensive parser** (`parser.py`) — the source workbook is a set of
  Google-Form-style response sheets with inconsistent types (numbers
  stored as text, stray header rows, free text). Every extractor
  coerces safely and skips bad rows instead of crashing.

## Project layout

```
gaurya-farm-dashboard/
├── app.py                 # Flask app: login, upload, cache, API (the live app)
├── parser.py               # Excel → JSON extraction logic
├── build_static.py          # regenerates docs/ snapshot from a workbook
├── login.html               # sign-in page (live app)
├── index.html               # dashboard shell (live app, fetches /api/data)
├── requirements.txt
├── run.sh / run.bat          # one-command local launcher
├── .env.example              # copy to .env and fill in real credentials
├── static/
│   ├── css/style.css
│   ├── js/dashboard.js        # live app: fetches /api/data
│   └── js/dashboard-static.js  # static snapshot: reads window.FARM_DATA
├── docs/                     # GitHub Pages: static read-only snapshot
│   ├── index.html               # no login, no upload — relative asset paths
│   └── static/                  # copy of css + dashboard-static.js + data.js
├── uploads/                  # raw uploaded workbooks (gitignored)
└── cache/                    # data.json cache (gitignored)
```

`login.html` and `index.html` sit at the repo root next to `app.py` (Flask
is pointed at `template_folder="."`), rather than in a nested
`templates/` folder — easier to find when browsing the repo.

> **Note on GitHub's landing page:** GitHub always shows `README.md` on a
> repo's main page — that's fixed platform behavior and applies to every
> repo, not something this project controls. The actual login page only
> renders when the Flask app is *running* (locally or wherever you deploy
> it) — GitHub itself doesn't execute `app.py`. If you want a public
> `github.io` page instead, that requires a **static** front page (GitHub
> Pages can't run Python/Flask) that links out to your hosted app.

## Run locally

**One command:**

```bash
./run.sh          # macOS / Linux
run.bat           # Windows
```

That's it — first run creates a virtual environment, installs
dependencies, generates a `.env` with a random session secret and the
default login (`admin` / `gaurya2026`), and starts the server at
**http://localhost:5000**. Every run after that just starts the server.
Edit `.env` any time to change the login credentials.

**Manual setup** (if you'd rather control each step):

```bash
python3 -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: set FARM_USERNAME, FARM_PASSWORD, FLASK_SECRET_KEY
export $(grep -v '^#' .env | xargs)   # or use python-dotenv / your OS's env vars

python3 app.py
```

Open **http://localhost:5000**, sign in, and click **Upload workbook** to
load your `.xlsx` file.

## GitHub Pages (static, read-only snapshot)

GitHub Pages can only serve static files — it can't run Python, so it
can't run the actual login/upload/Flask app. `docs/` is a separate,
self-contained **static snapshot** of the dashboard: real data baked
in as JSON, same charts and styling, but **no login and no upload**.
It's there so you have something to link people to without needing a
server running.

**Set it up once:**
1. On GitHub: repo → **Settings → Pages → Build and deployment → Source:
   Deploy from a branch** → branch `main`, folder **`/docs`** → Save.
2. Your page will be live at `https://<username>.github.io/<repo>/`.

**Update the snapshot with newer data any time:**
```bash
python3 build_static.py path/to/workbook.xlsx
git add docs/
git commit -m "Update dashboard snapshot"
git push
```
(If you don't pass a path, it uses the newest `.xlsx` already in `uploads/`.)

The snapshot page uses **relative** asset paths (`static/css/style.css`,
not `/static/css/style.css`), which is required for it to work under
GitHub's `github.io/<repo>/` subpath — that's what was broken before.

For the real, editable app with login and upload, run it locally
(`./run.sh` / `run.bat`) or deploy `app.py` to a host that runs Python
(Render, Railway, PythonAnywhere, etc.) — see below.

## Deploying

The app is a standard Flask app, so it runs on any host that can run
Python (Render, Railway, Fly.io, a VPS, etc.). For production, run it
behind `gunicorn` instead of the Flask dev server:

```bash
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

Make sure `FARM_USERNAME`, `FARM_PASSWORD` (or `FARM_PASSWORD_HASH`) and
`FLASK_SECRET_KEY` are set as real environment variables/secrets on
whatever platform you deploy to — don't ship the `.env` file itself.

## Pushing to GitHub

```bash
git init
git add .
git commit -m "Initial commit: Gaurya Farm dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

`uploads/` and `cache/` are gitignored on purpose — farm records
(vendor names, dues, cattle IDs) shouldn't end up in a public repo's
history. Each environment builds its own cache the first time someone
uploads the workbook.

## Notes on the data

The workbook has 20+ sheets; the parser currently reads:
Daily Milk Summary, Sale Milk, Master Data, Feed Inventory, Payment Due
Report, Due Collection Report, Buttermilk Sales Summary Report, Daily
Production Report - Ghee, Cow/Calf Diseases & Treatment, and Pregnancy
Record. Extend `parser.py` if you want other sheets (e.g. vaccination
or deworming schedules) reflected on the dashboard too.

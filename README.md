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
├── app.py                 # Flask app: login, upload, cache, API
├── parser.py               # Excel → JSON extraction logic
├── login.html               # sign-in page
├── index.html               # dashboard shell (fetches /api/data)
├── requirements.txt
├── .env.example             # copy to .env and fill in real credentials
├── static/
│   ├── css/style.css
│   └── js/dashboard.js       # renders KPIs + Chart.js charts
├── uploads/                 # raw uploaded workbooks (gitignored)
└── cache/                   # data.json cache (gitignored)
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

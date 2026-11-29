# Startup

Default ports: API `8000`, Vite UI `5173`. The Vite dev server proxies `/api` to `http://127.0.0.1:8000`, so the frontend should call paths such as `/api/tabs` — not a hard-coded backend origin.

## Windows (CMD launcher)

From File Explorer, double-click `scripts\start.cmd`, or from a Command Prompt:

```cmd
cd path\to\guitar-tab-app
scripts\start.cmd
```

The script finds the repo root whether you launch it from `scripts\` or the root. It will:

1. Create `backend\.venv` if needed and install `backend\requirements.txt`
2. Run `npm install` in `frontend` if `node_modules` is missing
3. Open two console windows: FastAPI on port 8000, Vite on port 5173
4. Print the URLs in the original window

Needs Python 3 (the `py` launcher, or `python`) and Node.js 18+ on `PATH`.

Then open [http://127.0.0.1:5173](http://127.0.0.1:5173). The app interface is in Simplified Chinese. Interactive API docs are at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## Linux or macOS

You can use the shell launcher:

```bash
cd /path/to/guitar-tab-app
chmod +x scripts/start.sh
./scripts/start.sh
```

`./scripts/start.sh --background` starts both processes and returns immediately. PIDs are written to `.api.pid` and `.ui.pid` at the repo root.

Or start the two sides yourself:

```bash
cd /path/to/guitar-tab-app

python3 -m venv backend/.venv
source backend/.venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --app-dir backend

# in a second terminal
cd /path/to/guitar-tab-app/frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The app interface is in Simplified Chinese.

## Ports already in use

If 8000 or 5173 is busy, pick the next free port and start the servers with that port. For the UI, also update the Vite proxy target in `frontend/vite.config.js` if the API is not on 8000, and add the new Vite origin to the CORS list in `backend/app/main.py` if you open the UI without the proxy.

`scripts/start.sh` will try the next few ports automatically and print the ones it used.

## Data

Sheets, notes, and the 乐理 (theory) articles are stored in `backend/data/tabs.db` (theory lives in a separate `theory_items` table). A standalone theory-only database is also written to `preview/guitar-leaner-theory.db`. On first launch, if the database is empty, four original practice sheets are seeded automatically (three English studies and one Chinese study, each with two starter notes and a structured tablature document). Older databases are migrated in place: `play` and `document` columns are added, and official seed sheets are upgraded to the engraved format.

## Importing sheets

On **Add a sheet**, use **Import a file** to preview Guitar Pro 3–5, MusicXML, ChordPro, ASCII tab, or a Guitar Leaner JSON document, then save. Guitar Pro 7/8 (`.gp`), PDFs, and images are not accepted. See [DEVELOPMENT.md](DEVELOPMENT.md#ingest) for the format mapping and the `POST /api/import` contract.

# SF Record Viewer

A Python web application that shows records of any Salesforce sObject the logged-in user has
access to. The records are rendered by a Lightning Web Component embedded with Lightning Out 2.0.
Hosted on Heroku.

## Run locally

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```

Open http://localhost:8000 — interactive API docs are at http://localhost:8000/docs.

## First-time setup on a new machine

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

## Structure

- `app/` — the Python (FastAPI) web application
- `force-app/` — Salesforce metadata (LWC) deployed to the org with `sf project deploy start`
- `requirements.txt` — Python libraries
- `Procfile`, `.python-version` — tell Heroku how to start the app and which Python to use
- `.env` — local secrets (never committed); `.env.example` lists the variable names

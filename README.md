# Risk Analyse and Prediction

AI Risk Analysis and Emergency Alert System for earthquake severity classification and historical seismic intelligence.

This project does not predict earthquakes before they occur. It analyzes known earthquake parameters and historical earthquake records to classify risk levels, generate emergency alert guidance, and show region-wise seismic risk tendencies.

## Features

- AI earthquake risk classification using a trained Random Forest model.
- Emergency alert message for LOW, MEDIUM, and HIGH risk classifications.
- Live earthquake data sync from the USGS API.
- Historical region-wise seismic risk analysis from `earthquake_dataset.csv`.
- Region search and AI seismic intelligence for regions such as Japan, California, Indonesia, and Alaska.
- Interactive React dashboard with charts, alert cards, region cards, and search analysis.
- SQLite database by default, with optional `DATABASE_URL` support through `.env`.

## Required Software

Install these before running the project:

- Git
- Python 3.10 or newer
- Node.js 18 or newer

## Folder Structure

```text
risk analyse and prediction/
  backend/                  FastAPI backend and API services
    main.py                 API entry point
    ai_service.py           Random Forest model loader and risk classifier
    region_service.py       Historical region analytics logic
    models.py               SQLite database models
    requirements.txt        Backend Python dependencies
  data/
    earthquake_dataset.csv  Historical earthquake dataset
  frontend/                 React + Vite + Tailwind dashboard
    src/                    Frontend source code
    package.json            Frontend dependencies and scripts
  models/
    random_forest_model.pkl Trained Random Forest model
    scaler.pkl              Saved feature scaler
    label_encoder.pkl       Saved risk label encoder
    results.json            Model training summary
  scripts/                  Dataset download, training, and demo scripts
  docs/                     Extra project notes and setup references
  requirements.txt          Backend Python dependencies for root-level setup
  env.example               Example environment variables
  README.md                 Project setup guide
```

## Backend Setup

From the project root:

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```cmd
venv\Scripts\activate
```

macOS/Linux:

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the backend:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8001
```

Backend API docs:

```text
http://localhost:8001/docs
```

## Frontend Setup

Open a second terminal from the project root:

```bash
cd frontend
npm install
npm run dev
```

Frontend dashboard:

```text
http://localhost:3000
```

The Vite dev server proxies `/api` requests to `http://127.0.0.1:8001`, so keep the backend running while using the dashboard.

## Useful API Endpoints

Health check:

```text
GET http://localhost:8001/health
```

Risk classification:

```text
POST http://localhost:8001/predict
```

Historical region list:

```text
GET http://localhost:8001/region-analytics
```

Search one region:

```text
GET http://localhost:8001/region-analysis?region=Japan
```

## Dataset and Model Files

The project includes:

- `data/earthquake_dataset.csv`
- `models/random_forest_model.pkl`
- `models/scaler.pkl`
- `models/label_encoder.pkl`

These files are required for the AI risk classifier and region analysis features. Keep them in the same folders after cloning.

## Optional Environment Setup

The backend uses SQLite by default and creates `earthquake.db` automatically in the project root.

To use a custom database, copy the example file:

```bash
copy env.example .env
```

On macOS/Linux:

```bash
cp env.example .env
```

Then edit `DATABASE_URL` in `.env`.

Do not commit `.env` to GitHub.

## Troubleshooting

Backend says model files are missing:

- Confirm `models/random_forest_model.pkl`, `models/scaler.pkl`, and `models/label_encoder.pkl` exist.
- Run the backend from the `backend` folder using `uvicorn main:app --reload --host 127.0.0.1 --port 8001`.

Frontend cannot connect to backend:

- Confirm the backend is running on `http://localhost:8001`.
- Confirm the frontend is running on `http://localhost:3000`.
- Restart both terminals if you changed environment variables.

PowerShell blocks virtual environment activation:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate again:

```powershell
.\venv\Scripts\Activate.ps1
```

Port already in use:

- Change the backend port in the `uvicorn` command and update `frontend/vite.config.js`.
- Or stop the old process that is using the port.

`npm install` fails:

- Confirm Node.js is installed with `node -v`.
- Delete any local `node_modules` folder and run `npm install` again.

## GitHub Notes

Generated folders and local files such as `node_modules/`, `venv/`, `dist/`, `__pycache__/`, `.env`, and `earthquake.db` are intentionally ignored by Git.

After cloning, teammates should install dependencies locally instead of receiving generated dependency folders from GitHub.

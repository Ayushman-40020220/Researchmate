# ResearchMate

ResearchMate is an academic literature management platform. It includes a React/Vite workspace, FastAPI API, PostgreSQL schema, account authentication, PDF library, collections, categories, research tools, and CSV exports.

## Requirements

- Python 3.11+
- Node.js LTS and npm
- PostgreSQL 15 or newer (local installation is fine)
- Git and VS Code

## Local setup

1. Create a PostgreSQL database named `researchmate` and note the password for your local PostgreSQL user.
2. Copy `.env.example` to `.env` in the repository root. Edit `DATABASE_URL` to match your PostgreSQL username/password and set `JWT_SECRET_KEY` to a long random value. Do not commit `.env`.
3. In a terminal at the repository root, install the backend and apply its initial migration:

   ```powershell
   py -3.11 -m venv backend\.venv
   .\backend\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r backend\requirements.txt
   cd backend
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

   Optional: install local semantic search dependencies with `pip install -r requirements-semantic.txt` while in `backend`. The first upload/search can download the `all-MiniLM-L6-v2` model. Without these optional packages, search uses a clearly labeled lexical fallback.

   The API is at `http://localhost:8000`; interactive docs are at `http://localhost:8000/docs`. `GET /api/health` checks the database connection.

4. In a second terminal at the repository root, start the UI:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

   Open the Vite URL shown in the terminal, usually `http://localhost:5173`.

If PowerShell blocks virtual environment activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in that terminal and activate again. This only affects that terminal process.

## Implemented features and limits

- Email/password registration and login with JWT-protected, per-user data access.
- PDF upload (25 MB maximum), text extraction, basic title/author/year/keyword/abstract detection, page-aware chunks, and authenticated downloads. Scanned PDFs need OCR, which is not included.
- Searchable library, manual categories, collections, paper comparisons, literature review tables, reference lists, citations, and CSV exports.
- Evidence excerpts are heuristic matches from extracted paper text. They are not AI-generated findings and should be checked against the PDF.
- Optional FAISS vector ranking uses local Sentence Transformers. If optional packages/model downloads are unavailable, search falls back to lexical relevance.
- The assistant can use an OpenAI API key configured as `OPENAI_API_KEY` to synthesize answers from retrieved excerpts and return inline source references. Without a key, or if the provider is unreachable, it returns a clearly labeled local evidence response. Check generated claims in the original PDFs.
- PostgreSQL is required by the current SQLAlchemy models. PDFs are stored on the local filesystem, so production hosting must attach persistent storage or replace the storage layer with object storage.

## Deployment

The frontend and API can be hosted separately (Vercel plus Render, with PostgreSQL on Neon). Deployment manifests are included at [frontend/vercel.json](frontend/vercel.json) and [render.yaml](render.yaml). Configure the Vercel project root as `frontend`, set `VITE_API_URL` to the API URL ending in `/api`, and configure the API values in the Render dashboard:

1. API: install `backend/requirements.txt`, run `alembic upgrade head` from `backend`, then start `uvicorn app.main:app --host 0.0.0.0 --port $PORT` with `backend` as the working directory.
2. API environment: set `DATABASE_URL` to the provider's pooled PostgreSQL URL using the `postgresql+psycopg://` driver, `DATABASE_URL_UNPOOLED` to the direct URL for Alembic, `CORS_ORIGINS` to the deployed frontend origin, and `UPLOAD_DIR` to a mounted persistent disk path. Render generates `JWT_SECRET_KEY` from the blueprint. Set `OPENAI_API_KEY` only if you want hosted AI answers. The app reads the repository `.env` during local development; hosting variables override it.
3. Frontend: build from `frontend` with `npm run build`, publish `frontend/dist`, and set `VITE_API_URL` to the deployed API URL ending in `/api`.
4. Apply migrations before serving traffic and confirm `GET /api/health` reports a connected database.

Actual hosting, domain setup, and managed provider provisioning require your hosting accounts and credentials; this repository does not contain them.

See [docs/architecture.md](docs/architecture.md) for the system design and API surface.

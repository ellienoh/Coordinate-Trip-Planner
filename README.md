# Coordinate
 
A travel planning app for shared trips, itineraries, and organizations. CS307 Team 9.
 
**Stack:** React + TypeScript (Vite) frontend, Flask + SQLAlchemy backend, PostgreSQL database.
 
See [CONTRIBUTING.md](CONTRIBUTING.md) for the team's Git workflow, commit conventions, and code quality checks.
 
## Project structure
 
```
client/     React + TypeScript frontend
server/     Flask backend (uv project)
.github/    GitHub Actions CI
compose.yaml  Local PostgreSQL database
```
 
## Prerequisites
 
Install these once per machine:
 
- **Git**
- **Node.js 24** through nvm
- **uv**
- **Docker Desktop**
- An editor. For VS Code, install the Python, Ruff, and Oxc extensions.
You don't need to install Python separately. uv installs the correct version (3.14) automatically.
 
## First-time setup
 
1. Clone the repo:
```bash
   git clone <repo-url>
   cd <repo-folder>
```
 
2. Set up the backend:
```bash
   cd server
   uv sync
   uv run pre-commit install
```
 
3. Create your environment file by copying `server/.env.example` to `server/.env` and filling in any values.
4. Start the database (Docker Desktop must be running). From the repo root:
```bash
   docker compose up -d
```
 
5. Apply database migrations. From `server/`:
```bash
   uv run flask db upgrade
```
 
6. Set up the frontend:
```bash
   cd client
   nvm use 24
   npm install
```
 
7. If you use VS Code, select the Python interpreter: Ctrl+Shift+P, **Python: Select Interpreter**, then choose `server/.venv`.
## Running the app
 
| What | Folder | Command |
|---|---|---|
| Database | repo root | `docker compose up -d` |
| Backend | `server/` | `uv run flask run` |
| Frontend | `client/` | `npm run dev` |
| Backend tests | `server/` | `uv run pytest` |
| Stop the database | repo root | `docker compose down` |
 
You don't need to activate a virtual environment. `uv run` uses `server/.venv` automatically.
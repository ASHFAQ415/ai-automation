# Agency & 35-Dot Swarm Backend (`backend/`)

- **Owner of Truth:** `backend/main.py`, `backend/app/services/dot_service.py`, `backend/app/graph/engine.py`
- **Run Server:** `backend\.venv\Scripts\python.exe backend\run_server.py` (Port `8000`)
- **Run Tests:** `run_tests.bat` (or `backend\.venv\Scripts\pytest.exe backend\tests`)
- **Scope:** FastAPI lifespan, 15 REST routers, Lead-to-Cash DAG, 35-Dot swarm, 13-point verification gates, SQLite WAL (`ai_automation.db`).

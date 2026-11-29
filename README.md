# BankCore

Configurable multi-tenant banking backend platform.

## Stack
- Python 3.12+
- FastAPI
- Neon PostgreSQL
- SQLAlchemy 2.x and Alembic
- Pydantic v2
- JWT and Argon2
- Gemini API and pgvector
- Pytest and HTTPX

## Local setup

```bash
py -3.12 -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Swagger UI: http://127.0.0.1:8000/docs

Health endpoint: http://127.0.0.1:8000/api/v1/health

Database engine/session and migrations are being initialised separately. Coordinate with the database owner before adding competing database infrastructure.
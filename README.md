# NimbusOS Prototype

## Run

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000`.

## Demo account

- email: `demo@nimbusos.ai`
- password: `demo123456`

## API

- `POST /api/auth/login`
- `GET /api/auth/session`
- `POST /api/leads`
- `GET /api/blogs`
- `GET /api/cases`
- `GET /api/dashboard`
- `POST /api/dashboard/tasks/{id}/complete`
- `POST /api/dashboard/tasks/{id}/follow-up`
- `POST /api/dashboard/feed/simulate`

# weather_man_flask

Flask-RESTful weather service with JWT auth and JSON-backed user store.

## Features

- **Weather** (Task A): live OpenWeatherMap data, in-memory TTL cache
  - `GET /weather/<city>` - current conditions
  - `GET /forecast/<city>?type=hourly|daily`
- **Users** (Task B): CRUD with hashed passwords, JSON file persistence
  - `POST /users`, `GET /users`, `GET|PUT|DELETE /users/<username>`
  - `GET /users/<username>/lookups` - per-user weather query history
- **Auth**: JWT (Bearer) via `flask-jwt-extended`. Open routes:
  `GET /`, `GET /health`, `POST /auth/login`, `POST /users` (signup).
  Everything else requires a Bearer token.
- **Meta**: `GET /cache/stats`, `DELETE /cache`.

## Project Layout

```
weather_man_flask/
├── app.py               # Flask factory + error handlers
├── main.py              # Dev entry (`python main.py`)
├── config.py            # Env-driven Config dataclass
├── extensions.py        # Shared Api + JWTManager instances
├── validators.py        # Input validation helpers
├── models/              # Domain dataclasses (user, weather)
├── services/            # cache, user_store, weather_client
├── resources/           # Flask-RESTful Resource classes
├── data/                # users.json + lookups.json (gitignored)
├── requirements.txt
└── .env.example
```

## Setup

Python 3.14 (or any 3.10+).

```bash
cd weather_man_flask
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then edit values
```

Required env vars:

| Var | Purpose |
|-----|---------|
| `OWM_API_KEY` | OpenWeatherMap API key |
| `JWT_SECRET_KEY` | Long random string |
| `ADMIN_USERNAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Optional bootstrap admin (only seeded on first run when `users.json` empty). Skip if you prefer to register via `POST /users`. |

Optional: `OWM_BASE_URL`, `OWM_TIMEOUT`, `JWT_ACCESS_TOKEN_EXPIRES`,
`CACHE_TTL_SECONDS`, `USERS_FILE`, `LOOKUPS_FILE`, `HOST`, `PORT`,
`FLASK_DEBUG`, `LOG_LEVEL`.

## Run

```bash
# Load .env first (e.g., via `set -a; source .env; set +a` or python-dotenv)
set -a; source .env; set +a
python main.py
```

Server: `http://127.0.0.1:5000`.

## Auth Flow

`POST /users` is open for signup. Optionally seed an admin via
`ADMIN_USERNAME/EMAIL/PASSWORD` env vars (only fires on first run when
the user store is empty).

1. `POST /users` with `{ "username", "email", "password" }`
   → creates an account.
2. `POST /auth/login` with `{ "username", "password" }`
   → returns `{ "access_token": "..." }`.
3. Send `Authorization: Bearer <token>` on every other route.

## Example Requests

```bash
# Signup (no auth)
curl -s -X POST localhost:5000/users \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","email":"alice@example.com","password":"hunter22x"}'

# Login
curl -s -X POST localhost:5000/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"alice","password":"hunter22x"}'

TOKEN=...

# Current weather (auth, logged into per-user history)
curl -s localhost:5000/weather/Lahore \
  -H "Authorization: Bearer $TOKEN"

# Forecast
curl -s 'localhost:5000/forecast/Lahore?type=daily' \
  -H "Authorization: Bearer $TOKEN"

# Lookup history (self)
curl -s localhost:5000/users/alice/lookups \
  -H "Authorization: Bearer $TOKEN"
```

## Notes

- Weather data is fetched live from OpenWeatherMap; a process-local
  `TTLCache` (default 300s) prevents repeat upstream calls for hot keys.
- `users.json` and `lookups.json` are written atomically (tmp file +
  `os.replace`) to avoid partial-write corruption.
- Passwords are hashed with `werkzeug.security.generate_password_hash`
  (PBKDF2 by default).
- `PUT` and `DELETE` on `/users/<username>` and `GET` on
  `/users/<username>/lookups` require the JWT subject to match the path
  username (self-only).

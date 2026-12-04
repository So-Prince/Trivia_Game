# Rock–Paper–Scissors Web Game

A Flask web application where registered players compete against a computer opponent, track their results, and review recent rounds. The repository also includes a small command-line Rock–Paper–Scissors exercise.

## Features

- Player registration and login with Werkzeug password hashing.
- Server-side game outcome calculation.
- Per-player wins, losses, draws, and recent-game history.
- Player dashboard with total games and win rate.
- SQLite persistence through Flask-SQLAlchemy.
- Database schema migrations with Flask-Migrate.
- CSRF protection for browser forms and game actions.
- Automated tests and GitHub Actions CI.

## Technology

Python 3.12+, Flask, Flask-SQLAlchemy, Flask-Migrate/Alembic, Flask-WTF, SQLite, Werkzeug, and pytest.

## Project structure

```text
.
├── app.py
├── migrations/
├── instance/                 # Local SQLite data; keep out of source control
├── static/
│   └── style.css
├── templates/
│   ├── dashboard.html
│   ├── index.html
│   ├── login.html
│   └── register.html
├── tests/
│   └── test_app.py
├── requirements.txt
└── .env.example
```

## Run locally

### 1. Create and activate a virtual environment

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy the example and generate a unique secret:

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Set the generated value as `SECRET_KEY` in your shell or your environment manager. The application reads environment variables from the process environment; it does not automatically load `.env`.

| Variable | Purpose | Default |
| --- | --- | --- |
| `SECRET_KEY` | Signs Flask sessions and CSRF tokens | Local-only fallback; override it |
| `DATABASE_URL` | SQLAlchemy database URL | SQLite database in `instance/` |
| `FLASK_DEBUG` | Enables debug mode for the built-in server | `false` |
| `SESSION_COOKIE_SECURE` | Sends session cookies only over HTTPS | `false` |
| `HOST` | Development server bind address | `127.0.0.1` |
| `PORT` | Development server port | `5000` |

### 4. Apply database migrations

For a new database:

```bash
flask --app app db upgrade
```

If you have an older local database that was created by the earlier `db.create_all()` startup behavior, back it up first. Only if its schema already matches the current models and it has no Alembic version record, you may need to mark the existing schema as migrated with `flask --app app db stamp head` instead of running the migration against it. Do not stamp an unverified database.

### 5. Start the application

```bash
flask --app app run
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000).

## Tests

```bash
pytest -q
```

Tests cover deterministic game outcomes, invalid moves, registration, password hashing, login/logout, authentication requirements, score persistence, and reset behavior.

## Application routes

| Method | Route | Purpose |
| --- | --- | --- |
| GET, POST | `/register` | Create a player account |
| GET, POST | `/login` | Authenticate a player |
| POST | `/logout` | Clear the current session |
| GET | `/` | Play page and recent history |
| GET | `/dashboard` | Player statistics |
| POST | `/play` | Submit a move and persist the round |
| POST | `/reset` | Clear the current player's history and score |

## Security and deployment notes

- Set a strong, unique `SECRET_KEY`; never commit real secrets.
- Use HTTPS and set `SESSION_COOKIE_SECURE=true` in production.
- Keep Flask debug mode disabled outside local development.
- Use migrations for schema changes; the application no longer creates tables during module import.
- Use a production WSGI server and review rate limiting, account recovery, and operational monitoring before deployment.
- The built-in Flask development server is for local development only.
- The repository currently has previously tracked runtime artefacts (including local database files, virtual-environment files, and bytecode). Ignore rules do not untrack existing files. Review the database contents and repository history, remove runtime artefacts from tracking, and rotate any credentials if they were ever committed before presenting the repository publicly.

## Separate command-line exercise

```bash
python Rock_Paper_Scissor.py
```

## Author

Prince Ofuru Solomon — [GitHub](https://github.com/So-Prince)

*Portfolio learning project; not intended as a production authentication or gaming service.*

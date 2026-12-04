# Trivia Game and Rock–Paper–Scissors

A Python learning repository containing command-line game logic and a Flask-based web application.

## Repository contents
- `app.py` — Flask application with SQLAlchemy models for players and game records.
- `Rock_Paper_Scissor.py` — command-line Rock–Paper–Scissors implementation.
- `static/` and `templates/` — frontend assets and templates.
- `migrations/` — database migration files.

## Technologies
- Python
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- SQLite
- Werkzeug password-hashing utilities

## Setup
Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install the dependencies used by the application:

    pip install Flask Flask-SQLAlchemy Flask-Migrate

Run the web application:

    flask --app app run --debug

Open the local address printed by Flask in your browser.

Run the command-line game:

    python Rock_Paper_Scissor.py

## Configuration and security
The current source contains a development secret key placeholder. Before deployment, move the Flask secret key and other environment-specific settings into environment variables, use a strong unique secret, disable debug mode, and review authentication/session handling.

## Development improvements
- Add automated tests for game outcomes and authentication.
- Add a dependency lock or requirements file.
- Validate all form and API inputs.
- Document database migration and initialisation commands.
- Review CSRF protection and production configuration.

## Author
Prince Ofuru Solomon — [GitHub](https://github.com/So-Prince)

*Learning project. Do not deploy the current configuration as-is.*
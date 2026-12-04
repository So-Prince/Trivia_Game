import os
import random
from datetime import datetime, timezone
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

# A local fallback keeps the learning project easy to run. Set SECRET_KEY
# explicitly in every deployed environment.
app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY", "local-development-only-change-this-before-deployment"
)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "sqlite:///" + os.path.join(app.instance_path, "rock_paper_scissors.db"),
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv(
    "SESSION_COOKIE_SECURE", "false"
).lower() in {"1", "true", "yes"}
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # JSON game requests are tiny.

os.makedirs(app.instance_path, exist_ok=True)

db = SQLAlchemy(app)
migrate = Migrate(app, db)
csrf = CSRFProtect(app)

GAME_OPTIONS = ("rock", "paper", "scissor")
OUTCOME_LABELS = {
    "win": "You win!",
    "lose": "You lose!",
    "draw": "It's a draw!",
}


class Player(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nickname = db.Column(db.String(50), nullable=False, default="Guest")
    email = db.Column(db.String(120), unique=True, nullable=True)
    password_hash = db.Column(db.String(255), nullable=True)
    wins = db.Column(db.Integer, default=0, nullable=False)
    losses = db.Column(db.Integer, default=0, nullable=False)
    draws = db.Column(db.Integer, default=0, nullable=False)
    games = db.relationship(
        "Game", backref="player", lazy=True, cascade="all, delete-orphan"
    )


class Game(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    player_id = db.Column(db.Integer, db.ForeignKey("player.id"), nullable=False)
    player_choice = db.Column(db.String(20), nullable=False)
    computer_choice = db.Column(db.String(20), nullable=False)
    outcome = db.Column(db.String(10), nullable=False)
    played_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        player_id = session.get("player_id")
        player = db.session.get(Player, player_id) if player_id else None

        if player is None or not player.email:
            session.clear()
            if request.is_json:
                return jsonify({"error": "Please log in to continue."}), 401
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped_view


def play_game(user_choice, computer_choice=None):
    """Return the computer's move and the outcome for a valid player move."""
    if user_choice not in GAME_OPTIONS:
        raise ValueError("Choice must be rock, paper, or scissor.")

    computer_choice = computer_choice or random.choice(GAME_OPTIONS)

    if computer_choice not in GAME_OPTIONS:
        raise ValueError("Computer choice must be a valid game option.")

    if user_choice == computer_choice:
        outcome = "draw"
    elif (
        (user_choice == "rock" and computer_choice == "scissor")
        or (user_choice == "scissor" and computer_choice == "paper")
        or (user_choice == "paper" and computer_choice == "rock")
    ):
        outcome = "win"
    else:
        outcome = "lose"

    return computer_choice, outcome


def get_recent_history(player):
    games = (
        Game.query.filter_by(player_id=player.id)
        .order_by(Game.played_at.desc(), Game.id.desc())
        .limit(10)
        .all()
    )
    return [
        {
            "user": game.player_choice,
            "computer": game.computer_choice,
            "result": OUTCOME_LABELS[game.outcome],
            "outcome": game.outcome,
        }
        for game in games
    ]


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None

    if request.method == "POST":
        nickname = request.form.get("nickname", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not nickname or not email or not password:
            error = "All fields are required."
        elif len(nickname) > 50:
            error = "Nickname must not exceed 50 characters."
        elif len(email) > 120 or "@" not in email:
            error = "Enter a valid email address."
        elif len(password) < 8:
            error = "Password must contain at least 8 characters."
        elif Player.query.filter_by(email=email).first():
            error = "This email is already registered."
        else:
            player = Player(
                nickname=nickname,
                email=email,
                password_hash=generate_password_hash(password),
            )
            db.session.add(player)
            db.session.commit()
            session.clear()
            session["player_id"] = player.id
            return redirect(url_for("home"))

    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        player = Player.query.filter_by(email=email).first()

        if player and player.password_hash and check_password_hash(
            player.password_hash, password
        ):
            session.clear()
            session["player_id"] = player.id
            return redirect(url_for("home"))

        error = "Invalid email or password."

    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def home():
    player = db.session.get(Player, session["player_id"])
    return render_template(
        "index.html",
        player_score=player.wins,
        computer_score=player.losses,
        draw_score=player.draws,
        history=get_recent_history(player),
        nickname=player.nickname,
        logged_in=True,
    )


@app.route("/dashboard")
@login_required
def dashboard():
    player = db.session.get(Player, session["player_id"])
    total_games = player.wins + player.losses + player.draws
    win_rate = (player.wins / total_games) * 100 if total_games else 0
    return render_template(
        "dashboard.html",
        player=player,
        total_games=total_games,
        win_rate=round(win_rate, 1),
    )


@app.route("/play", methods=["POST"])
@login_required
def play():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body."}), 400

    user_choice = data.get("choice")
    if not isinstance(user_choice, str) or user_choice not in GAME_OPTIONS:
        return jsonify({"error": "Invalid choice."}), 400

    player = db.session.get(Player, session["player_id"])
    computer_choice, outcome = play_game(user_choice)

    if outcome == "win":
        player.wins += 1
    elif outcome == "lose":
        player.losses += 1
    else:
        player.draws += 1

    db.session.add(
        Game(
            player_id=player.id,
            player_choice=user_choice,
            computer_choice=computer_choice,
            outcome=outcome,
        )
    )
    db.session.commit()

    return jsonify(
        {
            "user": user_choice,
            "computer": computer_choice,
            "result": OUTCOME_LABELS[outcome],
            "outcome": outcome,
            "player_score": player.wins,
            "computer_score": player.losses,
            "draw_score": player.draws,
            "history": get_recent_history(player),
        }
    )


@app.route("/reset", methods=["POST"])
@login_required
def reset():
    player = db.session.get(Player, session["player_id"])
    Game.query.filter_by(player_id=player.id).delete()
    player.wins = player.losses = player.draws = 0
    db.session.commit()
    return jsonify(
        {
            "player_score": 0,
            "computer_score": 0,
            "draw_score": 0,
            "history": [],
        }
    )


if __name__ == "__main__":
    app.run(
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() == "true",
    )

import pytest

import app as game_app


@pytest.fixture()
def client():
    game_app.app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key",
        SQLALCHEMY_DATABASE_URI="sqlite://",
        WTF_CSRF_ENABLED=False,
        SESSION_COOKIE_SECURE=False,
    )
    with game_app.app.app_context():
        game_app.db.drop_all()
        game_app.db.create_all()
        yield game_app.app.test_client()
        game_app.db.session.remove()
        game_app.db.drop_all()


def register(client, email="player@example.com", password="strong-password"):
    return client.post(
        "/register",
        data={
            "nickname": "Player One",
            "email": email,
            "password": password,
        },
        follow_redirects=False,
    )


def test_game_logic_covers_win_loss_and_draw():
    assert game_app.play_game("rock", "scissor") == ("scissor", "win")
    assert game_app.play_game("rock", "paper") == ("paper", "lose")
    assert game_app.play_game("paper", "paper") == ("paper", "draw")


def test_game_logic_rejects_invalid_choice():
    with pytest.raises(ValueError):
        game_app.play_game("lizard", "rock")


def test_home_requires_authenticated_account(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_registration_hashes_password_and_starts_session(client):
    response = register(client)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")

    with game_app.app.app_context():
        player = game_app.Player.query.filter_by(
            email="player@example.com"
        ).one()
        assert player.password_hash != "strong-password"
        assert game_app.check_password_hash(
            player.password_hash, "strong-password"
        )


def test_duplicate_email_is_rejected(client):
    register(client)
    response = register(client)
    assert response.status_code == 200
    assert b"already registered" in response.data


def test_login_and_logout(client):
    register(client)
    client.post("/logout")
    response = client.post(
        "/login",
        data={"email": "player@example.com", "password": "strong-password"},
    )
    assert response.status_code == 302
    assert client.get("/dashboard").status_code == 200
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302


def test_play_rejects_invalid_payload_and_choice(client):
    register(client)
    assert client.post("/play", data="not-json").status_code == 400
    response = client.post("/play", json={"choice": "lizard"})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid choice."


def test_play_updates_only_authenticated_players_score(client, monkeypatch):
    register(client)
    monkeypatch.setattr(game_app.random, "choice", lambda choices: "scissor")

    response = client.post("/play", json={"choice": "rock"})
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["outcome"] == "win"
    assert payload["player_score"] == 1
    assert payload["computer_score"] == 0
    assert len(payload["history"]) == 1

    with game_app.app.app_context():
        player = game_app.Player.query.filter_by(
            email="player@example.com"
        ).one()
        assert player.wins == 1
        assert game_app.Game.query.filter_by(player_id=player.id).count() == 1


def test_reset_clears_current_players_games_and_stats(client, monkeypatch):
    register(client)
    monkeypatch.setattr(game_app.random, "choice", lambda choices: "scissor")
    client.post("/play", json={"choice": "rock"})

    response = client.post("/reset")
    assert response.status_code == 200
    assert response.get_json()["player_score"] == 0
    assert response.get_json()["history"] == []

    with game_app.app.app_context():
        player = game_app.Player.query.filter_by(
            email="player@example.com"
        ).one()
        assert (player.wins, player.losses, player.draws) == (0, 0, 0)
        assert game_app.Game.query.filter_by(player_id=player.id).count() == 0


def test_reset_requires_login(client):
    response = client.post("/reset")
    assert response.status_code == 401

import sqlite3
import runpy
from pathlib import Path

import pytest

from registration import registration


@pytest.fixture
def database(tmp_path, monkeypatch):
    """Use a fresh, temporary SQLite database for each test."""
    monkeypatch.setattr(registration, "DB_NAME", str(tmp_path / "users.db"))
    registration.create_db()
    return registration.DB_NAME


def test_create_db_creates_users_table(database):
    with sqlite3.connect(database) as connection:
        tables = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
    assert tables == ("users",)


def test_add_user_inserts_user(database):
    assert registration.add_user("alice", "alice@example.com", "secret") is True
    with sqlite3.connect(database) as connection:
        user = connection.execute(
            "SELECT username, email, password FROM users WHERE username=?", ("alice",)
        ).fetchone()
    assert user == ("alice", "alice@example.com", "secret")


def test_add_user_rejects_duplicate_username(database):
    assert registration.add_user("alice", "alice@example.com", "secret") is True
    assert registration.add_user("alice", "another@example.com", "other") is False


def test_authenticate_user_accepts_correct_credentials(database):
    registration.add_user("alice", "alice@example.com", "secret")
    assert registration.authenticate_user("alice", "secret") is True


@pytest.mark.parametrize(("username", "password"), [("missing", "secret"), ("alice", "wrong")])
def test_authenticate_user_rejects_unknown_user_or_password(database, username, password):
    registration.add_user("alice", "alice@example.com", "secret")
    assert registration.authenticate_user(username, password) is False


def test_display_users_prints_usernames_and_emails(database, capsys):
    registration.add_user("alice", "alice@example.com", "secret")
    registration.display_users()
    assert capsys.readouterr().out == "Kullanıcı adı: alice, E-posta: alice@example.com\n"


def test_user_choice_returns_input(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _prompt: "2")
    assert registration.user_choice() == "2"


def test_main_successful_login(database, monkeypatch, capsys):
    registration.add_user("alice", "alice@example.com", "secret")
    answers = iter(("1", "alice", "secret"))
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    registration.main()
    assert "Doğrulama başarılı." in capsys.readouterr().out


def test_main_failed_login(database, monkeypatch, capsys):
    answers = iter(("1", "alice", "wrong"))
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    registration.main()
    assert "Kullanıcı adı veya şifre hatalı." in capsys.readouterr().out


def test_main_registration(database, monkeypatch):
    answers = iter(("2", "alice", "alice@example.com", "secret"))
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    registration.main()
    assert registration.authenticate_user("alice", "secret") is True


def test_main_invalid_choice(database, monkeypatch, capsys):
    monkeypatch.setattr("builtins.input", lambda _prompt: "invalid")
    registration.main()
    assert "Geçersiz giriş." in capsys.readouterr().out


def test_script_entry_point_runs(monkeypatch, tmp_path, capsys):
    answers = iter(("invalid",))
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    monkeypatch.chdir(tmp_path)
    script = Path(registration.__file__)
    runpy.run_path(str(script), run_name="__main__")
    assert "Geçersiz giriş." in capsys.readouterr().out

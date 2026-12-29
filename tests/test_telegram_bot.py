"""Unit tests for Telegram bot helpers."""

from app.telegram_bot import is_authorized, parse_allowed_users


def test_parse_allowed_users():
    assert parse_allowed_users(None) == set()
    assert parse_allowed_users("") == set()
    assert parse_allowed_users("12345, 67890, invalid") == {12345, 67890}


def test_is_authorized():
    assert is_authorized(12345, set()) is True
    assert is_authorized(12345, {12345, 999}) is True
    assert is_authorized(111, {12345, 999}) is False
    assert is_authorized(None, {12345}) is False

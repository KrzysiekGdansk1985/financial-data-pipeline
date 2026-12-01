from datetime import datetime, timezone
from unittest.mock import MagicMock

from src.db import get_latest_open_time


def test_get_latest_open_time(monkeypatch):
    # Arrange
    expected = datetime(2026, 1, 15, tzinfo=timezone.utc)

    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = (expected,)

    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
    mock_connection.__enter__.return_value = mock_connection

    monkeypatch.setattr(
        "src.db.psycopg.connect",
        lambda *args, **kwargs: mock_connection,
    )

    monkeypatch.setattr("src.db.get_db_config", dict)

    # Act
    result = get_latest_open_time()

    # Assert
    assert result == expected

def test_get_latest_open_time_empty_table(monkeypatch):
    # Arrange
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = (None,)

    mock_connection = MagicMock()
    mock_connection.cursor.return_value.__enter__.return_value = mock_cursor
    mock_connection.__enter__.return_value = mock_connection

    monkeypatch.setattr(
        "src.db.psycopg.connect",
        lambda *args, **kwargs: mock_connection,
    )

    monkeypatch.setattr("src.db.get_db_config", dict)

    # Act
    result = get_latest_open_time()

    # Assert
    assert result is None
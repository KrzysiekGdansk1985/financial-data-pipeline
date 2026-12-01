import psycopg
import pytest

from src.db import create_table, get_db_config


@pytest.fixture
def postgres_test_db(monkeypatch):

    monkeypatch.setenv("POSTGRES_DB", "financial_data_test")

    config = get_db_config()

    if config["dbname"] != "financial_data_test":
        raise RuntimeError(
            "Integration tests require the financial_data_test database"
        )

    create_table()

    with psycopg.connect(**config) as connection, connection.cursor() as cursor:
        cursor.execute("TRUNCATE TABLE btc_ohlcv;")

    try:
        yield
    finally:
        with psycopg.connect(**config) as connection, connection.cursor() as cursor:
            cursor.execute("TRUNCATE TABLE btc_ohlcv;")
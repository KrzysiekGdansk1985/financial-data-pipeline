import pandas as pd
import pytest

from src.db import save_to_postgres
from src.sql_runner import run_daily_returns


@pytest.mark.integration
def test_daily_returns_with_real_postgres(postgres_test_db):

    # Arrange
    df = pd.DataFrame(
        {
            "open_time": pd.to_datetime(
                ["2026-01-01", "2026-01-02", "2026-01-03"],
                utc=True,
            ),
            "open": [100, 100, 110],
            "high": [105, 115, 112],
            "low": [95, 98, 95],
            "close": [100, 110, 99],
            "volume": [10, 20, 30],
        }
    )

    # Act
    save_to_postgres(df)

    result = run_daily_returns("sql/daily_returns.sql")

    # Assert
    assert len(result) == 3

    assert str(result["open_time"].dt.tz) in ("UTC", "Etc/UTC")

    assert result["open_time"].tolist() == df["open_time"].tolist()

    assert pd.isna(result.iloc[0]["daily_return"])
    assert float(result.iloc[1]["daily_return"]) == pytest.approx(0.1)
    assert float(result.iloc[2]["daily_return"]) == pytest.approx(-0.1)
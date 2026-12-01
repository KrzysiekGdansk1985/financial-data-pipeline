from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from src import main


@pytest.fixture
def pipeline_mocks(monkeypatch):

    fake_data = [["fake_record"]]

    start_date = datetime(2026, 1, 1, tzinfo=timezone.utc)
    end_date = datetime(2026, 1, 15, tzinfo=timezone.utc)
    batch_days = 5

    monkeypatch.setattr(main, "START_DATE", start_date)
    monkeypatch.setattr(main, "END_DATE", end_date)
    monkeypatch.setattr(main, "BATCH_DAYS", batch_days)

    mocks = {
        "fetch_data": MagicMock(return_value=fake_data),
        "transform_data": MagicMock(return_value="fake_dataframe"),
        "validate_data": MagicMock(return_value=None),
        "create_table": MagicMock(return_value=None),
        "run_daily_returns": MagicMock(return_value="fake_daily_returns"),
        "save_to_postgres": MagicMock(return_value=None),
        "get_latest_open_time": MagicMock(return_value=None),
    }

    for name, mock in mocks.items():
        monkeypatch.setattr(main, name, mock)

    return mocks


@pytest.mark.parametrize(
    "latest_open_time, expected_start_date",
    [
        (
            None,
            datetime(2026, 1, 1, tzinfo=timezone.utc),
        ),
        (
            datetime(2026, 1, 10, tzinfo=timezone.utc),
            datetime(2026, 1, 11, tzinfo=timezone.utc),
        ),
    ],
    ids=[
        "initial_loading",
        "incremental_loading",
    ],
)
def test_main_pipeline(
    pipeline_mocks,
    latest_open_time,
    expected_start_date,
):

    # Arrange
    pipeline_mocks["get_latest_open_time"].return_value = latest_open_time

    # Act
    main.main()

    # Assert
    pipeline_mocks["create_table"].assert_called_once()
    pipeline_mocks["get_latest_open_time"].assert_called_once()

    pipeline_mocks["fetch_data"].assert_called_once_with(
        expected_start_date,
        main.END_DATE,
        main.BATCH_DAYS,
    )

    pipeline_mocks["transform_data"].assert_called_once_with(
        [["fake_record"]]
    )

    pipeline_mocks["validate_data"].assert_called_once_with(
        "fake_dataframe"
    )

    pipeline_mocks["save_to_postgres"].assert_called_once_with(
        "fake_dataframe"
    )

    pipeline_mocks["run_daily_returns"].assert_called_once()


def test_main_no_new_data(pipeline_mocks):

    # Arrange
    pipeline_mocks["get_latest_open_time"].return_value = main.END_DATE

    # Act
    main.main()

    # Assert
    pipeline_mocks["create_table"].assert_called_once()
    pipeline_mocks["get_latest_open_time"].assert_called_once()

    pipeline_mocks["fetch_data"].assert_not_called()
    pipeline_mocks["transform_data"].assert_not_called()
    pipeline_mocks["validate_data"].assert_not_called()
    pipeline_mocks["save_to_postgres"].assert_not_called()
    pipeline_mocks["run_daily_returns"].assert_not_called()
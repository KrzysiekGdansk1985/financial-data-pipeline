import logging
from datetime import timedelta

from src.config import BATCH_DAYS, END_DATE, START_DATE
from src.db import create_table, get_latest_open_time, save_to_postgres
from src.extract import fetch_data
from src.logger_config import setup_logging
from src.sql_runner import run_daily_returns
from src.transform import transform_data
from src.validate import validate_data

logger = logging.getLogger(__name__)


def main() -> None:
    """Uruchamia cały pipeline ETL."""

    setup_logging()

    logger.info("Pipeline started")

    create_table()
    latest_open_time = get_latest_open_time()

    if latest_open_time is None:
        start_date = START_DATE
    else:
        start_date = latest_open_time + timedelta(days=1)

    if start_date > END_DATE:
        logger.info("No new data to fetch")
        return

    all_data = fetch_data(start_date, END_DATE, BATCH_DAYS)
    
    df = transform_data(all_data)
    
    validate_data(df)

    save_to_postgres(df)

    daily_returns = run_daily_returns("sql/daily_returns.sql")
    
    logger.info("Daily returns calculated")
    logger.info("Analytics records: %s", len(daily_returns))

    logger.info("Pipeline finished successfully")

if __name__ == "__main__":
    main()


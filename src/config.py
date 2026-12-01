from datetime import datetime, timezone

SYMBOL = "BTCUSDT"
INTERVAL = "1d"

START_DATE = datetime(
    2026, 1, 1,
    tzinfo=timezone.utc
)

END_DATE = datetime(
    2026, 1, 15,
    tzinfo=timezone.utc
)

BATCH_DAYS = 5

import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from zoneinfo import ZoneInfo

from app.core.database import SessionLocal
from app.services.sync_service import run_sync

logging.basicConfig(level=logging.INFO)
KOLKATA = ZoneInfo("Asia/Kolkata")
scheduler = BlockingScheduler(timezone=KOLKATA)


def trading_day_job():
    logging.info("Starting scheduled stock sync")
    db = SessionLocal()
    try:
        result = run_sync(db)
        logging.info("Scheduled stock sync completed: %s", result)
    finally:
        db.close()


scheduler.add_job(
    trading_day_job,
    CronTrigger(day_of_week="mon-fri", hour=16, minute=0, timezone=KOLKATA),
    id="daily-stock-sync",
    replace_existing=True,
    coalesce=True,
    max_instances=1,
)

if __name__ == "__main__":
    scheduler.start()

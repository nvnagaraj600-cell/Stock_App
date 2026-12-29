from datetime import datetime, timezone
from datetime import date
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.models import (Stock, GoogleSheetSync, GeneratedSignal, SignalState,
                               DailyStockSnapshot, DailyExecutionLog)
from app.services.google_sheets import fetch_sheet, GoogleSheetsError
from app.services.column_mapping import DEFAULT_COLUMN_NAMES, number, integer
from app.services.signal_engine import evaluate_signals
from app.services.notifications import queue_signal_notifications, deliver_pending
from app.core.config import settings


def run_sync(db: Session | None = None):
    owns_db = db is None
    db = db or SessionLocal()
    log = DailyExecutionLog(status="running")
    db.add(log)
    db.commit()
    try:
        today = date.today().isoformat()
        holidays = {item.strip() for item in settings.nse_holidays.split(",") if item.strip()}
        if today in holidays:
            log.status = "skipped"
            log.details = {"reason": "NSE exchange holiday", "date": today}
            db.commit()
            return {"status": "skipped", "reason": "NSE exchange holiday"}
        headers, records = fetch_sheet()
        for record in records:
            symbol = str(record.get(DEFAULT_COLUMN_NAMES["symbol"], "")).strip()
            if not symbol:
                continue
            stock = db.query(Stock).filter_by(symbol=symbol).first()
            if not stock:
                stock = Stock(symbol=symbol)
                db.add(stock)
                db.flush()
            for field in ("public_holdings", "cmp", "difference", "monthly_open", "yearly_open",
                          "yearly_swing", "monthly_swing", "anniversary_high", "anniversary_low",
                          "anniversary_date", "year", "lot_size", "amount"):
                column = DEFAULT_COLUMN_NAMES[field]
                value = record.get(column)
                if field in ("cmp", "difference", "monthly_open", "yearly_open", "market_cap_cr", "amount"):
                    value = number(value)
                elif field == "lot_size":
                    value = integer(value)
                setattr(stock, field, value)
            stock.market_cap_cr = number(record.get(DEFAULT_COLUMN_NAMES["market_cap_cr"]))
            timestamp = datetime.now(timezone.utc)
            stock.source_timestamp = timestamp
            signal, reasons = evaluate_signals(
                stock.yearly_swing, stock.monthly_swing,
                stock.anniversary_high, stock.anniversary_low
            )
            stock.combined_signal = signal
            db.flush()
            db.add(GeneratedSignal(stock_id=stock.id, signal=signal, reasons=reasons,
                                   data_timestamp=timestamp))
            state = db.query(SignalState).filter_by(stock_id=stock.id).first()
            previous = state.active_signal if state else "HOLD"
            if not state:
                state = SignalState(stock_id=stock.id)
                db.add(state)
            state.active_signal = signal
            state.updated_at = timestamp
            if previous != signal:
                queue_signal_notifications(db, stock, signal, timestamp)
        db.commit()
        deliver_pending(db)
        db.add(GoogleSheetSync(status="success", records_read=len(records)))
        db.commit()
        log.status = "success"
        log.details = {"records_read": len(records), "timestamp": datetime.now(timezone.utc).isoformat()}
        db.commit()
        return {"status": "success", "records_read": len(records)}
    except GoogleSheetsError as exc:
        log.status = "failure"
        log.details = {"error": str(exc)}
        db.add(GoogleSheetSync(status="failure", records_read=0, error=str(exc)))
        db.commit()
        return {"status": "failure", "error": str(exc)}
    finally:
        if owns_db:
            db.close()

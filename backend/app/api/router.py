from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.models import Stock, GeneratedSignal, GoogleSheetSync, NotificationHistory
from app.schemas.schemas import StockCreate, StockOut
from app.services.sync_service import run_sync
from app.services.notifications import deliver_pending, queue_test_buy_notification

router = APIRouter(prefix="/api")


def admin_required(x_api_key: str = Header(default="")):
    if x_api_key != settings.admin_api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/stocks", response_model=list[StockOut])
def stocks(db: Session = Depends(get_db)):
    return db.query(Stock).order_by(Stock.symbol).all()


@router.get("/stocks/{symbol}", response_model=StockOut)
def stock_detail(symbol: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(func.upper(Stock.symbol) == symbol.upper()).first()
    if not stock:
        raise HTTPException(404, "Stock not found")
    return stock


@router.post("/stocks", response_model=StockOut, dependencies=[Depends(admin_required)])
def create_stock(payload: StockCreate, db: Session = Depends(get_db)):
    existing = db.query(Stock).filter_by(symbol=payload.symbol.upper()).first()
    if existing:
        raise HTTPException(409, "Stock already exists")
    stock = Stock(symbol=payload.symbol.upper())
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock


@router.delete("/stocks/{symbol}", dependencies=[Depends(admin_required)])
def delete_stock(symbol: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(func.upper(Stock.symbol) == symbol.upper()).first()
    if not stock:
        raise HTTPException(404, "Stock not found")
    db.delete(stock)
    db.commit()
    return {"status": "deleted"}


@router.get("/signals")
def signals(symbol: str | None = None, db: Session = Depends(get_db)):
    query = db.query(GeneratedSignal)
    if symbol:
        stock = db.query(Stock).filter(func.upper(Stock.symbol) == symbol.upper()).first()
        if not stock:
            return []
        query = query.filter_by(stock_id=stock.id)
    return [{"id": row.id, "stock_id": row.stock_id, "signal": row.signal,
             "reasons": row.reasons, "created_at": row.created_at.isoformat()}
            for row in query.order_by(GeneratedSignal.created_at.desc()).limit(500).all()]


@router.get("/signals/{symbol}")
def signal_detail(symbol: str, db: Session = Depends(get_db)):
    stock = db.query(Stock).filter(func.upper(Stock.symbol) == symbol.upper()).first()
    if not stock:
        raise HTTPException(404, "Stock not found")
    rows = db.query(GeneratedSignal).filter_by(stock_id=stock.id).order_by(
        GeneratedSignal.created_at.desc()
    ).limit(100).all()
    return [{"signal": row.signal, "reasons": row.reasons,
             "created_at": row.created_at.isoformat()} for row in rows]


@router.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total = db.query(Stock).count()
    buy = db.query(Stock).filter_by(combined_signal="BUY").count()
    sell = db.query(Stock).filter_by(combined_signal="SELL").count()
    hold = db.query(Stock).filter_by(combined_signal="HOLD").count()
    last_sync = db.query(GoogleSheetSync).order_by(GoogleSheetSync.timestamp.desc()).first()
    return {"total_stocks": total, "buy": buy, "sell": sell, "hold": hold,
            "last_sync": last_sync.timestamp.isoformat() if last_sync else None}


@router.post("/sync/google-sheets", dependencies=[Depends(admin_required)])
def sync(db: Session = Depends(get_db)):
    return run_sync(db)


@router.get("/sync/status")
def sync_status(db: Session = Depends(get_db)):
    last = db.query(GoogleSheetSync).order_by(GoogleSheetSync.timestamp.desc()).first()
    if not last:
        return {"status": "never", "timestamp": None}
    return {"status": last.status, "timestamp": last.timestamp.isoformat(),
            "records_read": last.records_read, "error": last.error}


@router.post("/signals/evaluate", dependencies=[Depends(admin_required)])
def evaluate(db: Session = Depends(get_db)):
    return run_sync(db)


@router.get("/notifications/history")
def notification_history(db: Session = Depends(get_db)):
    rows = db.query(NotificationHistory).order_by(NotificationHistory.created_at.desc()).limit(200).all()
    return [{"event_id": r.event_id, "channel": r.channel, "status": r.status,
             "response": r.response, "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/notifications/test", dependencies=[Depends(admin_required)])
def notification_test(db: Session = Depends(get_db)):
    item = queue_test_buy_notification(db)
    results = deliver_pending(db, event_ids=[item.event_id])
    result = next((entry for entry in results if entry["event_id"] == item.event_id), None)
    if result is None or result["status"] != "sent":
        error = result.get("error", "Telegram test delivery was not attempted") if result else "Telegram test delivery was not attempted"
        raise HTTPException(status_code=503, detail=error)
    return {"status": "sent", "channel": "telegram", "event_id": item.event_id}


@router.get("/scheduler/status")
def scheduler_status():
    return {"scheduler": "separate-worker", "timezone": "Asia/Kolkata",
            "schedule": "Monday-Friday 16:00"}


@router.post("/scheduler/run-now", dependencies=[Depends(admin_required)])
def scheduler_run(db: Session = Depends(get_db)):
    return run_sync(db)

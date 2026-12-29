from datetime import datetime
from pydantic import BaseModel


class StockCreate(BaseModel):
    symbol: str


class StockOut(BaseModel):
    id: int
    symbol: str
    public_holdings: str | None = None
    market_cap_cr: float | None = None
    cmp: float | None = None
    difference: float | None = None
    monthly_open: float | None = None
    yearly_open: float | None = None
    yearly_swing: str | None = None
    monthly_swing: str | None = None
    anniversary_high: str | None = None
    anniversary_low: str | None = None
    anniversary_date: str | None = None
    year: str | None = None
    lot_size: int | None = None
    amount: float | None = None
    combined_signal: str
    source_timestamp: datetime | None = None

    model_config = {"from_attributes": True}

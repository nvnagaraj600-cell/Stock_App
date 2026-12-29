DEFAULT_COLUMN_NAMES = {
    "symbol": "NSE:SYMBOL",
    "public_holdings": "Public Holdings",
    "market_cap_cr": "Mar Cap in Cr",
    "cmp": "CMP",
    "difference": "Difference",
    "monthly_open": "Monthly Open",
    "yearly_open": "Yearly Open",
    "yearly_swing": "Yearly Swing",
    "monthly_swing": "Monthly Swing",
    "anniversary_high": "Anniversary High",
    "anniversary_low": "Anniversary Low",
    "anniversary_date": "Anniversary Date",
    "year": "Year",
    "lot_size": "Lot Size",
    "amount": "Amount",
}


def number(value):
    if value is None:
        return None
    text = str(value).strip().replace(",", "")
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def integer(value):
    parsed = number(value)
    return int(parsed) if parsed is not None else None

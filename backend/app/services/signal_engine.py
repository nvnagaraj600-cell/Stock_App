def normalize(value):
    if value is None:
        return None
    text = str(value).strip().upper()
    if not text or text.startswith("#"):
        return None
    return text


def evaluate_signals(yearly, monthly, anniversary_high, anniversary_low):
    values = [normalize(yearly), normalize(monthly), normalize(anniversary_high), normalize(anniversary_low)]
    names = ["Yearly Swing", "Monthly Swing", "Anniversary High", "Anniversary Low"]
    if any(value is None for value in values):
        return "HOLD", {name: value or "INVALID" for name, value in zip(names, values)}
    if all(value == "BUY" for value in values):
        return "BUY", dict(zip(names, values))
    if all(value == "SELL" for value in values):
        return "SELL", dict(zip(names, values))
    return "HOLD", dict(zip(names, values))

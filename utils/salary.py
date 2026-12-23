import re


def advertised_pay(text):
    currency = r"(?:LKR|Rs\.?|USD|EUR|GBP|[$£€])"
    amount = r"\d+(?:,\d{3})*(?:\.\d+)?(?:[kK]\b)?"
    period = r"(?:/|per\s+|a\s+)?\s*(?:hourly|monthly|annually|yearly|hour|month|year|annum|hr|mo|yr)\b"
    pattern = rf"{currency}\s*{amount}(?:\s*(?:[-–—]|to)\s*(?:{currency}\s*)?{amount})?(?:\s*{period})?"
    for match in re.finditer(pattern, text or "", re.I):
        before = text[max(0, match.start()-55):match.start()]
        if re.search(r"\b(?:salary|pay|remuneration|compensation|stipend|wage|base rate)\b[^.!?]*$", before, re.I):
            return match.group()
        if re.search(period, match.group(), re.I) and not re.search(
                r"budget|allowance|bonus|benefit|reimbursement|credit", before, re.I):
            return match.group()
    return None


def format_pay_range(data):
    if not isinstance(data, dict):
        return None
    low, high = data.get("min"), data.get("max")
    if not (low or high):
        return None
    amount = f"{low} - {high}" if low and high else f"from {low}" if low else f"up to {high}"
    period = data.get("interval")
    return f"{data.get('currency') or ''} {amount}".strip() + (f" / {period}" if period else "")

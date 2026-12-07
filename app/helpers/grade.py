from decimal import Decimal, ROUND_HALF_UP

def calculate_grade(mark: Decimal | float | int) -> str:
    value = Decimal(str(mark))
    if value < 0 or value > 100: raise ValueError("Mark must be between 0 and 100")
    if value >= 80: return "A"
    if value >= 70: return "B"
    if value >= 60: return "C"
    if value >= 50: return "D"
    return "F"

def round_mark(value: Decimal | float | int) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

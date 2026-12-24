"""Money is stored as integer cents. API accepts/returns dollars."""
from decimal import Decimal, ROUND_HALF_UP


def to_cents(dollars) -> int:
    return int((Decimal(str(dollars)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def dollars(cents: int) -> float:
    return round(cents / 100, 2)

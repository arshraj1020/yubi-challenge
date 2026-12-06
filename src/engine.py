"""Deterministic fixed-rate bond pricing, using Decimal throughout."""
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, localcontext


def D(value: object) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("boolean is not a number")
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("non-finite number")
    return result


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def add_months(anchor: date, months: int, end_of_month: bool = False) -> date:
    index = anchor.year * 12 + anchor.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    last = calendar.monthrange(year, month)[1]
    return date(year, month, last if end_of_month else min(anchor.day, last))


def year_fraction(start: date, end: date, convention: str) -> Decimal:
    if end < start:
        raise ValueError("end precedes start")
    if convention == "ACT/365F":
        return D((end - start).days) / D(365)
    if convention == "ACT/ACT-ISDA":
        total = D(0)
        cursor = start
        while cursor < end:
            boundary = min(end, date(cursor.year + 1, 1, 1))
            total += D((boundary - cursor).days) / D(366 if calendar.isleap(cursor.year) else 365)
            cursor = boundary
        return total
    if convention == "30/360-US":
        d1, d2 = start.day, end.day
        if start.month == 2 and d1 == calendar.monthrange(start.year, 2)[1]:
            d1 = 30
        if end.month == 2 and d2 == calendar.monthrange(end.year, 2)[1] and d1 == 30:
            d2 = 30
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 >= 30:
            d2 = 30
        return D(360 * (end.year - start.year) + 30 * (end.month - start.month) + d2 - d1) / D(360)
    raise ValueError("unsupported day count")


@dataclass(frozen=True)
class Bond:
    issue: date
    maturity: date
    coupon_rate: Decimal
    frequency: int
    face: Decimal = Decimal("100")
    day_count: str = "ACT/365F"

    def __post_init__(self) -> None:
        if self.issue >= self.maturity or self.frequency not in (1, 2, 4, 12):
            raise ValueError("invalid dates or coupon frequency")
        if self.face <= 0 or self.coupon_rate < 0:
            raise ValueError("face must be positive and coupon nonnegative")
        year_fraction(self.issue, self.maturity, self.day_count)
        if len(self.schedule()) > 1200:
            raise ValueError("schedule exceeds 1200 periods")

    def schedule(self) -> list[date]:
        """Backwards maturity-anchored dates; first period may be a short stub."""
        step = 12 // self.frequency
        eom = self.maturity.day == calendar.monthrange(self.maturity.year, self.maturity.month)[1]
        dates = [self.maturity]
        n = 1
        while True:
            preceding = add_months(self.maturity, -step * n, eom)
            if preceding <= self.issue:
                break
            dates.append(preceding)
            n += 1
            if n > 1200:
                raise ValueError("schedule exceeds 1200 periods")
        return [self.issue] + list(reversed(dates))

    def cashflows(self) -> list[tuple[date, date, Decimal]]:
        dates = self.schedule()
        return [(a, b, self.face * self.coupon_rate * year_fraction(a, b, self.day_count)
                 + (self.face if b == self.maturity else D(0))) for a, b in zip(dates, dates[1:])]


def price(bond: Bond, settlement: date, ytm: Decimal, demand_elasticity: Decimal | None = None,
          reference_quantity: Decimal | None = None, price_change: Decimal | None = None) -> dict:
    """Yield is nominal annual, compounded at coupon frequency; prices per face amount."""
    if not bond.issue <= settlement < bond.maturity:
        raise ValueError("settlement must be on/after issue and before maturity")
    if ytm <= -D(bond.frequency):
        raise ValueError("yield must exceed negative compounding frequency")
    if demand_elasticity is not None and demand_elasticity < 0:
        raise ValueError("demand elasticity must be nonnegative")
    with localcontext() as ctx:
        ctx.prec = 34
        flows = bond.cashflows()
        current = next((a, b, amount) for a, b, amount in flows if a <= settlement < b)
        previous, upcoming, _ = current
        fraction_elapsed = year_fraction(previous, settlement, bond.day_count) / year_fraction(previous, upcoming, bond.day_count)
        accrued = bond.face * bond.coupon_rate * year_fraction(previous, settlement, bond.day_count)
        base = D(1) + ytm / D(bond.frequency)
        dirty = D(0)
        first_derivative = D(0)
        second_derivative = D(0)
        details = []
        for index, (start, end, amount) in enumerate(flows):
            if end <= settlement:
                continue
            exponent = year_fraction(settlement, upcoming, bond.day_count) / year_fraction(previous, upcoming, bond.day_count) + D(len(details))
            pv = amount / (base ** exponent)
            dirty += pv
            first_derivative -= pv * exponent / (D(bond.frequency) * base)
            second_derivative += pv * exponent * (exponent + D(1)) / (D(bond.frequency) ** 2 * base ** 2)
            details.append({"date": end.isoformat(), "cashflow": str(amount), "present_value": str(pv), "periods": str(exponent)})
        result = {"clean_price": str(dirty - accrued), "dirty_price": str(dirty),
                  "accrued_interest": str(accrued), "modified_duration": str(-first_derivative / dirty),
                  "convexity": str(second_derivative / dirty), "cashflows": details}
        if demand_elasticity is not None:
            if reference_quantity is None or price_change is None or reference_quantity < 0 or price_change <= -D(1):
                raise ValueError("demand needs nonnegative reference_quantity and price_change > -1")
            result["demand"] = {"elasticity": str(demand_elasticity),
                                "price_change": str(price_change),
                                "projected_quantity": str(reference_quantity * (D(1) + price_change) ** (-demand_elasticity))}
        return result


def from_record(record: dict) -> tuple[Bond, date, Decimal, dict]:
    bond = Bond(parse_date(record["issue"]), parse_date(record["maturity"]), D(record["coupon_rate"]),
                int(record["frequency"]), D(record.get("face", 100)), record.get("day_count", "ACT/365F"))
    demand = record.get("demand")
    extra = {} if demand is None else {"demand_elasticity": D(demand["elasticity"]),
                                       "reference_quantity": D(demand["reference_quantity"]),
                                       "price_change": D(demand["price_change"])}
    return bond, parse_date(record["settlement"]), D(record["ytm"]), extra

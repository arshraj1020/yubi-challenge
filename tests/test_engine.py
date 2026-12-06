import unittest
from datetime import date
from decimal import Decimal
from src.engine import Bond, D, price, year_fraction


class PricingTests(unittest.TestCase):
    def setUp(self):
        self.bond = Bond(date(2025, 1, 1), date(2028, 1, 1), D("0.05"), 1)

    def test_par_on_coupon_date(self):
        result = price(self.bond, date(2026, 1, 1), D("0.05"))
        self.assertEqual(D(result["dirty_price"]), D("100"))
        self.assertEqual(D(result["accrued_interest"]), D(0))

    def test_zero_coupon_analytic(self):
        bond = Bond(date(2025, 1, 1), date(2027, 1, 1), D(0), 1)
        result = price(bond, date(2025, 1, 1), D("0.10"))
        self.assertAlmostEqual(float(result["dirty_price"]), 100 / 1.1 ** 2, places=11)

    def test_clean_dirty_identity_and_monotonic_yield(self):
        settlement = date(2026, 3, 1)
        low = price(self.bond, settlement, D("0.03"))
        high = price(self.bond, settlement, D("0.08"))
        self.assertLess(abs(D(low["dirty_price"]) - D(low["clean_price"]) - D(low["accrued_interest"])), D("1e-26"))
        self.assertGreater(D(low["dirty_price"]), D(high["dirty_price"]))
        self.assertGreater(D(low["modified_duration"]), 0)
        self.assertGreater(D(low["convexity"]), 0)

    def test_duration_finite_difference(self):
        settlement = date(2026, 3, 1)
        h = D("0.000001")
        center = price(self.bond, settlement, D("0.05"))
        up = price(self.bond, settlement, D("0.05") + h)
        down = price(self.bond, settlement, D("0.05") - h)
        estimate = (D(down["dirty_price"]) - D(up["dirty_price"])) / (2 * h * D(center["dirty_price"]))
        self.assertLess(abs(estimate - D(center["modified_duration"])), D("0.000001"))

    def test_leap_day_and_month_end(self):
        self.assertEqual(year_fraction(date(2024, 1, 1), date(2025, 1, 1), "ACT/ACT-ISDA"), D(1))
        bond = Bond(date(2024, 1, 31), date(2025, 1, 31), D("0.06"), 2, day_count="30/360-US")
        self.assertEqual(bond.schedule(), [date(2024, 1, 31), date(2024, 7, 31), date(2025, 1, 31)])
        self.assertEqual(len(price(bond, date(2024, 2, 29), D("0.06"))["cashflows"]), 2)

    def test_stubs_and_settlement_boundaries(self):
        bond = Bond(date(2025, 2, 1), date(2026, 1, 1), D("0.06"), 2)
        self.assertEqual(bond.schedule()[1], date(2025, 7, 1))
        with self.assertRaises(ValueError):
            price(bond, bond.maturity, D("0.06"))
        with self.assertRaises(ValueError):
            price(bond, bond.issue, D("-2"))

    def test_demand_and_invalid_inputs(self):
        result = price(self.bond, date(2025, 1, 1), D("0.05"), D(2), D(100), D("0.1"))
        self.assertLess(D(result["demand"]["projected_quantity"]), D(100))
        with self.assertRaises(ValueError):
            D("NaN")
        with self.assertRaises(ValueError):
            year_fraction(date(2025, 1, 1), date(2025, 1, 2), "unknown")


if __name__ == "__main__":
    unittest.main()

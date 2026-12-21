import unittest
from datetime import datetime

from loteria_navidad.core import SourceError, check, parse_entry


def fixture(state, prizes=None):
    def get(suffix):
        return {"year": 2026, "status": state} if suffix else prizes
    return get


class CoreTest(unittest.TestCase):
    def test_pre_draw_is_not_zero_or_historical(self):
        def get(suffix):
            self.assertEqual(suffix, "CurrentStatus")
            return {"year": 2026, "status": 0}
        result = check(["00001"], get=get)
        self.assertEqual(result["state"], "not_started")
        self.assertIsNone(result["entries"][0]["gross_eur"])

    def test_started_but_source_still_empty(self):
        def get(suffix):
            return {"year": 2026, "status": 0, "drawDate": "2026-12-22T09:00:00+01:00"}
        for hour, expected in [("08:59", "not_started"), ("09:00", "awaiting_results")]:
            with self.subTest(hour=hour):
                now = datetime.fromisoformat(f"2026-12-22T{hour}:00+01:00")
                result = check(["00001"], get=get, now=now)
                self.assertEqual(result["state"], expected)
                self.assertIsNone(result["total_gross_eur"])

    def test_verified_only_when_source_says_so(self):
        for state, expected in [(2, False), (3, False), (4, True)]:
            with self.subTest(state=state):
                result = check(["12345"], get=fixture(state, {"year": 2026, "status": state, "12345": "200"}))
                self.assertIs(result["officially_verified"], expected)

    def test_duplicate_and_tax(self):
        result = check(["00042;0,20", "00042;0.20", "00042", "55555"], get=fixture(2, {
            "year": "2026", "status": "2", "42": "4000000",
        }))
        self.assertEqual(result["entries"][0]["number"], "00042")
        self.assertEqual(result["entries"][0]["estimated_net_eur"], "3280.00")
        self.assertEqual(result["entries"][3]["gross_eur"], "0.00")
        self.assertEqual(result["total_estimated_net_eur"], "334560.00")

    def test_rejects_stale_and_conflicting_data(self):
        for year, state in [(2025, 1), (2026, 2)]:
            with self.subTest(year=year, state=state), self.assertRaises(SourceError):
                check(["12345"], get=fixture(1, {"year": year, "status": state, "12345": "200"}))

    def test_partial(self):
        result = check(["12345"], get=fixture(1, {"year": 2026, "status": 1, "12345": "200"}))
        self.assertEqual(result["total_gross_eur"], "20.00")
        self.assertEqual(result["state"], "partial")
        self.assertFalse(result["officially_verified"])

    def test_invalid_input(self):
        for entry in ["1234", "00000;0", "01234;20,01", "12345;1e-2", 12345]:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                parse_entry(entry)

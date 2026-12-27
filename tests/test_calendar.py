import unittest

from ccziwei_mcp.calendar import InputError
from ccziwei_mcp.server import calculate


def chart(day, wall, **kwargs):
    return calculate("chart_time", {"date": day, "time": wall, **kwargs})


def timing(day, wall, **kwargs):
    return chart(day, wall, **kwargs)["timing"]


class MainlandTimeTests(unittest.TestCase):
    def spring(self, day):
        self.assertEqual(timing(day, "01:59:59")["standard"], day + "T01:59:59")
        for t in ("02:00:00", "02:30:00", "02:59:59"):
            with self.assertRaisesRegex(InputError, "Nonexistent"):
                timing(day, t)
        self.assertEqual(timing(day, "03:00:00")["standard"], day + "T02:00:00")
        self.assertEqual(timing(day, "03:00:01")["dst_minutes"], 60)
        self.assertEqual(timing(day, "02:00", clock="standard")["dst_minutes"], 0)

    def autumn(self, day):
        self.assertEqual(timing(day, "00:59:59")["dst_minutes"], 60)
        for t in ("01:00:00", "01:30:00", "01:59:59"):
            with self.assertRaisesRegex(InputError, "Repeated"):
                timing(day, t)
            self.assertEqual(timing(day, t, fold=0)["standard"], day + "T00" + t[2:])
            self.assertEqual(timing(day, t, fold=1)["standard"], day + "T" + t)
        # Consecutive physical seconds on opposite sides of the rollback.
        self.assertEqual(timing(day, "01:59:59", fold=0)["standard"], day + "T00:59:59")
        self.assertEqual(timing(day, "01:00:00", fold=1)["standard"], day + "T01:00:00")
        self.assertEqual(timing(day, "02:00:00")["dst_minutes"], 0)

    def test_start_1986(self):
        self.spring("1986-05-04")

    def test_end_1986(self):
        self.autumn("1986-09-14")

    def test_start_1987(self):
        self.spring("1987-04-12")

    def test_end_1987(self):
        self.autumn("1987-09-13")

    def test_start_1988(self):
        self.spring("1988-04-17")

    def test_end_1988(self):
        self.autumn("1988-09-11")

    def test_start_1989(self):
        self.spring("1989-04-16")

    def test_end_1989(self):
        self.autumn("1989-09-17")

    def test_start_1990(self):
        self.spring("1990-04-15")

    def test_end_1990(self):
        self.autumn("1990-09-16")

    def test_start_1991(self):
        self.spring("1991-04-14")

    def test_end_1991(self):
        self.autumn("1991-09-15")

    def test_no_other_summers_or_spurious_fold(self):
        for y in (1951, 1985, 1992, 2050):
            self.assertEqual(timing(f"{y}-07-01", "12:00")["dst_minutes"], 0)
        for basis in ("civil", "standard"):
            with self.assertRaises(InputError):
                timing("1991-07-01", "12:00", clock=basis, fold=0)

    def test_summer_date_rollover_and_no_double_adjustment(self):
        a = chart("1990-07-01", "00:30", longitude=87.62)
        b = chart("1990-06-30", "23:30", longitude=87.62, clock="standard")
        self.assertEqual(a["timing"]["local"], "1990-06-30T21:17:08")
        self.assertEqual(a["timing"]["dst_minutes"], 60)
        for key in ("local", "equation_minutes", "standard", "term_start"):
            self.assertEqual(a["timing"][key], b["timing"][key])
        self.assertEqual(a["pillars"], b["pillars"])

    def test_dst_crosses_month_boundary(self):
        before = chart("1990-07-07", "18:00:27", longitude=130)
        after = chart("1990-07-07", "18:00:28", longitude=87)
        self.assertEqual(before["timing"]["term"], "夏至")
        self.assertEqual(after["timing"]["term"], "小暑")
        self.assertEqual(before["pillars"]["month"], "壬午")
        self.assertEqual(after["pillars"]["month"], "癸未")


class CalendarTests(unittest.TestCase):
    def test_west_urumqi(self):
        t = timing("2024-02-29", "00:45", longitude=87.62)
        self.assertEqual(t["longitude_minutes"], -129.52)
        self.assertAlmostEqual(t["equation_minutes"], -13.053786, places=5)
        self.assertEqual(t["local"], "2024-02-28T22:22:25")
        self.assertEqual(t["day_offset"], -1)

    def test_east_harbin(self):
        t = timing("2024-11-03", "23:35", longitude=126.63)
        self.assertEqual(t["longitude_minutes"], 26.52)
        self.assertEqual(t["equation_minutes"], 16.290266)
        self.assertEqual(t["solar_minutes"], 42.810266)
        self.assertEqual(t["local"], "2024-11-04T00:17:48")
        self.assertEqual(t["day_offset"], 1)

    def test_central_meridian_still_applies_equation(self):
        self.assertEqual(timing("2024-02-29", "12:00")["solar_minutes"], 0)
        t = timing("2024-02-29", "12:00", longitude=120)
        self.assertEqual(t["solar_minutes"], -13.053786)

    def test_lunar_leap_roundtrip(self):
        lunar = {"date": "2023-02-01", "leap": True}
        result = {"solar": "2023-03-22", "lunar": lunar}
        self.assertEqual(calculate("convert_calendar", {"calendar": "lunar", **lunar}), result)
        self.assertEqual(calculate("convert_calendar", {"date": result["solar"]}), result)
        self.assertEqual(chart("2023-02-01", "13:41", calendar="lunar", leap=True),
                         chart("2023-03-22", "13:41"))

    def test_invalid_month_and_year_bounds(self):
        for args in ({"date": "2024-02-01", "calendar": "lunar", "leap": True},
                     {"date": "2023-02-30", "calendar": "lunar", "leap": True},
                     {"date": "2023-02-01", "leap": True}, {"date": "2023-02-29"},
                     {"date": "1950-12-31"}, {"date": "2051-01-01"}):
            with self.assertRaises(InputError):
                calculate("convert_calendar", args)
        for d in ("1951-01-01", "2050-12-31"):
            lunar = calculate("convert_calendar", {"date": d})["lunar"]
            self.assertEqual(calculate("convert_calendar", {"calendar": "lunar", **lunar})["solar"], d)

    def test_zi_both_boundaries(self):
        d = "2024-12-31"
        early = chart("2025-01-01", "00:00:00")
        for t in ("23:00:00", "23:59:59"):
            late = chart(d, t)
            self.assertEqual(late["pillars"]["day"], "己巳")
            self.assertEqual(late["pillars"]["hour"], "甲子")
            rolled = chart(d, t, day_boundary="23:00")
            self.assertEqual(rolled["pillars"], early["pillars"])
            self.assertEqual(rolled["pillars"]["hour"], "丙子")
            self.assertEqual(rolled["timing"]["effective_date"], "2025-01-01")
        self.assertEqual(chart(d, "22:59:59", day_boundary="23:00")["pillars"]["day"], "己巳")
        self.assertEqual(early["pillars"]["hour"], "丙子")

    def test_zi_after_longitude(self):
        t = timing("2024-02-29", "00:05", longitude=120, day_boundary="23:00")
        self.assertEqual(t["local"], "2024-02-28T23:51:56")
        self.assertEqual(t["effective_date"], "2024-02-29")

    def test_lichun_by_instant(self):
        for t, lon, year, month in (("16:27:06", 130, "癸卯", "乙丑"),
                                    ("16:27:07", 87, "甲辰", "丙寅"),
                                    ("16:27:08", 87, "甲辰", "丙寅")):
            args = dict(date="2024-02-04", time=t, longitude=lon)
            out = calculate("bazi", dict(args, gender="男", target_year=2024))
            self.assertEqual(out["timing"]["lichun"], "2024-02-04T16:27:07")
            self.assertEqual((out["pillars"]["year"], out["pillars"]["month"]), (year, month))
            self.assertEqual(out["direction"], "顺行" if year == "甲辰" else "逆行")
            self.assertEqual(calculate("qimen", args)["pillars"], out["pillars"])

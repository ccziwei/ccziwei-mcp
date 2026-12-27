import unittest
from itertools import product

from ccziwei_mcp.bazi import relations, shensha, stage
from ccziwei_mcp.calendar import BRANCHES, CYCLE, STEMS, InputError, moment, voids
from ccziwei_mcp.changes import figure, liuyao
from ccziwei_mcp.server import calculate

WHEN = {"date": "2000-02-29", "time": "09:32"}
BIRTH = {**WHEN, "gender": "男", "target_year": 2025}


class ZiweiTests(unittest.TestCase):
    def test_palaces_and_flows(self):
        z = calculate("ziwei", BIRTH)
        self.assertEqual((z["soul_branch"], z["body_branch"], z["bureau"]), ("酉", "未", "水二局"))
        self.assertEqual(z["transformations"], {"禄": "太阳", "权": "武曲", "科": "太阴", "忌": "天同"})
        self.assertEqual(z["annual"]["ganzhi"], "乙巳")
        self.assertEqual(z["annual"]["palace_names"][3], "命宫")
        self.assertEqual(z["decade"]["ganzhi"], "丁亥")
        self.assertEqual(z["decade"]["transformations"]["忌"], "巨门")
        self.assertEqual(z["palaces"][7], {
            "name": "命宫", "ganzhi": "乙酉", "body": False, "ages": [2, 11],
            "major": ["武曲", "七杀"], "minor": ["文曲", "擎羊"],
        })
        self.assertEqual(len(z["palaces"]), 12)
        for key in ("major", "minor"):
            self.assertEqual(len({s for p in z["palaces"] for s in p[key]}), 14)

    def test_leap_half_and_child_period(self):
        args = dict(BIRTH, calendar="lunar", leap=True, time="00:00", target_year=2023)
        a = calculate("ziwei", dict(args, date="2023-02-15"))
        b = calculate("ziwei", dict(args, date="2023-02-16"))
        self.assertEqual((a["soul_branch"], b["soul_branch"]), ("卯", "辰"))
        self.assertEqual(b["decade"]["kind"], "童限")

    def test_late_zi_rolls_lunar_month_once(self):
        a = calculate("ziwei", dict(BIRTH, date="2024-02-09", time="23:00", day_boundary="23:00"))
        b = calculate("ziwei", dict(BIRTH, date="2024-02-10", time="00:00"))
        self.assertEqual(a["palaces"], b["palaces"])
        self.assertEqual(a["timing"]["effective_lunar"]["date"], "2024-01-01")

    def test_split_keeps_palace_month_and_advances_star_day(self):
        args = dict(BIRTH, date="2024-02-09", time="23:31", day_boundary="split")
        z = calculate("ziwei", args)
        self.assertEqual((z["palace_month"], z["star_day"]), (12, 1))
        self.assertEqual(z["soul_branch"], "丑")
        self.assertEqual(z["pillars"]["day"], "癸卯")
        self.assertEqual(z["pillars"]["hour"], "甲子")
        self.assertEqual(calculate("bazi", args)["pillars"], z["pillars"])
        leap = calculate("ziwei", dict(args, date="2023-04-06"))
        self.assertEqual((leap["palace_month"], leap["star_day"]), (2, 17))


class BaziTests(unittest.TestCase):
    def test_columns_and_decades(self):
        b = calculate("bazi", BIRTH)
        self.assertEqual(list(b["pillars"].values()), ["庚辰", "戊寅", "丁巳", "乙巳"])
        self.assertEqual(b["columns"]["day"]["hidden"], {"丙": "劫财", "庚": "正财", "戊": "伤官"})
        self.assertEqual(b["columns"]["day"]["shensha"], ["孤辰"])
        self.assertEqual(b["columns"]["day"]["stage"], "帝旺")
        self.assertEqual(b["columns"]["day"]["void"], ["子", "丑"])
        self.assertEqual(b["elements"], {"木": 2, "火": 3, "土": 2, "金": 1, "水": 0})
        self.assertEqual(b["direction"], "顺行")
        first = b["cycles"][0]
        self.assertEqual((first["ganzhi"], first["start"], first["end"], first["age"]), ("己卯", 2001, 2010, 2))
        self.assertEqual((first["ten_god"], first["hidden"]), ("食神", {"乙": "偏印"}))
        self.assertIn("三会", [r["kind"] for r in first["relations"]])
        self.assertEqual(b["years"][0]["ganzhi"], "乙巳")
        self.assertEqual(b["years"][0]["decade"], "辛巳")
        self.assertEqual(b["years"][0]["ten_god"], "偏印")
        self.assertEqual(len(b["years"]), 5)

    def test_complete_groups_and_repeated_positions(self):
        def kinds(*pairs):
            return [r["kind"] for r in relations(dict(enumerate(pairs)))]
        self.assertNotIn("三合", kinds("甲子", "庚申"))
        self.assertIn("三合", kinds("甲子", "庚申", "丙辰"))
        self.assertIn("三刑", kinds("甲寅", "乙巳", "庚申"))
        self.assertIn("六破", kinds("乙卯", "庚午"))
        self.assertIn("六合", kinds("丙寅", "乙亥"))
        self.assertIn("四冲", kinds("甲子", "庚午"))
        self.assertEqual(kinds("甲辰", "丙辰", "庚戌").count("六冲"), 2)
        self.assertEqual(kinds("甲辰", "丙辰", "庚戌").count("自刑"), 1)

    def test_all_stages_and_decan_voids(self):
        for stem in STEMS:
            self.assertEqual(len({stage(stem, b) for b in BRANCHES}), 12)
        for i, gz in enumerate(CYCLE):
            start = i // 10 * 10
            used = {g[1] for g in CYCLE[start:start + 10]}
            self.assertEqual(set(voids(gz)), set(BRANCHES) - used)

    def test_day_markers(self):
        stars = shensha({"year": "甲子", "month": "丁卯", "day": "壬辰", "hour": "庚戌"})
        self.assertIn("羊刃", stars["month"])
        self.assertIn("魁罡", stars["day"])
        self.assertIn("阴差阳错", stars["day"])

    def test_reverse_and_extended_cycles(self):
        b = calculate("bazi", dict(BIRTH, date="1951-02-01", gender="女", target_year=2050))
        self.assertEqual(b["direction"], "逆行")
        self.assertGreaterEqual(b["cycles"][-1]["end"], 2060)
        self.assertEqual(sum(c["active"] for c in b["cycles"]), 1)
        self.assertIsNotNone(b["years"][-1]["decade"])


class QimenTests(unittest.TestCase):
    def test_yang_and_center(self):
        q = calculate("qimen", WHEN)
        self.assertEqual([q[k] for k in ("yuan", "dun", "ju", "xun_head")], ["中元", "阳遁", 6, "甲辰"])
        self.assertEqual((q["chief_star"], q["star_palace"], q["star_center"]), ("天蓬", "坤", True))
        self.assertEqual((q["chief_door"], q["door_palace"]), ("休门", "坤"))
        self.assertEqual(q["palaces"][0]["star"], "天柱")
        self.assertEqual(q["palaces"][0]["god"], "九地")
        self.assertEqual(q["palaces"][4]["name"], "中")
        self.assertIsNone(q["palaces"][4]["door"])

    def test_yin_and_plates(self):
        q = calculate("qimen", {"date": "2024-09-01", "time": "23:00"})
        self.assertEqual((q["dun"], q["ju"], q["chief_star"], q["chief_door"]), ("阴遁", 7, "天冲", "伤门"))
        for field in ("heaven", "earth"):
            self.assertEqual({p[field] for p in q["palaces"]}, set("戊己庚辛壬癸丁丙乙"))
        self.assertEqual(sum(p["horse"] for p in q["palaces"]), 1)

    def test_yuan_at_exact_five_and_ten_days(self):
        for d, before, after in (("2024-02-09", "上元", "中元"), ("2024-02-14", "中元", "下元")):
            self.assertEqual(calculate("qimen", dict(date=d, time="16:27:06"))["yuan"], before)
            self.assertEqual(calculate("qimen", dict(date=d, time="16:27:07"))["yuan"], after)


class ChangesTests(unittest.TestCase):
    def test_liuyao_moving_lines(self):
        l = calculate("liuyao", dict(WHEN, coins=[6, 7, 8, 9, 7, 8]))
        self.assertEqual((l["base"]["name"], l["changed"]["name"]), ("泽水困", "水泽节"))
        self.assertEqual((l["base"]["shi"], l["base"]["ying"], l["moving"]), (1, 4, [1, 4]))
        self.assertEqual([x["branch"] for x in l["lines"]], list("寅辰午亥酉未"))
        self.assertEqual(l["lines"][0]["kin"], "妻财")
        self.assertEqual(l["lines"][0]["changed"]["kin"], "官鬼")
        self.assertEqual(l["lines"][3]["tags"], ["应", "日冲"])

    def test_all_coin_combinations(self):
        m = moment(WHEN)
        self.assertEqual(len({figure(i)["name"] for i in range(64)}), 64)
        for codes in product(range(6, 10), repeat=6):
            data = liuyao(m, {"coins": list(codes)})
            self.assertEqual(data["changed"] is None, not data["moving"])
            self.assertEqual(len(data["lines"]), 6)
            self.assertEqual(data["base"]["shi"] % 6, (data["base"]["ying"] + 3) % 6)
            self.assertEqual([x["position"] for x in data["lines"] if x["changed"]], data["moving"])
            if data["changed"]:
                expected = sum(2**i for i, c in enumerate(codes) if c in (6, 7))
                self.assertEqual(data["changed"], figure(expected))

    def test_meihua(self):
        h = calculate("meihua", dict(WHEN, numbers=[3, 8, 2]))
        self.assertEqual([h[k]["name"] for k in ("base", "mutual", "changed")], ["火地晋", "水山蹇", "火水未济"])
        self.assertEqual([h[k] for k in ("moving_line", "body", "use", "changed_use")], [2, "离", "坤", "坎"])
        self.assertEqual(h["relations"]["use"], "我生")

    def test_two_numbers_and_hour(self):
        args = dict(WHEN, numbers=[8, 16], time="00:00")
        self.assertEqual(calculate("meihua", args)["moving_line"], 6)
        self.assertEqual(calculate("meihua", dict(args, add_hour=True))["moving_line"], 1)


class ValidationTests(unittest.TestCase):
    def test_reject_bad_values(self):
        for name, data in (
            ("bazi", dict(BIRTH, target_year=1999)), ("ziwei", dict(BIRTH, gender="")),
            ("qimen", dict(WHEN, time="24:00")), ("qimen", dict(WHEN, time="23:60")),
            ("chart_time", dict(WHEN, longitude=True)), ("chart_time", dict(WHEN, longitude=181)),
            ("chart_time", dict(WHEN, fold=False)), ("chart_time", dict(WHEN, unknown=1)),
            ("liuyao", WHEN), ("liuyao", dict(WHEN, coins=[6, 7, 8, 9, 6, 7.0])),
            ("liuyao", dict(WHEN, coins=[6, 7, 8, 9, 6, 10])),
            ("meihua", dict(WHEN, numbers=[1, 2, 3], add_hour=True)),
            ("meihua", dict(WHEN, numbers=[1, True])), ("meihua", dict(WHEN, numbers=[0, 1])),
        ):
            with self.subTest(name=name, data=data), self.assertRaises(InputError):
                calculate(name, data)

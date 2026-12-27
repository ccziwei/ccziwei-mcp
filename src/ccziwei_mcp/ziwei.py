"""Zi Wei Dou Shu in a twelve-position ring starting at 寅."""

from datetime import timedelta

from .calendar import BRANCHES, CYCLE, STEMS, Moment, lunar_date

NAMES = "命宫 父母宫 福德宫 田宅宫 官禄宫 交友宫 迁移宫 疾厄宫 财帛宫 子女宫 夫妻宫 兄弟宫".split()
RING = BRANCHES[2:] + BRANCHES[:2]
CHANGES = (
    "廉贞 破军 武曲 太阳", "天机 天梁 紫微 太阴", "天同 天机 文昌 廉贞",
    "太阴 天同 天机 巨门", "贪狼 太阴 右弼 天机", "武曲 贪狼 天梁 文曲",
    "太阳 武曲 太阴 天同", "巨门 太阳 文曲 文昌", "天梁 紫微 左辅 武曲", "破军 巨门 太阴 贪狼",
)


def transformations(stem: str) -> dict:
    return dict(zip("禄权科忌", CHANGES[STEMS.index(stem)].split(), strict=True))


def positions(number: int, day: int, month: int, hour: int, year: str) -> tuple[dict, dict]:
    # Advance to a multiple of the bureau. Even steps go forward, odd steps backward.
    gap = -day % number
    pole = (day + gap) // number - 1 + (gap if gap % 2 == 0 else -gap)
    major = {}
    for name, step in zip("紫微 天机 太阳 武曲 天同 廉贞".split(), (0, 1, 3, 4, 5, 8)):
        major[name] = (pole - step) % 12
    for name, step in zip("天府 太阴 贪狼 巨门 天相 天梁 七杀 破军".split(), (0, 1, 2, 3, 4, 5, 6, 10)):
        major[name] = (step - pole) % 12

    stem = STEMS.index(year[0])
    group = BRANCHES.index(year[1]) % 4
    lu = RING.index("寅卯巳午巳午申酉亥子"[stem])
    minor = {
        "左辅": 2 + month, "右弼": 8 - month,
        "文昌": 8 - hour, "文曲": 2 + hour,
        "天魁": RING.index("丑子亥亥丑子丑午卯卯"[stem]),
        "天钺": RING.index("未申酉酉未申未寅巳巳"[stem]),
        "火星": RING.index("寅卯丑酉"[group]) + hour,
        "铃星": RING.index("戌戌卯戌"[group]) + hour,
        "地空": 9 - hour, "地劫": 9 + hour,
        "禄存": lu, "擎羊": lu + 1, "陀罗": lu - 1,
        "天马": RING.index("寅亥申巳"[group]),
    }
    return major, {name: index % 12 for name, index in minor.items()}


def overlay(pair: str) -> dict:
    index = RING.index(pair[1])
    return {
        "ganzhi": pair,
        "palace_names": [NAMES[(i - index) % 12] for i in range(12)],
        "transformations": transformations(pair[0]),
    }


def ziwei(m: Moment, args: dict) -> dict:
    lunar = m.details["effective_lunar"]
    _, month, day = map(int, lunar["date"].split("-"))
    split = m.local.hour == 23 and m.details["day_boundary"] == "split"
    month = (month - 1 + int(lunar["leap"] and day > 15 and not split)) % 12
    if split:
        # Keep the original month for palaces and use the next lunar day for stars.
        day = int(lunar_date(m.day + timedelta(days=1))["date"][-2:])
    hour = BRANCHES.index(m.pillars["hour"][1])
    soul, body = (month - hour) % 12, (month + hour) % 12
    year = m.pillars["year"]
    stem = STEMS.index(year[0])
    pairs = [STEMS[(2 * stem + 2 + i) % 10] + branch for i, branch in enumerate(RING)]
    stem_group = STEMS.index(pairs[soul][0]) // 2
    branch_group = BRANCHES.index(RING[soul]) % 6 // 2
    number = (4, 2, 6, 5, 3)[(stem_group + branch_group) % 5]
    major, minor = positions(number, day, month, hour, year)
    direction = 1 if (stem % 2 == 0) == (args["gender"] == "男") else -1
    age = args["target_year"] - m.standard.year + 1
    palaces = []
    for i, pair in enumerate(pairs):
        first = number + 10 * (((i - soul) * direction) % 12)
        palaces.append({
            "name": NAMES[(i - soul) % 12],
            "ganzhi": pair,
            "body": i == body,
            "major": [key for key, pos in major.items() if pos == i],
            "minor": [key for key, pos in minor.items() if pos == i],
            "ages": [first, first + 9],
        })
    if age < number:
        childhood = ("命宫", "财帛宫", "疾厄宫", "夫妻宫", "福德宫")[age - 1]
        active = next(p for p in palaces if p["name"] == childhood)
    else:
        active = next(p for p in palaces if p["ages"][0] <= age <= p["ages"][1])
    return {
        "palace_month": month + 1,
        "star_day": day,
        "soul_branch": RING[soul],
        "body_branch": RING[body],
        "bureau": ("水二局", "木三局", "金四局", "土五局", "火六局")[number - 2],
        "transformations": transformations(year[0]),
        "palaces": palaces,
        "nominal_age": age,
        "decade": {"kind": "童限" if age < number else "大限", **overlay(active["ganzhi"])},
        "annual": {"year": args["target_year"], **overlay(CYCLE[(args["target_year"] - 4) % 60])},
    }

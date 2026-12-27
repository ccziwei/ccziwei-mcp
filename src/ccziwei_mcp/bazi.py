"""Four Pillars, their positional relations, decade and annual cycles."""

from itertools import combinations

from lunar_python.util import LunarUtil as LU

from .calendar import BRANCHES, CYCLE, STEMS, Moment, voids

ELEMENTS = "木火土金水"
STAGES = "长生 沐浴 冠带 临官 帝旺 衰 病 死 墓 绝 胎 养".split()
STEM_PATTERNS = {"五合": "甲己 乙庚 丙辛 丁壬 戊癸", "四冲": "甲庚 乙辛 丙壬 丁癸"}
BRANCH_PATTERNS = {
    "六合": "子丑 寅亥 卯戌 辰酉 巳申 午未",
    "六冲": "子午 丑未 寅申 卯酉 辰戌 巳亥",
    "六害": "子未 丑午 寅巳 卯辰 申亥 酉戌",
    "六破": "子酉 卯午 辰丑 未戌 寅亥 巳申",
    "相刑": "子卯 寅巳 巳申 申寅 丑戌 戌未 未丑",
    "自刑": "辰辰 午午 酉酉 亥亥",
    "三刑": "寅巳申 丑戌未",
    "三合": "申子辰 亥卯未 寅午戌 巳酉丑",
    "三会": "寅卯辰 巳午未 申酉戌 亥子丑",
}


def _patterns(groups):
    index = {}
    for kind, text in groups.items():
        for group in text.split():
            index.setdefault(tuple(sorted(group)), []).append(kind)
    return index


PATTERNS = (_patterns(STEM_PATTERNS), _patterns(BRANCH_PATTERNS))


def relations(pairs: dict, include: str | None = None) -> list:
    """Keep source order and repeated branches, including self-punishment."""
    hits = []
    for count in (2, 3):
        for labels in combinations(pairs, count):
            if include and include not in labels:
                continue
            for side, table in enumerate(PATTERNS):
                chars = "".join(pairs[label][side] for label in labels)
                for kind in table.get(tuple(sorted(chars)), ()):
                    hits.append({"kind": kind, "positions": list(labels), "chars": chars})
    return hits


def stage(stem: str, branch: str) -> str:
    index = STEMS.index(stem)
    delta = BRANCHES.index(branch) - BRANCHES.index("亥午寅酉寅酉巳子申卯"[index])
    return STAGES[(-delta if index % 2 else delta) % 12]


def shensha(pairs: dict) -> dict:
    """Search both the birth year and the day. Only yang stems have a blade."""
    targets = {}
    for source in ("year", "day"):
        stem, branch = pairs[source]
        i = STEMS.index(stem)
        j = BRANCHES.index(branch)
        group, season = j % 4, (j + 1) % 12 // 3
        rules = {
            "天乙贵人": "丑未 子申 亥酉 亥酉 丑未 子申 丑未 寅午 卯巳 卯巳".split()[i],
            "禄神": "寅卯巳午巳午申酉亥子"[i],
            "羊刃": "" if i % 2 else "卯午午酉子"[i // 2],
            "文昌贵人": "巳午申酉申酉亥子寅卯"[i],
            "桃花": "酉午卯子"[group],
            "驿马": "寅亥申巳"[group],
            "华盖": "辰丑戌未"[group],
            "将星": "子酉午卯"[group],
            "孤辰": "寅巳申亥"[season],
            "寡宿": "戌丑辰未"[season],
        }
        for label, chars in rules.items():
            targets.setdefault(label, set()).update(chars)
    found = {k: [s for s, chars in targets.items() if gz[1] in chars] for k, gz in pairs.items()}
    if pairs["day"] in "庚辰 庚戌 壬辰 戊戌".split():
        found["day"].append("魁罡")
    if pairs["day"] in "丙子 丁丑 戊寅 辛卯 壬辰 癸巳 丙午 丁未 戊申 辛酉 壬戌 癸亥".split():
        found["day"].append("阴差阳错")
    return found


def column(master: str, pair: str) -> dict:
    stem, branch = pair
    return {
        "ganzhi": pair,
        "elements": LU.WU_XING_GAN[stem] + LU.WU_XING_ZHI[branch],
        "nayin": LU.NAYIN[pair],
        "ten_god": LU.SHI_SHEN[master + stem],
        "hidden": {s: LU.SHI_SHEN[master + s] for s in LU.ZHI_HIDE_GAN[branch]},
        "stage": stage(master, branch),
        "self_stage": stage(stem, branch),
        "void": voids(pair),
    }


def bazi(m: Moment, args: dict) -> dict:
    natal = m.pillars
    master = natal["day"][0]
    stars = shensha(natal)
    columns = {}
    for key, pair in natal.items():
        data = column(master, pair)
        if key == "day":
            data["ten_god"] = "日主"
        data["shensha"] = stars[key]
        data["void_positions"] = [k for k, gz in natal.items() if gz[1] in data["void"]]
        columns[key] = data

    elements = "".join(c["elements"] for c in columns.values())
    roots = [k for k, c in columns.items()
             if any(LU.WU_XING_GAN[s] == LU.WU_XING_GAN[master] for s in c["hidden"])]
    month = columns["month"]
    start = ELEMENTS.index(month["elements"][1])
    seasonal = {e: "旺相死囚休"[(i - start) % 5] for i, e in enumerate(ELEMENTS)}
    source = next(iter(month["hidden"]))
    vaults = dict(zip("辰戌丑未", "水火金木"))
    target = args["target_year"]
    luck = m.season.getEightChar().getYun(int(args["gender"] == "男"), 2)
    cycles = []
    for period in luck.getDaYun(13)[1:]:
        pair = period.getGanZhi()
        first = period.getStartYear()
        cycles.append({
            **column(master, pair),
            "start": first,
            "end": first + 9,
            "age": period.getStartAge(),
            "active": first <= target <= first + 9,
            "relations": relations({**natal, "decade": pair}, "decade"),
        })
        if len(cycles) >= 9 and first + 9 >= target + 10:
            break

    years = []
    for year in range(target, target + 5):
        pair = CYCLE[(year - 4) % 60]
        decade = next((c["ganzhi"] for c in cycles if c["start"] <= year <= c["end"]), None)
        frame = dict(natal)
        if decade:
            frame["decade"] = decade
        years.append({
            **column(master, pair),
            "year": year,
            "decade": decade,
            "relations": relations({**frame, "annual": pair}, "annual"),
        })
    return {
        "day_master": master,
        "columns": columns,
        "relations": relations(natal),
        "elements": {e: elements.count(e) for e in ELEMENTS},
        "roots": roots,
        "vaults": {k: vaults[v[1]] for k, v in natal.items() if v[1] in vaults},
        "month_command": {
            "primary": source,
            "ten_god": month["hidden"][source],
            "visible": [s for s in month["hidden"] if any(natal[k][0] == s for k in ("year", "month", "hour"))],
            "seasonal": seasonal,
        },
        "direction": "顺行" if luck.isForward() else "逆行",
        "luck_start": luck.getStartSolar().toYmdHms().replace(" ", "T"),
        "cycles": cycles,
        "years": years,
    }

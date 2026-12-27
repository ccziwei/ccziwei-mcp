"""Six-line arithmetic. Bit zero always represents the bottom line."""

from lunar_python.util import LunarUtil as LU

from .calendar import BRANCHES, STEMS, InputError, Moment, voids

ORDER = "乾兑离震巽坎艮坤"
BITS = "坤震坎兑艮离巽乾"
ELEMENTS = "木火土金水"
PHASE = dict(zip(ORDER, "金金火木木水土土"))
NAMES = [
    row.split() for row in (
        "乾为天 天泽履 天火同人 天雷无妄 天风姤 天水讼 天山遁 天地否",
        "泽天夬 兑为泽 泽火革 泽雷随 泽风大过 泽水困 泽山咸 泽地萃",
        "火天大有 火泽睽 离为火 火雷噬嗑 火风鼎 火水未济 火山旅 火地晋",
        "雷天大壮 雷泽归妹 雷火丰 震为雷 雷风恒 雷水解 雷山小过 雷地豫",
        "风天小畜 风泽中孚 风火家人 风雷益 巽为风 风水涣 风山渐 风地观",
        "水天需 水泽节 水火既济 水雷屯 水风井 坎为水 水山蹇 水地比",
        "山天大畜 山泽损 山火贲 山雷颐 山风蛊 山水蒙 艮为山 山地剥",
        "地天泰 地泽临 地火明夷 地雷复 地风升 地水师 地山谦 坤为地",
    )
]
BRANCH_LINES = dict(zip(ORDER, (
    "子寅辰午申戌", "巳卯丑亥酉未", "卯丑亥酉未巳", "子寅辰午申戌",
    "丑亥酉未巳卯", "寅辰午申戌子", "辰午申戌子寅", "未巳卯丑亥酉",
)))
KIN = "兄弟 子孙 妻财 官鬼 父母".split()
SPIRITS = "青龙 朱雀 勾陈 腾蛇 白虎 玄武".split()
# From each pure doubled trigram, flip lines 1 through 5 successively,
# restore line 4, then restore the lower trigram.
HOUSES = {
    pure * 9 ^ mask: (BITS[pure], step)
    for pure in range(8)
    for step, mask in enumerate((0, 1, 3, 7, 15, 31, 23, 16))
}


def figure(bits: int) -> dict:
    upper, lower = BITS[bits >> 3], BITS[bits & 7]
    home, step = HOUSES[bits]
    host = (6, 1, 2, 3, 4, 5, 4, 3)[step]
    return {
        "name": NAMES[ORDER.index(upper)][ORDER.index(lower)],
        "upper": upper, "lower": lower,
        "palace": home, "element": PHASE[home],
        "kind": "八纯卦 一世卦 二世卦 三世卦 四世卦 五世卦 游魂卦 归魂卦".split()[step],
        "shi": host, "ying": (host + 2) % 6 + 1,
    }


def distance(first: str, second: str) -> int:
    return (ELEMENTS.index(second) - ELEMENTS.index(first)) % 5


def branches(gua: dict) -> str:
    return BRANCH_LINES[gua["lower"]][:3] + BRANCH_LINES[gua["upper"]][3:]


def liuyao(m: Moment, args: dict) -> dict:
    codes = args["coins"]
    bits = sum((value % 2) << i for i, value in enumerate(codes))
    moving = [pos for pos, value in enumerate(codes, 1) if value in (6, 9)]
    base = figure(bits)
    changed = figure(bits ^ sum(1 << (pos - 1) for pos in moving)) if moving else None
    day = m.pillars["day"]
    start = (0, 0, 1, 1, 2, 3, 4, 4, 5, 5)[STEMS.index(day[0])]
    empty = voids(day)

    def attributes(branch):
        element = LU.WU_XING_ZHI[branch]
        return {"branch": branch, "element": element, "kin": KIN[distance(base["element"], element)]}

    lines = []
    for i, branch in enumerate(branches(base)):
        opposite = BRANCHES[(BRANCHES.index(branch) + 6) % 12]
        tags = [
            name for name, hit in (
                ("世", i + 1 == base["shi"]), ("应", i + 1 == base["ying"]),
                ("旬空", branch in empty), ("月破", opposite == m.pillars["month"][1]),
                ("日冲", opposite == day[1]),
            ) if hit
        ]
        lines.append({
            "position": i + 1, "code": codes[i], "polarity": "阴阳"[codes[i] % 2],
            "spirit": SPIRITS[(start + i) % 6], **attributes(branch), "tags": tags,
            "changed": attributes(branches(changed)[i]) if i + 1 in moving else None,
        })
    present = {line["kin"] for line in lines}
    hidden = []
    for pos, branch in enumerate(BRANCH_LINES[base["palace"]], 1):
        candidate = attributes(branch)
        if candidate["kin"] not in present:
            hidden.append({"position": pos, **candidate})
    return {"base": base, "changed": changed, "moving": moving, "lines": lines,
            "hidden": hidden, "day_void": empty}


def meihua(m: Moment, args: dict) -> dict:
    numbers = args["numbers"]
    hour = BRANCHES.index(m.pillars["hour"][1]) + 1
    if len(numbers) == 3 and args.get("add_hour", False):
        raise InputError("add_hour requires two numbers / 仅两数起卦可加时支")
    seed = numbers[2] if len(numbers) == 3 else sum(numbers) + (hour if args.get("add_hour") else 0)
    line = (seed - 1) % 6 + 1
    top, bottom = (ORDER[(value - 1) % 8] for value in numbers[:2])
    bits = BITS.index(top) * 8 + BITS.index(bottom)
    mutual = figure(((bits >> 1) & 7) | (((bits >> 2) & 7) << 3))
    changed = figure(bits ^ (1 << (line - 1)))
    body, use = ("upper", "lower") if line <= 3 else ("lower", "upper")
    base = figure(bits)
    element = PHASE[base[body]]
    season = LU.WU_XING_ZHI[m.pillars["month"][1]]

    def relative(trigram):
        return "比和 我生 我克 克我 生我".split()[distance(element, PHASE[trigram])]

    return {
        "base": base, "mutual": mutual, "changed": changed, "moving_line": line,
        "body": base[body], "use": base[use], "changed_use": changed[use],
        "body_element": element, "use_element": PHASE[base[use]],
        "body_season": "旺相死囚休"[distance(season, element)],
        "relations": {"use": relative(base[use]), "changed_use": relative(changed[use]),
                      "upper_mutual": relative(mutual["upper"]), "lower_mutual": relative(mutual["lower"])},
    }

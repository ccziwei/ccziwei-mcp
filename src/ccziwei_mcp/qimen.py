"""Rotating hour board with five-day divisions measured from each term."""

from .calendar import BRANCHES, CYCLE, Moment, voids

TERMS = (
    "冬至 小寒 大寒 立春 雨水 惊蛰 春分 清明 谷雨 立夏 小满 芒种 "
    "夏至 小暑 大暑 立秋 处暑 白露 秋分 寒露 霜降 立冬 小雪 大雪"
).split()
# Rows and positions use the Lo Shu number directly, with zero unused.
NAMES = "·坎坤震巽中乾兑艮离"
STARS = "·蓬芮冲辅禽心柱任英"
DOORS = "·休死伤杜·开惊生景"
RING = (1, 8, 3, 4, 9, 2, 7, 6)
STEMS = "戊己庚辛壬癸丁丙乙"


def outer(number: int) -> int:
    return 2 if number == 5 else number


def rotate(origin: int, destination: int) -> dict:
    """Map a destination back to the position read on a stationary plate."""
    shift = RING.index(outer(origin)) - RING.index(outer(destination))
    return {5: 5, **{n: RING[(i + shift) % 8] for i, n in enumerate(RING)}}


def qimen(m: Moment, args: dict) -> dict:
    term = TERMS.index(m.term)
    sign = 1 if term < 12 else -1
    division = min(2, m.since.days // 5)
    # Upper yuan sequence starts at winter solstice. The summer half uses
    # complementary numbers. Middle/lower yuan move six places each.
    base = int("123891345456"[term % 12])
    yang_number = (base - 1 + division * 6) % 9 + 1
    ju = yang_number if sign == 1 else 10 - yang_number
    earth = {(ju - 1 + sign * i) % 9 + 1: stem for i, stem in enumerate(STEMS)}
    seats = {stem: n for n, stem in earth.items()}
    hour = m.pillars["hour"]
    block, step = divmod(CYCLE.index(hour), 10)
    hidden = STEMS[block]
    start = seats[hidden]
    star_seat = seats[hidden if hour[0] == "甲" else hour[0]]
    door_seat = (start - 1 + sign * step) % 9 + 1
    heaven = rotate(start, star_seat)
    doors = rotate(start, door_seat)
    gods = "值符 腾蛇 太阴 六合 白虎 玄武 九地 九天".split()
    if sign < 0:
        gods[4:6] = ["勾陈(白虎)", "朱雀(玄武)"]
    anchor = RING.index(outer(star_seat))
    spirits = {RING[(anchor + sign * i) % 8]: god for i, god in enumerate(gods)}
    horse = "寅亥申巳"[BRANCHES.index(hour[1]) % 4]
    compass = dict(zip(BRANCHES, "坎艮艮震巽巽离坤坤兑乾乾"))
    empty = voids(hour)
    empty_seats = {compass[z] for z in empty}
    board = []
    for n in (4, 9, 2, 3, 5, 7, 8, 1, 6):
        origin = heaven[n]
        board.append({
            "number": n, "name": NAMES[n],
            "earth": earth[n], "heaven": earth[origin],
            "earth_guest": earth[5] if n == 2 else None,
            "heaven_guest": earth[5] if origin == 2 else None,
            "star": "天" + STARS[origin],
            "door": DOORS[doors[n]] + "门" if n != 5 else None,
            "god": spirits.get(n),
            "hour_void": NAMES[n] in empty_seats,
            "horse": NAMES[n] == compass[horse],
        })
    return {
        "yuan": "上中下"[division] + "元",
        "dun": "阳遁" if sign > 0 else "阴遁",
        "ju": ju,
        "xun_head": CYCLE[block * 10],
        "hidden_stem": hidden,
        "chief_star": "天" + STARS[start],
        "star_palace": NAMES[outer(star_seat)],
        "star_center": star_seat == 5,
        "chief_door": DOORS[outer(start)] + "门",
        "door_palace": NAMES[outer(door_seat)],
        "door_center": door_seat == 5,
        "day_void": voids(m.pillars["day"]),
        "hour_void": empty,
        "horse": horse,
        "palaces": board,
    }

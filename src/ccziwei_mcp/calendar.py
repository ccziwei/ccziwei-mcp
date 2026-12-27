"""Separate the physical instant, apparent clock and effective day."""

import math
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone
from importlib.resources import files
from zoneinfo import ZoneInfo

from lunar_python import Lunar, Solar

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
CYCLE = tuple(STEMS[i % 10] + BRANCHES[i % 12] for i in range(60))
CST = timezone(timedelta(hours=8))
with files("tzdata.zoneinfo.Asia").joinpath("Shanghai").open("rb") as stream:
    SHANGHAI = ZoneInfo.from_file(stream, key="Asia/Shanghai")


class InputError(ValueError):
    """A public, bilingual error with no raw input attached."""


def lunar_date(day: date) -> dict:
    lunar = Solar.fromYmd(day.year, day.month, day.day).getLunar()
    return {
        "date": f"{lunar.getYear():04}-{abs(lunar.getMonth()):02}-{lunar.getDay():02}",
        "leap": lunar.getMonth() < 0,
    }


def convert_calendar(args: dict) -> dict:
    text = args["date"]
    leap = args.get("leap", False)
    if args.get("calendar", "solar") == "solar":
        if leap:
            raise InputError("leap requires lunar calendar / 仅农历可指定闰月")
        try:
            day = date.fromisoformat(text)
        except ValueError:
            raise InputError("Invalid Gregorian date / 公历日期无效") from None
    else:
        y, m, d = map(int, text.split("-"))
        if not (1950 <= y <= 2050 and 1 <= m <= 12 and 1 <= d <= 30):
            raise InputError("Lunar date out of range / 农历日期越界")
        try:
            solar = Lunar.fromYmd(y, -m if leap else m, d).getSolar()
            day = date(solar.getYear(), solar.getMonth(), solar.getDay())
        except Exception:
            raise InputError("Invalid lunar date or leap month / 农历日期或闰月无效") from None
        if lunar_date(day) != {"date": text, "leap": leap}:
            raise InputError("Lunar date mismatch / 农历日期或闰月不符")
    if not 1951 <= day.year <= 2050:
        raise InputError("Gregorian year must be 1951–2050 / 公历仅支持 1951–2050 年")
    return {"solar": day.isoformat(), "lunar": lunar_date(day)}


def standard_time(wall: datetime, clock: str, fold: int | None) -> datetime:
    if clock == "standard":
        if fold is not None:
            raise InputError("No fold on standard time / 标准时不能指定 fold")
        return wall
    # Only real wall times survive the round trip. On ordinary days both
    # candidates lead to one instant, on fall-back days they can differ.
    instants = []
    for index in (0, 1):
        utc = wall.replace(tzinfo=SHANGHAI, fold=index).astimezone(UTC)
        local = utc.astimezone(SHANGHAI)
        if local.replace(tzinfo=None) == wall and local.fold == index:
            instants.append(utc)
    if not instants:
        raise InputError("Nonexistent civil time / 夏令时跳时，该时刻不存在")
    if len(instants) == 2 and fold is None:
        raise InputError("Repeated time requires fold 0 or 1 / 重复时刻须指定 fold 为 0 或 1")
    if len(instants) == 1 and fold is not None:
        raise InputError("fold is only for repeated times / 仅重复时刻可指定 fold")
    return instants[fold or 0].astimezone(CST).replace(tzinfo=None)


def equation(day: date) -> float:
    angle = math.tau * (day.timetuple().tm_yday - 81) / 364
    return 9.87 * math.sin(2 * angle) - 7.53 * math.cos(angle) - 1.5 * math.sin(angle)


def voids(pair: str) -> list[str]:
    start = CYCLE.index(pair) // 10 * 10
    return [BRANCHES[(start + step) % 12] for step in (10, 11)]


@dataclass(frozen=True)
class Moment:
    standard: datetime
    local: datetime
    day: date
    season: Lunar
    term: str
    since: timedelta
    pillars: dict
    details: dict


def moment(args: dict) -> Moment:
    converted = convert_calendar(args)
    wall = datetime.combine(date.fromisoformat(converted["solar"]), time.fromisoformat(args["time"]))
    basis = args.get("clock", "civil")
    standard = standard_time(wall, basis, args.get("fold"))
    longitude = args.get("longitude")
    offset = 0 if longitude is None else 4 * (longitude - 120)
    eot = 0 if longitude is None else equation(standard.date())
    local = standard + timedelta(minutes=offset + eot)
    rule = args.get("day_boundary", "00:00")
    day = local.date() + timedelta(days=int(local.hour == 23 and rule == "23:00"))
    season = Solar.fromYmdHms(*standard.timetuple()[:6]).getLunar()
    term = season.getPrevJieQi()
    term_time = datetime.fromisoformat(term.getSolar().toYmdHms())
    day_pair = Solar.fromYmd(day.year, day.month, day.day).getLunar().getDayInGanZhi()
    hour = ((local.hour + 1) // 2) % 12
    split = local.hour == 23 and rule == "split"
    hour_stem = ((STEMS.index(day_pair[0]) + int(split)) * 2 + hour) % 10
    pillars = {
        "year": season.getYearInGanZhiExact(),
        "month": season.getMonthInGanZhiExact(),
        "day": day_pair,
        "hour": STEMS[hour_stem] + BRANCHES[hour],
    }
    details = {
        **converted,
        "clock": basis,
        "fold": args.get("fold"),
        "dst_minutes": int((wall - standard).total_seconds() / 60),
        "standard": standard.isoformat(),
        "longitude": longitude,
        "longitude_minutes": round(offset, 6),
        "equation_minutes": round(eot, 6),
        "solar_minutes": round(offset + eot, 6),
        "local": local.isoformat(timespec="seconds"),
        "day_offset": (local.date() - wall.date()).days,
        "day_boundary": rule,
        "effective_date": day.isoformat(),
        "effective_lunar": lunar_date(day),
        "lichun": season.getJieQiTable()["立春"].toYmdHms().replace(" ", "T"),
        "term": term.getName(),
        "term_start": term_time.isoformat(),
    }
    return Moment(standard, local, day, season, term.getName(), standard - term_time, pillars, details)

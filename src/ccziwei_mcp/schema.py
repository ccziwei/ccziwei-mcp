"""Bilingual tool schemas. The input subset is also used for validation."""

import re

from .calendar import InputError


def field(kind, description, **extra):
    return {"type": kind, "description": description, **extra}


def obj(description, properties, **extra):
    return field("object", description, properties=properties,
                 required=list(properties), additionalProperties=False, **extra)


def array(description, item, **extra):
    return field("array", description, items=item, **extra)


def text(description, **extra):
    return field("string", description, **extra)


def integer(description, **extra):
    return field("integer", description, **extra)


def flag(description, **extra):
    return field("boolean", description, **extra)


def nullable(schema):
    return {**schema, "type": [schema["type"], "null"]}


def strings(description):
    return array(description, {"type": "string"})


def mapping(description):
    return field("object", description, additionalProperties={"type": "string"})


DATE = {
    "date": text("Date YYYY-MM-DD / 日期，公历换算后须在 1951–2050 年",
                 pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}$"),
    "calendar": text("Input calendar / 输入历法，solar 公历或 lunar 农历",
                     enum=["solar", "lunar"], default="solar"),
    "leap": flag("Intercalary lunar month / 是否为农历闰月", default=False),
}
CLOCK = {
    **DATE,
    "time": text("Local HH:MM or HH:MM:SS / 当地钟表时间，24 小时制",
                 pattern="^([01][0-9]|2[0-3]):[0-5][0-9](:[0-5][0-9])?$"),
    "clock": text("Shanghai civil or fixed UTC+8 standard / 中国大陆民用时或东八区标准时",
                  enum=["civil", "standard"], default="civil"),
    "fold": integer("Repeated civil hour only, 0 first or 1 second / 重复时刻，0 首次或 1 第二次",
                    enum=[0, 1]),
    "longitude": field("number", "Degrees east for True Solar Time, omit to disable / 东经度数，省略则不校正",
                       minimum=-180, maximum=180),
    "day_boundary": text("Rollover or split (advance hour stem only) / 换日点，split 晚子只进时干",
                         enum=["00:00", "23:00", "split"], default="00:00"),
}
BIRTH = {
    **CLOCK,
    "gender": text("Male 男 or female 女 for decade direction / 排运性别", enum=["男", "女"]),
    "target_year": integer("Annual cycle starting at Li Chun, from birth year / 流年，以立春为界，不早于出生年",
                           minimum=1951, maximum=2050),
}
COINS = array("Six coin totals from bottom to top / 自初爻至上爻的六次投掷总数",
              integer("6 old yin, 7 young yang, 8 young yin, 9 old yang / 6 老阴、7 少阳、8 少阴、9 老阳",
                      enum=[6, 7, 8, 9]), minItems=6, maxItems=6)
NUMBERS = array("Upper, lower, optional moving seed / 上卦数、下卦数，可选第三数定动爻",
                integer("Positive integer / 正整数", minimum=1, maximum=999999), minItems=2, maxItems=3)
LUNAR = obj("Lunar date / 农历", {"date": text("YYYY-MM-DD / 年月日"), "leap": flag("Leap month / 闰月")})
DATES = {"solar": text("Gregorian date / 公历日期"), "lunar": LUNAR}
COMMON = {
    "timing": obj("Calendar and clocks / 历法与时间分项", {
        **DATES, "clock": CLOCK["clock"], "fold": nullable(CLOCK["fold"] | {"enum": [0, 1, None]}),
        "dst_minutes": integer("Minutes removed for DST / 扣除的夏令时分钟"),
        "standard": text("UTC+8 standard instant / 东八区标准时"),
        "longitude": nullable(CLOCK["longitude"]),
        "longitude_minutes": field("number", "Longitude adjustment / 经度校正分钟"),
        "equation_minutes": field("number", "Applied equation of time / 实际加入的均时差分钟"),
        "solar_minutes": field("number", "Total apparent adjustment / 真太阳时校正总分钟"),
        "local": text("Adjusted clock before rollover / 换日前的校正时刻"),
        "day_offset": integer("Local minus input date in days / 校正时刻与输入相差天数"),
        "day_boundary": CLOCK["day_boundary"],
        "effective_date": text("Day used for pillars / 用于日柱的日期"),
        "effective_lunar": LUNAR,
        "lichun": text("Li Chun of the standard year, UTC+8 / 当年立春标准时"),
        "term": text("Current solar term / 当前节气"),
        "term_start": text("Term boundary, UTC+8 / 交节标准时"),
    }),
    "pillars": obj("Four Pillars / 四柱干支", {
        "year": text("Year / 年柱"), "month": text("Month / 月柱"),
        "day": text("Day / 日柱"), "hour": text("Hour / 时柱"),
    }),
}
PAIR = text("Stem and branch / 干支")
CHANGES = mapping("Lu, Quan, Ke and Ji stars / 禄权科忌对应星曜")
ANNUAL = integer("Li Chun year / 流年年份")
OVERLAY = {"ganzhi": PAIR, "palace_names": strings("From Yin / 寅起宫名"), "transformations": CHANGES}
ZIWEI = {
    "palace_month": integer("Lunar month used for palaces / 安宫月序"),
    "star_day": integer("Lunar day used for stars / 安星日数"),
    "soul_branch": text("Life branch / 命宫地支"), "body_branch": text("Body branch / 身宫地支"),
    "bureau": text("Five-element bureau / 五行局"), "transformations": CHANGES,
    "palaces": array("Twelve palaces from Yin / 寅起十二宫", obj("Palace / 宫位", {
        "name": text("Palace name / 宫名"), "ganzhi": PAIR, "body": flag("Body palace / 是否身宫"),
        "major": strings("Principal stars / 主星"), "minor": strings("Auxiliary stars / 辅煞"),
        "ages": array("Inclusive nominal ages / 大限起止虚岁", {"type": "integer"}),
    })),
    "nominal_age": integer("Nominal age / 目标年虚岁"),
    "decade": obj("Active period / 所在运限", {"kind": text("Child or decade / 童限或大限"), **OVERLAY}),
    "annual": obj("Annual palaces / 流年十二宫", {"year": ANNUAL, **OVERLAY}),
}
RELATIONS = array("Positional relations / 逐位干支关系", obj("Match / 组合", {
    "kind": text("Relation / 刑冲合会害破类型"), "positions": strings("Source columns / 来源柱位"),
    "chars": text("Matched characters in source order / 按柱位顺序列出的字"),
}))
GOD = text("Ten God relative to day stem / 相对日干的十神")
COLUMN = {
    "ganzhi": PAIR, "elements": text("Stem and branch phases / 干支五行"),
    "nayin": text("Na Yin / 纳音"), "ten_god": GOD, "hidden": mapping("Hidden stems and Ten Gods / 藏干及十神"),
    "stage": text("Day stem stage / 日主十二长生"), "self_stage": text("Own stem stage / 自坐十二长生"),
    "void": strings("Void branches / 旬空"),
}
BAZI = {
    "day_master": text("Day stem / 日主"),
    "columns": field("object", "Year, month, day and hour / 年月日时柱",
                     required=["year", "month", "day", "hour"],
                     additionalProperties=obj("Natal pillar / 原局单柱", {
                         **COLUMN, "shensha": strings("Markers / 神煞"),
                         "void_positions": strings("Natal positions in this void / 落空柱位"),
                     })),
    "relations": RELATIONS,
    "elements": field("object", "Phase counts / 八字五行计数", additionalProperties={"type": "integer"}),
    "roots": strings("Day element in hidden stems / 日主同五行通根位置"),
    "vaults": mapping("Storage positions and phases / 墓库位置与五行"),
    "month_command": obj("Month branch / 月令", {
        "primary": text("Main hidden stem / 本气"), "ten_god": GOD,
        "visible": strings("Hidden stems exposed outside day / 透出年月时干"),
        "seasonal": mapping("Phases by month / 月令五行旺相休囚死"),
    }),
    "direction": text("Luck direction / 行运方向"),
    "luck_start": text("Cycle onset in UTC+8 / 起运标准时"),
    "cycles": array("Decades / 大运", obj("Luck period / 一步大运", {
        **COLUMN, "start": integer("First year / 起年"), "end": integer("Last year / 止年"),
        "age": integer("Starting age / 起始虚岁"), "active": flag("Contains target / 含目标年"),
        "relations": RELATIONS,
    })),
    "years": array("Five annual cycles / 目标年起五年", obj("Annual pillar / 流年", {
        **COLUMN, "year": ANNUAL, "decade": nullable(PAIR), "relations": RELATIONS,
    })),
}
QIMEN = {
    "yuan": text("Five-day division / 三元"), "dun": text("Direction / 阴阳遁"),
    "ju": integer("Board number / 局数"), "xun_head": text("Hour decade head / 时旬首"),
    "hidden_stem": text("Concealing stem / 旬首所遁六仪"),
    "chief_star": text("Chief star / 值符星"), "star_palace": text("Chief star seat / 值符落宫"),
    "star_center": flag("Chief star routed from center / 值符原落中宫"),
    "chief_door": text("Chief door / 值使门"), "door_palace": text("Chief door seat / 值使落宫"),
    "door_center": flag("Chief door routed from center / 值使原落中宫"),
    "day_void": strings("Day void / 日空"), "hour_void": strings("Hour void / 时空"),
    "horse": text("Travel horse branch / 时驿马地支"),
    "palaces": array("Nine squares / 九宫", obj("Square / 宫位", {
        "number": integer("Lo Shu number / 洛书数"), "name": text("Palace / 宫名"),
        "earth": text("Earth stem / 地盘干"), "heaven": text("Heaven stem / 天盘干"),
        "earth_guest": nullable(text("Hosted earth stem / 地盘寄干")),
        "heaven_guest": nullable(text("Hosted heaven stem / 天盘寄干")),
        "star": text("Star / 九星"), "door": nullable(text("Door / 八门")),
        "god": nullable(text("Spirit / 八神")), "hour_void": flag("Hour void / 时空宫"),
        "horse": flag("Horse palace / 驿马宫"),
    })),
}
FIGURE = obj("Hexagram / 卦", {
    "name": text("Name / 卦名"), "upper": text("Upper / 上卦"), "lower": text("Lower / 下卦"),
    "palace": text("House / 卦宫"), "element": text("House phase / 宫五行"),
    "kind": text("House sequence / 世次"), "shi": integer("Host / 世爻"), "ying": integer("Guest / 应爻"),
})
BRANCH = {"branch": text("Assigned branch / 纳支"), "element": text("Phase / 五行"),
          "kin": text("Kinship to original house / 以本宫定六亲")}
POS = integer("Line from bottom / 自下而上爻位")
LIUYAO = {
    "base": FIGURE, "changed": nullable(FIGURE), "moving": array("Moving lines / 动爻", POS),
    "lines": array("Bottom first / 初爻至上爻", obj("Line / 爻", {
        "position": POS, "code": integer("Coin total / 钱码"), "polarity": text("Yin or yang / 阴阳"),
        "spirit": text("Spirit / 六神"), **BRANCH, "tags": strings("Line markers / 世应空破冲"),
        "changed": nullable(obj("Changed line / 变爻", BRANCH)),
    })),
    "hidden": array("Hidden lines / 伏神", obj("Hidden line / 伏爻", {"position": POS, **BRANCH})),
    "day_void": strings("Day void / 日空"),
}
MEIHUA = {
    "base": FIGURE, "mutual": FIGURE, "changed": FIGURE, "moving_line": POS,
    "body": text("Body / 体卦"), "use": text("Use / 用卦"), "changed_use": text("Changed use / 变用卦"),
    "body_element": text("Body phase / 体五行"), "use_element": text("Use phase / 用五行"),
    "body_season": text("Season of body / 体卦月令旺衰"),
    "relations": mapping("Phase relations to body / 用、变用、上下互与体的生克"),
}


def tool(name, description, inputs, required, outputs):
    return {
        "name": name, "description": description,
        "inputSchema": field("object", description, properties=inputs, required=required, additionalProperties=False),
        "outputSchema": obj(description, outputs),
    }


WHEN = ["date", "time"]
NATAL = WHEN + ["gender", "target_year"]
TOOLS = [
    tool("convert_calendar", "Convert Gregorian and lunar dates / 公农历双向转换", DATE, ["date"], DATES),
    tool("chart_time", "Resolve clocks, solar terms and pillars / 时间校正、节气与四柱", CLOCK, WHEN, COMMON),
    tool("ziwei", "Zi Wei Dou Shu chart / 紫微斗数命盘与运限", BIRTH, NATAL, {**COMMON, **ZIWEI}),
    tool("bazi", "BaZi chart and cycles / 八字排盘与大运流年", BIRTH, NATAL, {**COMMON, **BAZI}),
    tool("qimen", "Qimen Dunjia rotating board / 时家转盘奇门遁甲", CLOCK, WHEN, {**COMMON, **QIMEN}),
    tool("liuyao", "Liuyao from coin totals / 六爻纳支装卦", {**CLOCK, "coins": COINS},
         WHEN + ["coins"], {**COMMON, **LIUYAO}),
    tool("meihua", "Meihua Yishu from numbers / 梅花易数报数起卦",
         {**CLOCK, "numbers": NUMBERS, "add_hour": flag("Add hour with two numbers / 两数时加时支数", default=False)},
         WHEN + ["numbers"], {**COMMON, **MEIHUA}),
]
INPUTS = {t["name"]: t["inputSchema"] for t in TOOLS}


def validate(value, schema, key="arguments"):
    kinds = {"boolean": (bool,), "integer": (int,), "number": (int, float),
             "object": (dict,), "string": (str,), "array": (list,)}
    kind = schema["type"]
    if type(value) not in kinds[kind] or ("enum" in schema and value not in schema["enum"]):
        raise InputError(f"Invalid value or type / 取值或类型无效 ({key})")
    if kind == "object":
        if value.keys() - schema["properties"].keys():
            raise InputError("Unexpected argument / 存在未知参数")
        for name in schema["required"]:
            if name not in value:
                raise InputError(f"Missing argument / 缺少参数 ({name})")
        for name, item in value.items():
            validate(item, schema["properties"][name], name)
    elif kind == "array":
        if not schema["minItems"] <= len(value) <= schema["maxItems"]:
            raise InputError(f"Invalid array length / 数组长度无效 ({key})")
        for item in value:
            validate(item, schema["items"], key)
    elif "pattern" in schema and not re.fullmatch(schema["pattern"], value):
        raise InputError(f"Invalid format / 格式无效 ({key})")
    elif "minimum" in schema and not schema["minimum"] <= value <= schema["maximum"]:
        raise InputError(f"Value out of range / 数值越界 ({key})")

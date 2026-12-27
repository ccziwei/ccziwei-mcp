# 风箱说 ccziwei-mcp｜紫微斗数 MCP 与八字排盘 MCP

[English](README.md) · [免费体验五术排盘](https://ccziwei.com) · [GitHub 仓库](https://github.com/ccziwei/ccziwei-mcp) · [MIT 许可证](LICENSE)

输入明确的日期、时间和起卦数据，在本地生成紫微斗数、四柱八字、奇门遁甲、六爻和梅花易数盘。另有公农历转换与真太阳时工具。返回值只包含计算结果，相同输入可以重复核验，安装后可离线运行。

## 从当前目录安装

使用 Python 3.11 或更新版本。激活独立环境后运行

```sh
python -m pip install .
ccziwei-mcp
```

第二条命令会等待标准输入中的 MCP 消息，输入结束即退出。也可运行 `python -m ccziwei_mcp`。桌面客户端需要能从 PATH 找到已安装的命令，例如可用 `uv tool install .` 安装为用户级工具。安装时需能取得构建工具和下文列出的两个依赖，可使用已有缓存。

待未来正式分发后，可用 `uvx ccziwei-mcp` 直接运行，或用 `pip install ccziwei-mcp` 安装后执行 `ccziwei-mcp`。

## 连接客户端

以下配置适用于已安装的本地命令。如果文件里已有 `mcpServers`，把 `ccziwei` 一项合并进去即可。保存后重启或重新加载客户端。

**Claude Desktop** · `claude_desktop_config.json`

```json
{"mcpServers":{"ccziwei":{"command":"ccziwei-mcp","args":[]}}}
```

**Cursor** · `.cursor/mcp.json`

```json
{"mcpServers":{"ccziwei":{"command":"ccziwei-mcp","args":[]}}}
```

**Windsurf** · `mcp_config.json`

```json
{"mcpServers":{"ccziwei":{"command":"ccziwei-mcp","args":[]}}}
```

将来正式分发后，如果客户端可找到 `uvx`，也可将单个服务的配置改成 `{"command":"uvx","args":["ccziwei-mcp"]}`。

## 试一次闰月转换

每行向标准输入发送一个 UTF-8 JSON 对象。收到初始化回复后，再发通知和调用请求。

```jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"convert_calendar","arguments":{"date":"2023-02-01","calendar":"lunar","leap":true}}}
```

第 2 号请求返回的完整 `result.structuredContent` 为

```json
{"solar":"2023-03-22","lunar":{"date":"2023-02-01","leap":true}}
```

反向换算时给 `convert_calendar` 传入 `{"date":"2023-03-22"}` 即可。发送 `{"jsonrpc":"2.0","id":3,"method":"tools/list"}` 可查看所有工具和双语字段说明。服务支持协商 2025-11-25、2025-06-18、2025-03-26 和 2024-11-05 四个版本。各版本均在 `content[0].text` 返回 JSON 文本，前两个版本另有 `outputSchema` 和 `structuredContent`。排盘参数错误返回 `isError: true` 和中英双语原因，协议错误返回 JSON-RPC 错误。

## 核对五术示例

给 `ziwei` 或 `bazi` 传入以下合成参数。

```json
{"date":"2000-02-29","time":"09:32","gender":"男","target_year":2025}
```

两者的 `pillars` 字段都应返回

```json
{"year":"庚辰","month":"戊寅","day":"丁巳","hour":"乙巳"}
```

以下各行均以 `{"date":"2000-02-29","time":"09:32"}` 为基础，合并表中补充字段即可复算。

| 工具 | 补充字段 | 可核对的结果 |
|---|---|---|
| `chart_time` 真太阳时 | `{"longitude":87.62}` | `timing.local` 为 `2000-02-29T07:09:25` |
| `ziwei` 紫微斗数 | `{"gender":"男","target_year":2025}` | 命宫在酉，水二局，流年乙巳 |
| `bazi` 四柱八字 | `{"gender":"男","target_year":2025}` | 日主丁，首步大运己卯，天干十神食神 |
| `qimen` 奇门遁甲 | `{}` | 阳遁六局，中元，值符天蓬 |
| `liuyao` 六爻 | `{"coins":[6,7,8,9,7,8]}` | 泽水困变水泽节，初爻、四爻动 |
| `meihua` 梅花易数 | `{"numbers":[3,8,2]}` | 本卦火地晋，互卦水山蹇，变卦火水未济 |

## 日期、时钟与交节

- `date` 用 YYYY-MM-DD。`calendar` 默认 `solar` 公历，农历用 `lunar`，闰月另加 `leap:true`。换算后的输入公历年须在 1951 至 2050 年之间。纯日期转换只看输入日期，其余工具均须提供 `time`，格式为 HH:MM 或 HH:MM:SS。
- `clock` 默认 `civil`，按 IANA Asia/Shanghai 还原中国大陆钟表时。夏令时起止日期依次为 1986 年 5 月 4 日至 9 月 14 日、1987 年 4 月 12 日至 9 月 13 日、1988 年 4 月 17 日至 9 月 11 日、1989 年 4 月 16 日至 9 月 17 日、1990 年 4 月 15 日至 9 月 16 日、1991 年 4 月 14 日至 9 月 15 日。
- 起始日 02:00 直接拨到 03:00，跳过的一小时输入会报错。结束日 02:00 拨回 01:00。重复的 01:00 至 01:59 须传 `fold:0` 表示第一次（UTC+9），或 `fold:1` 表示第二次（UTC+8）。其他时间请省略 `fold`。已经换算到固定东八区的时间用 `clock:"standard"`，避免重复减时。其他地区的时刻须先换算为东八区标准时。
- `timing.standard` 是只扣除一次 `dst_minutes` 后的东八区标准时。年柱按立春、月柱按十二节的交节瞬间换柱，交节当秒即生效。节气与起运均以标准时判断。`lichun` 是当年立春时刻，`term_start` 是当前节气的交接时刻。精度依赖 lunar-python，其他历表在临界秒可能有差异。
- 传入 `longitude` 开启真太阳时（True Solar Time）。经度范围为 −180 至 180 度，东正西负。以标准时日期在当年的顺序为 `N`，元旦为 1，令 `B = 2π(N − 81)/364`，单位为弧度。经度差 `longitude_minutes = 4 × (经度 − 120)`，均时差近似值 `equation_minutes ≈ 9.87 sin(2B) − 7.53 cos(B) − 1.5 sin(B)`，两者相加为 `solar_minutes`，单位均为分钟。省略经度时两项均为零。计算用未舍入值，分钟分项展示至六位小数。标准时加总校正得到 `local`，显示至整秒，`day_offset` 是它与输入日期相差的天数。
- 日柱和时支使用校正后的钟表时间。默认 `day_boundary:"00:00"`，晚子时 23:00 至 24:00 前沿用当日日柱和当日推得的时干。选择 `"23:00"` 则晚子时提前换日，时干随次日日干推算。另可选 `"split"`，晚子时日柱留当日、时干取次日推算。早子时 00:00 至 01:00 前始终取当天。`effective_date` 与 `effective_lunar` 跟随日柱，真太阳时跨日也不会移动交节瞬间。
- 紫微的 `palace_month` 与 `star_day` 分别给出实际安宫月序和安星日数。仅在晚子时选择 `"split"` 时，安宫保留原农历月序（含闰月后半月），主星按次日农历日数安置。
- 紫微与八字另须提供 `gender`（男或女，用于定行运方向）和 `target_year`（流年标签，以立春为界，范围从出生标准时年份至 2050）。虚岁按目标年减出生标准时年份加一。派生的流年、大运标签可延伸至 2050 年后，输入范围不变。

## 排盘口径

- **紫微斗数**从寅宫起排，农历月与时支定命身，命宫干支定五行局。闰月初一至十五按原月，十六起顺入下月。十二宫包含十四主星、十四辅煞、身宫标志和大限起止虚岁。`transformations` 按禄权科忌列出星曜，`decade` 与 `annual` 给出目标年所在运限和流年的转宫及四化。首限前列童限。
- **四柱八字**列出藏干十神、纳音、旬空、十二长生与自坐、按柱位区分的刑冲合会害破、通根、墓库和月令五行。三合、三会、三刑须三支齐全。神煞年日同查四支，羊刃只取阳干，魁罡与阴差阳错只查日柱。起运按 lunar-python 第二法，三日折一年，按分钟折算。大运按起止公历年列示，`years` 为目标年起连续五年。
- **奇门遁甲**用时家转盘、按交节后满五日及十日换元的拆补口径，中五寄坤二、天禽随天芮。九宫顺序为洛书 4、9、2、3、5、7、8、1、6，中央宫的门、神留空。
- **六爻**按八宫纳支，初爻至上爻依次输入六个钱码，6 老阴、7 少阳、8 少阴、9 老阳。6 与 9 动，变爻以本宫五行定六亲。静卦的 `changed` 为空，`hidden` 列出本宫纯卦中补缺的伏神。
- **梅花易数**用两数或三数起卦，每个数在 1 至 999999 之间。前两数按乾兑离震巽坎艮坤序除八取余定上下卦，第三数或前两数之和除六取余定动爻。两数时可用 `add_hour:true` 加时支序数，子为 1。余零取八或六。二三四爻取下互，三四五爻取上互。动卦为用，静卦为体。

## 独立复验与依赖

本地安装后，在能找到命令的环境中运行

```sh
python -m unittest discover -s tests -v
```

测试使用合成输入，覆盖十二个调钟点、历法边界、五术结果、全部六爻钱码组合和两个 stdio 入口，只依赖本包和安装时取得的依赖。

运行依赖为单独安装的 `lunar-python==1.4.8`（MIT）与 `tzdata==2026.5`（Apache-2.0）。MCP stdio 使用 Python 标准库实现。

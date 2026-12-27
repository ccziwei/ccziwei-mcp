# ccziwei-mcp | Zi Wei Dou Shu, BaZi & Chinese Metaphysics MCP Server

[简体中文](README_zh.md) · [Try the charts free at ccziwei.com](https://ccziwei.com) · [GitHub Repository](https://github.com/ccziwei/ccziwei-mcp) · [MIT License](LICENSE)

Generate repeatable Chinese metaphysics charts locally from explicit inputs. This Python package combines a Zi Wei Dou Shu MCP tool and a BaZi MCP Server with Qimen Dunjia, Liuyao, Meihua Yishu, calendar conversion and True Solar Time. Results contain calculation data only. Once installed, the server works offline.

## Install from this directory

Use Python 3.11 or later. In an activated environment, run

```sh
python -m pip install .
ccziwei-mcp
```

The second command waits for newline-delimited MCP messages on standard input. Stop it with EOF. `python -m ccziwei_mcp` starts the same server. For a desktop client, make the installed command available on its PATH. For example, `uv tool install .` installs a user-level command. Installation needs the two dependencies below and a build backend, either cached or available to the installer.

After a future release, the intended one-shot invocation is `uvx ccziwei-mcp`. A persistent installation would use `pip install ccziwei-mcp` followed by `ccziwei-mcp`.

## Connect a client

Use the local command after installation. Add the `ccziwei` entry under an existing `mcpServers` if you already have other servers. Restart or reload the client. These examples require the client to find `ccziwei-mcp` on PATH.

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

After distribution, the equivalent server entry for a client with `uvx` on PATH would be `{"command":"uvx","args":["ccziwei-mcp"]}`.

## Try a complete exchange

Send each line as one UTF-8 JSON object to the running server. Wait for the initialization reply before sending the notification and the call.

```jsonl
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"convert_calendar","arguments":{"date":"2023-02-01","calendar":"lunar","leap":true}}}
```

The complete `result.structuredContent` for request 2 is

```json
{"solar":"2023-03-22","lunar":{"date":"2023-02-01","leap":true}}
```

For the inverse, pass `{"date":"2023-03-22"}` to `convert_calendar`. To discover all tools and their bilingual schemas, send `{"jsonrpc":"2.0","id":3,"method":"tools/list"}`. The server negotiates 2025-11-25, 2025-06-18, 2025-03-26 or 2024-11-05. All versions return JSON in `content[0].text`. The two newer versions also supply `outputSchema` and `structuredContent`. Invalid chart inputs return `isError: true` with a bilingual message. Protocol errors use JSON-RPC errors.

## Reproduce a chart

Use the following synthetic arguments for `bazi` or `ziwei`.

```json
{"date":"2000-02-29","time":"09:32","gender":"男","target_year":2025}
```

Both return this `pillars` object.

```json
{"year":"庚辰","month":"戊寅","day":"丁巳","hour":"乙巳"}
```

For independent checks, start with just `{"date":"2000-02-29","time":"09:32"}`. Merge the extra fields in the table.

| Tool | Extra fields | Selected results |
|---|---|---|
| `chart_time` | `{"longitude":87.62}` | `timing.local` = `2000-02-29T07:09:25` |
| `ziwei` | `{"gender":"男","target_year":2025}` | `soul_branch` = 酉, `bureau` = 水二局, `annual.ganzhi` = 乙巳 |
| `bazi` | `{"gender":"男","target_year":2025}` | `day_master` = 丁, `cycles[0].ganzhi` = 己卯, `cycles[0].ten_god` = 食神 |
| `qimen` | `{}` | 阳遁, 中元, `ju` = 6, `chief_star` = 天蓬 |
| `liuyao` | `{"coins":[6,7,8,9,7,8]}` | 泽水困 → 水泽节, `moving` = `[1,4]` |
| `meihua` | `{"numbers":[3,8,2]}` | 火地晋, mutual 水山蹇, changed 火水未济 |

## Time conventions and limits

- `date` uses YYYY-MM-DD. `calendar` defaults to `solar` (Gregorian). Use `lunar` and set `leap:true` only for an intercalary month. The converted Gregorian input must fall within 1951–2050 inclusive. Date conversion uses the supplied day alone. Every timed tool also requires `time` in HH:MM or HH:MM:SS.
- `clock:"civil"` defaults to mainland Chinese civil time using IANA Asia/Shanghai. Summer time ran from May 4 to Sep 14 in 1986, Apr 12 to Sep 13 in 1987, Apr 17 to Sep 11 in 1988, Apr 16 to Sep 17 in 1989, Apr 15 to Sep 16 in 1990 and Apr 14 to Sep 15 in 1991. At 02:00 in spring the clock jumped to 03:00. The missing hour is rejected. At 02:00 in autumn it returned to 01:00. During the repeated 01:00–01:59 hour supply `fold:0` for the first occurrence (UTC+9) or `fold:1` for the second (UTC+8). Omit `fold` elsewhere. Use `clock:"standard"` for inputs already in fixed UTC+8, including converted instants from other zones.
- `timing.standard` is the UTC+8 instant after removing `dst_minutes` once. Year and month pillars, the current term and luck onset use this instant. The year changes at Li Chun, the month at each of the twelve *jie*, inclusive at the computed second. `lichun` and `term_start` are UTC+8. Precision follows lunar-python, so independent ephemerides can differ near a boundary.
- Optional `longitude` is degrees east in [−180, 180], with west negative. It enables True Solar Time. Let `N` be the standard date’s day of year, starting at 1, and `B = 2π(N − 81)/364` in radians. `longitude_minutes = 4 × (longitude − 120)` and `equation_minutes ≈ 9.87 sin(2B) − 7.53 cos(B) − 1.5 sin(B)`. Add their sum `solar_minutes` to standard time. If longitude is omitted both terms are zero. The equation is approximate. Calculations use unrounded corrections, displayed to six decimals. `local` shows the adjusted clock to whole seconds and `day_offset` compares its date with the input.
- The adjusted clock sets the hour branch and effective day. The default `day_boundary:"00:00"` keeps 23:00–23:59 on that day. `"23:00"` advances the day and derives the hour stem from the next day. A third option, `"split"`, keeps the day pillar and derives the late 子 hour stem from the next day. All use 子 at 00:00–00:59 and 23:00–23:59. `effective_date` and `effective_lunar` follow the day pillar. Solar terms remain tied to the physical instant.
- For Zi Wei Dou Shu, `palace_month` and `star_day` show the month and day actually used. In the late 子 hour only, `"split"` retains the original lunar month number even after leap day 15 and uses the next lunar day number to place the principal stars.
- `gender` is 男 or 女 for period direction. `target_year` is a Li Chun year label from the standard birth year through 2050. Nominal age is target year minus standard birth year plus one. Derived year and decade labels can extend beyond 2050 without extending the input range.

## Chart conventions

- **Zi Wei Dou Shu** uses 寅 as the first palace, lunar month and hour for the life and body palaces, and the life stem and branch for the bureau. After day 15 a leap month counts toward the next month. The twelve palaces include 14 principal and 14 auxiliary stars, nominal decade ranges and a body flag. `transformations` maps 禄权科忌 to stars. `decade` and `annual` rotate the palace names and transformations for the specified year. Childhood precedes the first decade.
- **BaZi** includes hidden stems, Ten Gods, Na Yin, voids, twelve stages, positional stem and branch relations, roots, storage branches and month phases. Full groups require all members. `shensha` checks year and day against all four branches. The blade uses yang stems only. 魁罡 and 阴差阳错 apply to the day alone. Luck onset uses lunar-python’s second method (three days per year, minute resolution). Decades use inclusive calendar-year labels. `years` spans five annual pillars from the target.
- **Qimen Dunjia** uses the rotating hour board, a term-based *chaibu* variant with divisions at five and ten elapsed days, center hosted in 坤 and 天禽 traveling with 天芮. `palaces` follows Lo Shu order 4,9,2,3,5,7,8,1,6. Empty center doors and spirits are null.
- **Liuyao** uses the eight houses and assigned branches. Enter six coin totals from bottom to top. 6 and 9 move, 7 and 8 stay. Changed-line kinship uses the original house. `changed` is null for a static cast. `hidden` lists missing kinship positions from the pure house.
- **Meihua Yishu** accepts two or three positive integers up to 999999. The first two select upper and lower trigrams modulo eight in 乾兑离震巽坎艮坤 order. The third or the two-number sum selects a line modulo six. With two numbers `add_hour:true` includes the hour branch number (子 = 1). Zero remainder means eight or six. Mutual trigrams use lines 2–4 and 3–5. The moving trigram is `use`, the other is `body`.

## Verification and dependencies

After local installation, activate the environment containing the command and run

```sh
python -m unittest discover -s tests -v
```

The suite uses synthetic inputs and the installed package. It checks all twelve clock transitions, calendrical boundaries, chart results, every six-line coin combination and both stdio entry points. No separate application or input files are required.

Runtime dependencies are `lunar-python==1.4.8` (MIT) and `tzdata==2026.5` (Apache-2.0), installed separately. The MCP stdio implementation uses the Python standard library.

<!-- mcp-name: io.github.ccziwei/ccziwei-mcp -->

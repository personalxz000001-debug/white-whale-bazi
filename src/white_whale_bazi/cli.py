"""Command-line interface (`ww-bazi`) with East-Asian display-width aligned terminal tables."""

from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from collections.abc import Sequence
from datetime import datetime

from .bazi_chart import (
    BaziChartResult,
    SolarComparisonResult,
    ZiMode,
    calculate_bazi_chart,
    compare_solar_bazi,
)
from .cities_data import CITY_CATALOG, search_cities
from .classical_canon import match_classical_canon
from .liuyao_cast import LiuyaoCastResult, cast_liuyao
from .mcp_server import serve_stdio
from .true_solar_time import format_signed_seconds


def display_width(text: str) -> int:
    """Compute terminal column width accounting for CJK wide characters."""
    width = 0
    for ch in text:
        eaw = unicodedata.east_asian_width(ch)
        width += 2 if eaw in {"W", "F"} else 1
    return width


def pad_cell(text: str, width: int, align: str = "left") -> str:
    """Pad string with spaces to exact East-Asian terminal display width."""
    cur = display_width(text)
    gap = max(0, width - cur)
    if align == "center":
        left = gap // 2
        right = gap - left
        return (" " * left) + text + (" " * right)
    if align == "right":
        return (" " * gap) + text
    return text + (" " * gap)


def render_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    """Render a clean UTF-8 box-drawing table with exact CJK alignment."""
    col_count = len(headers)
    col_widths = [display_width(h) for h in headers]
    for row in rows:
        for idx in range(col_count):
            col_widths[idx] = max(col_widths[idx], display_width(row[idx]))

    top = "┌" + "┬".join("─" * (w + 2) for w in col_widths) + "┐"
    mid = "├" + "┼".join("─" * (w + 2) for w in col_widths) + "┤"
    bot = "└" + "┴".join("─" * (w + 2) for w in col_widths) + "┘"

    lines = [top]
    header_cells = [f" {pad_cell(h, col_widths[i], 'center')} " for i, h in enumerate(headers)]
    lines.append("│" + "│".join(header_cells) + "│")
    lines.append(mid)
    for row in rows:
        cells = [f" {pad_cell(row[i], col_widths[i], 'left' if i == 0 else 'center')} " for i in range(col_count)]
        lines.append("│" + "│".join(cells) + "│")
    lines.append(bot)
    return "\n".join(lines)


def _bar_chart(pct: float, total_blocks: int = 20) -> str:
    filled = max(0, min(total_blocks, int(round(pct / 100.0 * total_blocks))))
    return ("█" * filled) + ("░" * (total_blocks - filled))


def format_chart_report(comp: SolarComparisonResult) -> str:
    """Format full deterministic Bazi chart + Classical Canon report for terminal display."""
    chart: BaziChartResult = comp.calibrated_chart
    st = chart.solar_time
    canon = match_classical_canon(chart)

    out: list[str] = []
    out.append("═" * 78)
    out.append("  白鲸测 · 确定性真太阳时八字与公版古籍排盘内核  (white-whale-bazi v0.2.0)")
    out.append("═" * 78)
    out.append(
        f"  造式：{chart.gender_label}    出生地：{st.city_name}（{st.region} · 经度 {st.longitude:.4f}°, 纬度 {st.latitude:.4f}°）"
    )
    out.append(
        f"  钟表时间：{st.clock_dt.strftime('%Y-%m-%d %H:%M:%S')}    基准子午线：{st.standard_meridian_deg:.1f}° ({st.tz_name})"
    )
    out.append(
        f"  真太阳时：{st.true_solar_dt.strftime('%Y-%m-%d %H:%M:%S')}    总纠偏：{format_signed_seconds(st.total_offset_seconds)} "
        f"[夏令时 {format_signed_seconds(st.dst_offset_seconds)} | 经度 {format_signed_seconds(st.longitude_offset_seconds)} | 均时差 {format_signed_seconds(st.eot_seconds)}]"
    )
    out.append(
        f"  天文节气：太阳视黄经 {chart.sun_longitude_deg:.4f}°  |  上一节：{chart.prev_jie_name} ({chart.prev_jie_local_str})  ->  下一节：{chart.next_jie_name} ({chart.next_jie_local_str})"
    )
    out.append(f"  子时规则：{chart.zi_note}")

    if comp.changed_positions:
        out.append(f"  [!] 历法纠偏警示：{comp.summary}")

    out.append("")
    pillars = chart.pillars
    headers = ["排盘项", "年柱", "月柱", "日柱", "时柱"]
    rows = [
        ["主星", *(p.main_star for p in pillars)],
        ["天干", *(f"{p.stem}({p.stem_element})" for p in pillars)],
        ["地支", *(f"{p.branch}({p.branch_element})" for p in pillars)],
        [
            "藏干",
            *(
                " / ".join(f"{hs.stem}{hs.ten_god}" for hs in p.hidden_stems)
                for p in pillars
            ),
        ],
        ["星运", *(p.day_master_stage for p in pillars)],
        ["自坐", *(p.self_sitting_stage for p in pillars)],
        ["空亡", *(p.xunkong for p in pillars)],
        ["纳音", *(p.nayin for p in pillars)],
        ["神煞", *(("、".join(p.shensha) if p.shensha else "—") for p in pillars)],
    ]
    out.append(render_table(headers, rows))

    out.append("")
    out.append("【五行加权能量与月令初判】")
    for el in ("木", "火", "土", "金", "水"):
        pct = chart.element_percentages[el]
        cnt = chart.element_counts[el]
        out.append(f"  {el}  {_bar_chart(pct)}  {pct:5.1f}%  (显字: {cnt})")
    out.append(f"  定盘初判：{chart.month_command_verdict}")

    out.append("")
    out.append(
        f"【起运与十步大运】（{chart.luck_direction} · 出生后 {chart.qiyun_years}年{chart.qiyun_months}个月{chart.qiyun_days}天 交运 · 公历 {chart.qiyun_date} 起运）"
    )
    lp_part1 = chart.luck_pillars[:5]
    lp_part2 = chart.luck_pillars[5:]
    for chunk in (lp_part1, lp_part2):
        h_row = ["步序"] + [f"第{lp.step}步" for lp in chunk]
        r_gz = ["干支/十神"] + [f"{lp.ganzhi} ({lp.stem_ten_god}/{lp.branch_main_ten_god})" for lp in chunk]
        r_yr = ["公历/岁数"] + [f"{lp.start_year}-{lp.end_year} ({lp.start_age}-{lp.end_age}岁)" for lp in chunk]
        out.append(render_table(h_row, [r_gz, r_yr]))

    out.append("")
    out.append("【公版古籍原典自动检索】")
    out.append(
        f"  1. 《滴天髓·天干体象》[{canon.day_master}{canon.ditiansui.element[1:]} · {canon.ditiansui.archetype_label}]"
    )
    out.append(f"     原文：「{canon.ditiansui.original_verse}」")
    out.append(f"     要义：{canon.ditiansui.structural_essence}")
    out.append(
        f"  2. 《穷通宝鉴·{canon.day_master}日{canon.month_branch}月》[{canon.qiongtong.season_label}]"
    )
    out.append(f"     提纲调候参考字：{'、'.join(canon.qiongtong.climate_gods)}")
    out.append(f"     原文：「{canon.qiongtong.classical_excerpt}」")
    stem_hits = "、".join(canon.present_climate_gods_in_stems) if canon.present_climate_gods_in_stems else "未透出"
    root_hits = "、".join(canon.present_climate_gods_in_roots) if canon.present_climate_gods_in_roots else "未见藏根"
    out.append(f"     原局字面核对：天干透出 [{stem_hits}]  |  地支藏根 [{root_hits}]")

    if canon.dominant_ten_gods:
        out.append("  3. 主导十神现代职能映射：")
        for item in canon.dominant_ten_gods:
            roles_str = " / ".join(item["modern_roles"][:3])
            out.append(f"     - {item['ten_god']}：{item['core_drive']}（适配角色：{roles_str}）")

    out.append("─" * 78)
    out.append("  在线完整版（四脉病药破格深推 · 823项真题校准 · 15页双模PDF）：https://www.baijingce.com/?ch=github")
    out.append("═" * 78)
    return "\n".join(out)


def format_comparison_report(comp: SolarComparisonResult) -> str:
    """Format side-by-side comparison between raw wall-clock pillars and True Solar Time calibrated pillars."""
    st = comp.calibrated_chart.solar_time
    u = comp.uncalibrated_chart
    c = comp.calibrated_chart

    out: list[str] = []
    out.append("═" * 78)
    out.append("  白鲸测 · 平太阳时钟表直排 vs 真太阳时天文校准 干支差异现场对比")
    out.append("═" * 78)
    out.append(f"  输入钟表时间：{st.clock_dt.strftime('%Y-%m-%d %H:%M:%S')}  |  城市：{st.city_name} ({st.longitude:.4f}°, {st.latitude:.4f}°)")
    out.append(f"  [Step 1] 夏令时校准：{format_signed_seconds(st.dst_offset_seconds)}  ({st.dst_note})")
    out.append(f"  [Step 2] 经度平太阳：{format_signed_seconds(st.longitude_offset_seconds)}  (相对 {st.standard_meridian_deg:.1f}° 标准子午线)")
    out.append(f"  [Step 3] 天文均时差：{format_signed_seconds(st.eot_seconds)}  (Meeus 轨道偏心率与黄赤交角修正)")
    out.append(f"  => 最终真太阳时：{st.true_solar_dt.strftime('%Y-%m-%d %H:%M:%S')}  (累计纠偏 {format_signed_seconds(st.total_offset_seconds)})")
    out.append("")

    headers = ["对比维度", "年柱", "月柱", "日柱", "时柱"]
    rows = [
        ["未校准钟表直排 (裸LLM常见)", *(p.ganzhi for p in u.pillars)],
        ["真太阳时校准后 (确定性真值)", *(p.ganzhi for p in c.pillars)],
        [
            "偏差诊断",
            *(
                ("!! 发生翻转 !!" if up.ganzhi != cp.ganzhi else "一致")
                for up, cp in zip(u.pillars, c.pillars, strict=True)
            ),
        ],
    ]
    out.append(render_table(headers, rows))
    out.append("")
    out.append(f"  结论：{comp.summary}")
    out.append("  在线体验完整四脉合参报告：https://www.baijingce.com/?ch=github")
    out.append("═" * 78)
    return "\n".join(out)


def format_liuyao_report(res: LiuyaoCastResult) -> str:
    """Format traditional Jing Fang Najia Liuyao hexagram plate (top line 6 down to bottom line 1)."""
    out: list[str] = []
    out.append("═" * 78)
    out.append("  白鲸测 · 三枚铜钱六爻京房纳甲排盘内核  (公版《周易》经传对照)")
    out.append("═" * 78)
    out.append(f"  占问事项：{res.question}")
    out.append(f"  起课方式：{res.cast_mode}    四象爻值(初->上)：{list(res.raw_lines)}")
    out.append(
        f"  真太阳时：{res.cast_time_str}    四柱：{res.year_ganzhi}年  {res.month_ganzhi}月  {res.day_ganzhi}日  {res.hour_ganzhi}时"
    )
    out.append(f"  日辰旬空：{res.day_xunkong}空    月破：{res.month_clash_branch}破")
    out.append(
        f"  本卦：{res.primary_hexagram.full_name}（{res.primary_hexagram.palace_name}·{res.primary_hexagram.palace_rank}）  |  "
        f"互卦：{res.nuclear_hexagram.full_name}  |  变卦：{res.changed_hexagram.full_name}"
    )
    out.append("")

    headers = ["爻位", "六神", "伏神", "本卦六亲·纳甲", "本卦爻象", "世应/动", "之卦六亲·纳甲"]
    rows: list[list[str]] = []
    for ln in reversed(res.lines):
        fushen_str = f"{ln.fushen.relative}{ln.fushen.ganzhi}" if ln.fushen else "—"
        primary_str = f"{ln.six_relative}{ln.najia_ganzhi}({ln.element})"
        marker_parts = [p for p in (ln.shi_ying, ln.move_marker) if p]
        marker_str = " ".join(marker_parts) if marker_parts else "—"
        changed_str = (
            f"{ln.changed_relative}{ln.changed_ganzhi}({ln.changed_element})"
            if ln.changed_ganzhi is not None
            else "—"
        )
        rows.append(
            [
                ln.label,
                ln.six_beast,
                fushen_str,
                primary_str,
                ln.bar_symbol,
                marker_str,
                changed_str,
            ]
        )
    out.append(render_table(headers, rows))

    out.append("")
    out.append(f"【本卦《周易》原典 · 第{res.primary_hexagram.king_wen_no}卦 {res.primary_hexagram.full_name}】")
    out.append(f"  卦辞：{res.primary_hexagram.judgment_text}")
    out.append(f"  象曰：{res.primary_hexagram.image_text}")
    if res.moving_line_numbers:
        out.append(f"【之卦《周易》原典 · 第{res.changed_hexagram.king_wen_no}卦 {res.changed_hexagram.full_name}】")
        out.append(f"  卦辞：{res.changed_hexagram.judgment_text}")
        out.append(f"  象曰：{res.changed_hexagram.image_text}")
    out.append("─" * 78)
    out.append("  铜钱起课 × 个人八字喜忌实时动态合参（同卦不同解）：https://www.baijingce.com/?ch=github")
    out.append("═" * 78)
    return "\n".join(out)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ww-bazi",
        description="白鲸测 (white-whale-bazi) — 确定性全球真太阳时八字排盘、公版古籍检索、六爻纳甲与 MCP 工具集",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. chart
    p_chart = sub.add_parser("chart", help="计算真太阳时四柱八字全盘与《滴天髓》《穷通宝鉴》原典检索")
    p_chart.add_argument("--date", required=True, help="公历出生日期 YYYY-MM-DD（如 1990-08-15）")
    p_chart.add_argument("--time", required=True, help="出生钟表时间 HH:MM 或 HH:MM:SS（如 14:30）")
    p_chart.add_argument("--city", default="北京", help="出生城市中文或英文名（默认：北京）")
    p_chart.add_argument("--gender", default="male", help="性别：male/female 或 男/女（默认：male）")
    p_chart.add_argument("--zi-mode", choices=["23:00", "00:00"], default="23:00", help="早晚子时换日边界（默认 23:00）")
    p_chart.add_argument("--lon", type=float, default=None, help="自定义经度（东经为正，西经为负）")
    p_chart.add_argument("--lat", type=float, default=None, help="自定义纬度（北纬为正，南纬为负）")
    p_chart.add_argument("--json", action="store_true", help="输出结构化 JSON")

    # 2. compare-solar
    p_cmp = sub.add_parser("compare-solar", help="直观对比「未校准平太阳时钟表直排」与「真太阳时校准后」的四柱差异")
    p_cmp.add_argument("--date", required=True, help="公历出生日期 YYYY-MM-DD（如 1988-07-15）")
    p_cmp.add_argument("--time", required=True, help="出生钟表时间 HH:MM（如 00:30）")
    p_cmp.add_argument("--city", default="乌鲁木齐", help="出生城市（默认：乌鲁木齐）")
    p_cmp.add_argument("--gender", default="female", help="性别：male/female 或 男/女")
    p_cmp.add_argument("--zi-mode", choices=["23:00", "00:00"], default="23:00", help="早晚子时换日边界")
    p_cmp.add_argument("--lon", type=float, default=None, help="自定义经度")
    p_cmp.add_argument("--lat", type=float, default=None, help="自定义纬度")
    p_cmp.add_argument("--json", action="store_true", help="输出结构化 JSON")

    # 3. liuyao
    p_ly = sub.add_parser("liuyao", help="三枚铜钱六爻起课与传统京房纳甲全盘装卦")
    p_ly.add_argument("--question", default="", help="占问事项说明")
    p_ly.add_argument("--lines", default=None, help="指定初爻至上爻 6 个四象数字，逗号分隔（如 7,8,9,7,6,8）")
    p_ly.add_argument("--seed", default=None, help="确定性起课种子字符串（便于复现演示）")
    p_ly.add_argument("--date", default=None, help="起课公历日期 YYYY-MM-DD（默认当前日期）")
    p_ly.add_argument("--time", default=None, help="起课时间 HH:MM（默认当前时间）")
    p_ly.add_argument("--city", default="北京", help="起课城市（默认：北京）")
    p_ly.add_argument("--json", action="store_true", help="输出结构化 JSON")

    # 4. cities
    p_cities = sub.add_parser("cities", help="检索内置离线城市经纬度与时区库")
    p_cities.add_argument("--search", default="", help="按城市名、省份/国家或英文名过滤")
    p_cities.add_argument("--limit", type=int, default=30, help="最多显示条数")

    # 5. mcp
    sub.add_parser("mcp", help="启动标准 Model Context Protocol (stdio) 服务器")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "mcp":
        serve_stdio()
        return 0

    if args.command == "cities":
        matches = search_cities(args.search, limit=args.limit)
        print(f"内置离线城市总库：{len(CITY_CATALOG)} 座城市  |  当前命中：{len(matches)} 条")
        headers = ["城市", "所属地区", "经度", "纬度", "IANA时区", "1986-91大陆夏令时"]
        rows = [
            [
                c.name,
                c.region,
                f"{c.lon:.4f}°",
                f"{c.lat:.4f}°",
                c.tz,
                "自动回拨" if c.prc_dst else "不适用",
            ]
            for c in matches
        ]
        print(render_table(headers, rows))
        return 0

    if args.command == "chart":
        zi_mode: ZiMode = "00:00" if args.zi_mode == "00:00" else "23:00"
        comp = compare_solar_bazi(
            args.date,
            args.time,
            args.city,
            args.gender,
            zi_mode=zi_mode,
            longitude=args.lon,
            latitude=args.lat,
        )
        if args.json:
            canon = match_classical_canon(comp.calibrated_chart)
            payload = {
                "bazi_chart": comp.calibrated_chart.to_dict(),
                "solar_comparison": comp.to_dict(),
                "classical_canon": canon.to_dict(),
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(format_chart_report(comp))
        return 0

    if args.command == "compare-solar":
        zi_mode_cmp: ZiMode = "00:00" if args.zi_mode == "00:00" else "23:00"
        comp = compare_solar_bazi(
            args.date,
            args.time,
            args.city,
            args.gender,
            zi_mode=zi_mode_cmp,
            longitude=args.lon,
            latitude=args.lat,
        )
        if args.json:
            print(json.dumps(comp.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(format_comparison_report(comp))
        return 0

    if args.command == "liuyao":
        now = datetime.now()
        c_date = args.date or now.strftime("%Y-%m-%d")
        c_time = args.time or now.strftime("%H:%M")
        parsed_lines: list[int] | None = None
        if args.lines:
            parsed_lines = [int(x.strip()) for x in str(args.lines).split(",") if x.strip()]
        res = cast_liuyao(
            lines=parsed_lines,
            seed=args.seed,
            cast_date=c_date,
            cast_time=c_time,
            city=args.city,
            question=args.question,
        )
        if args.json:
            print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        else:
            print(format_liuyao_report(res))
        return 0

    # Keep calculate_bazi_chart referenced for direct callers
    _ = calculate_bazi_chart
    return 0


if __name__ == "__main__":
    sys.exit(main())

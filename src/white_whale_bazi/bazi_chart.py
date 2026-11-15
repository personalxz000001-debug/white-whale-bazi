"""Deterministic Four Pillars (Bazi) chart calculation engine with minute-level solar terms, hidden stems, Ten Gods, Shensha, and Luck Cycles."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta, timezone
from typing import Any, Literal

from .solar_terms import resolve_solar_term_context
from .true_solar_time import (
    TrueSolarTimeResult,
    calculate_true_solar_time,
    parse_birth_clock,
)

ZiMode = Literal["23:00", "00:00"]

STEMS: tuple[str, ...] = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
BRANCHES: tuple[str, ...] = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")

STEM_ELEMENTS: tuple[str, ...] = ("木", "木", "火", "火", "土", "土", "金", "金", "水", "水")
BRANCH_ELEMENTS: tuple[str, ...] = ("水", "土", "木", "木", "土", "火", "火", "土", "金", "金", "土", "水")
ELEMENTS_ORDER: tuple[str, ...] = ("木", "火", "土", "金", "水")

HIDDEN_STEMS_TABLE: dict[str, tuple[tuple[str, float], ...]] = {
    "子": (("癸", 1.0),),
    "丑": (("己", 0.6), ("癸", 0.25), ("辛", 0.15)),
    "寅": (("甲", 0.6), ("丙", 0.25), ("戊", 0.15)),
    "卯": (("乙", 1.0),),
    "辰": (("戊", 0.6), ("乙", 0.25), ("癸", 0.15)),
    "巳": (("丙", 0.6), ("庚", 0.25), ("戊", 0.15)),
    "午": (("丁", 0.7), ("己", 0.3)),
    "未": (("己", 0.6), ("丁", 0.25), ("乙", 0.15)),
    "申": (("庚", 0.6), ("壬", 0.25), ("戊", 0.15)),
    "酉": (("辛", 1.0),),
    "戌": (("戊", 0.6), ("辛", 0.25), ("丁", 0.15)),
    "亥": (("壬", 0.7), ("甲", 0.3)),
}

NAYIN_PAIRS: tuple[str, ...] = (
    "海中金",
    "炉中火",
    "大林木",
    "路旁土",
    "剑锋金",
    "山头火",
    "涧下水",
    "城头土",
    "白蜡金",
    "杨柳木",
    "泉中水",
    "屋上土",
    "霹雳火",
    "松柏木",
    "长流水",
    "沙中金",
    "山下火",
    "平地木",
    "壁上土",
    "金箔金",
    "覆灯火",
    "天河水",
    "大驿土",
    "钗钏金",
    "桑柘木",
    "大溪水",
    "沙中土",
    "天上火",
    "石榴木",
    "大海水",
)

TWELVE_STAGES: tuple[str, ...] = (
    "长生",
    "沐浴",
    "冠带",
    "临官",
    "帝旺",
    "衰",
    "病",
    "死",
    "墓",
    "绝",
    "胎",
    "养",
)

_CHANGSHENG_START: tuple[int, ...] = (11, 6, 2, 9, 2, 9, 5, 0, 8, 3)

_TIANYI_NOBLE: dict[int, tuple[int, int]] = {
    0: (1, 7),
    4: (1, 7),
    6: (1, 7),
    1: (0, 8),
    5: (0, 8),
    2: (11, 9),
    3: (11, 9),
    8: (3, 5),
    9: (3, 5),
    7: (6, 2),
}
_WENCHANG_MAP: dict[int, int] = {0: 5, 1: 6, 2: 8, 3: 9, 4: 8, 5: 9, 6: 11, 7: 0, 8: 2, 9: 3}
_LU_MAP: dict[int, int] = {0: 2, 1: 3, 2: 5, 3: 6, 4: 5, 5: 6, 6: 8, 7: 9, 8: 11, 9: 0}
_YANGREN_MAP: dict[int, int] = {0: 3, 2: 6, 4: 6, 6: 9, 8: 0}

_SANHE_GROUP_SHENSHA: dict[int, tuple[int, int, int]] = {
    # branch_idx -> (驿马, 桃花, 华盖)
    8: (2, 9, 4),
    0: (2, 9, 4),
    4: (2, 9, 4),
    2: (8, 3, 10),
    6: (8, 3, 10),
    10: (8, 3, 10),
    5: (11, 6, 1),
    9: (11, 6, 1),
    1: (11, 6, 1),
    11: (5, 0, 7),
    3: (5, 0, 7),
    7: (5, 0, 7),
}

_ELEMENT_GENERATES: dict[str, str] = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_ELEMENT_CONTROLS: dict[str, str] = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}


@dataclass(frozen=True, slots=True)
class HiddenStemInfo:
    stem: str
    element: str
    ten_god: str
    weight: float


@dataclass(frozen=True, slots=True)
class PillarDetail:
    position: str  # 年柱 / 月柱 / 日柱 / 时柱
    stem: str
    branch: str
    ganzhi: str
    stem_element: str
    branch_element: str
    main_star: str
    hidden_stems: tuple[HiddenStemInfo, ...]
    nayin: str
    day_master_stage: str  # 星运（日主在此支十二长生）
    self_sitting_stage: str  # 自坐（本柱干对本柱支十二长生）
    xunkong: str
    shensha: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": self.position,
            "ganzhi": self.ganzhi,
            "stem": self.stem,
            "branch": self.branch,
            "stem_element": self.stem_element,
            "branch_element": self.branch_element,
            "main_star": self.main_star,
            "hidden_stems": [
                {
                    "stem": hs.stem,
                    "element": hs.element,
                    "ten_god": hs.ten_god,
                    "weight": hs.weight,
                }
                for hs in self.hidden_stems
            ],
            "nayin": self.nayin,
            "day_master_stage": self.day_master_stage,
            "self_sitting_stage": self.self_sitting_stage,
            "xunkong": self.xunkong,
            "shensha": list(self.shensha),
        }


@dataclass(frozen=True, slots=True)
class LuckPillar:
    step: int
    ganzhi: str
    stem: str
    branch: str
    stem_ten_god: str
    branch_main_ten_god: str
    nayin: str
    day_master_stage: str
    start_age: int
    end_age: int
    start_year: int
    end_year: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "ganzhi": self.ganzhi,
            "stem": self.stem,
            "branch": self.branch,
            "stem_ten_god": self.stem_ten_god,
            "branch_main_ten_god": self.branch_main_ten_god,
            "nayin": self.nayin,
            "day_master_stage": self.day_master_stage,
            "start_age": self.start_age,
            "end_age": self.end_age,
            "start_year": self.start_year,
            "end_year": self.end_year,
        }


@dataclass(frozen=True, slots=True)
class BaziChartResult:
    gender: Literal["male", "female"]
    gender_label: str
    zi_mode: ZiMode
    zi_note: str
    solar_time: TrueSolarTimeResult
    used_true_solar: bool
    year_pillar: PillarDetail
    month_pillar: PillarDetail
    day_pillar: PillarDetail
    hour_pillar: PillarDetail
    day_master: str
    day_master_element: str
    day_master_yin_yang: str
    sun_longitude_deg: float
    prev_jie_name: str
    prev_jie_local_str: str
    next_jie_name: str
    next_jie_local_str: str
    element_percentages: dict[str, float]
    element_counts: dict[str, int]
    month_command_state: str  # 旺 / 相 / 休 / 囚 / 死
    month_command_verdict: str
    luck_direction: str  # 顺排 / 逆排
    qiyun_years: int
    qiyun_months: int
    qiyun_days: int
    qiyun_date: str
    qiyun_solar_year: int
    luck_pillars: tuple[LuckPillar, ...]

    @property
    def pillars(self) -> tuple[PillarDetail, PillarDetail, PillarDetail, PillarDetail]:
        return (self.year_pillar, self.month_pillar, self.day_pillar, self.hour_pillar)

    @property
    def four_pillars_str(self) -> str:
        return f"{self.year_pillar.ganzhi} {self.month_pillar.ganzhi} {self.day_pillar.ganzhi} {self.hour_pillar.ganzhi}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "gender": self.gender,
            "gender_label": self.gender_label,
            "zi_mode": self.zi_mode,
            "zi_note": self.zi_note,
            "used_true_solar": self.used_true_solar,
            "four_pillars": self.four_pillars_str,
            "day_master": self.day_master,
            "day_master_element": self.day_master_element,
            "day_master_yin_yang": self.day_master_yin_yang,
            "solar_time": self.solar_time.to_dict(),
            "astronomy": {
                "sun_apparent_longitude_deg": self.sun_longitude_deg,
                "prev_jie": {"name": self.prev_jie_name, "beijing_time": self.prev_jie_local_str},
                "next_jie": {"name": self.next_jie_name, "beijing_time": self.next_jie_local_str},
            },
            "pillars": {
                "year": self.year_pillar.to_dict(),
                "month": self.month_pillar.to_dict(),
                "day": self.day_pillar.to_dict(),
                "hour": self.hour_pillar.to_dict(),
            },
            "five_elements": {
                "percentages": self.element_percentages,
                "surface_counts": self.element_counts,
                "month_command_state": self.month_command_state,
                "month_command_verdict": self.month_command_verdict,
            },
            "luck_cycle": {
                "direction": self.luck_direction,
                "qiyun_offset": f"{self.qiyun_years}年{self.qiyun_months}个月{self.qiyun_days}天",
                "qiyun_date": self.qiyun_date,
                "qiyun_solar_year": self.qiyun_solar_year,
                "ten_steps": [lp.to_dict() for lp in self.luck_pillars],
            },
        }


@dataclass(frozen=True, slots=True)
class SolarComparisonResult:
    """Side-by-side comparison between uncalibrated wall-clock pillars and True Solar Time pillars."""

    uncalibrated_chart: BaziChartResult
    calibrated_chart: BaziChartResult
    changed_positions: tuple[str, ...]
    day_master_changed: bool
    summary: str

    def to_dict(self) -> dict[str, Any]:
        diffs: list[dict[str, str]] = []
        for u_p, c_p in zip(
            self.uncalibrated_chart.pillars,
            self.calibrated_chart.pillars,
            strict=True,
        ):
            diffs.append(
                {
                    "position": c_p.position,
                    "uncalibrated_ganzhi": u_p.ganzhi,
                    "calibrated_ganzhi": c_p.ganzhi,
                    "status": "已纠偏翻转" if u_p.ganzhi != c_p.ganzhi else "一致",
                }
            )
        return {
            "has_difference": len(self.changed_positions) > 0,
            "changed_positions": list(self.changed_positions),
            "day_master_changed": self.day_master_changed,
            "uncalibrated_four_pillars": self.uncalibrated_chart.four_pillars_str,
            "calibrated_four_pillars": self.calibrated_chart.four_pillars_str,
            "pillar_diffs": diffs,
            "summary": self.summary,
            "solar_time": self.calibrated_chart.solar_time.to_dict(),
        }


def normalize_gender(gender: str) -> Literal["male", "female"]:
    cleaned = gender.strip().lower()
    if cleaned in {"male", "m", "男", "乾", "乾造", "1"}:
        return "male"
    if cleaned in {"female", "f", "女", "坤", "坤造", "0"}:
        return "female"
    raise ValueError(f"无法识别性别参数 '{gender}'，请传入 'male'/'female' 或 '男'/'女'。")


def sexagenary_index(stem_idx: int, branch_idx: int) -> int:
    """Compute 0..59 Jiazi index from stem (0..9) and branch (0..11) indices."""
    # Solve x === stem_idx (mod 10) and x === branch_idx (mod 12)
    return (stem_idx * 6 - branch_idx * 5) % 60


def ganzhi_from_index(idx: int) -> tuple[int, int, str]:
    m = idx % 60
    s = m % 10
    b = m % 12
    return s, b, STEMS[s] + BRANCHES[b]


def ten_god_between(day_stem_idx: int, target_stem_idx: int) -> str:
    """Determine Ten God relationship of target_stem relative to day_stem."""
    dm_elem = STEM_ELEMENTS[day_stem_idx]
    tg_elem = STEM_ELEMENTS[target_stem_idx]
    same_polarity = (day_stem_idx % 2) == (target_stem_idx % 2)

    if dm_elem == tg_elem:
        return "比肩" if same_polarity else "劫财"
    if _ELEMENT_GENERATES[dm_elem] == tg_elem:
        return "食神" if same_polarity else "伤官"
    if _ELEMENT_CONTROLS[dm_elem] == tg_elem:
        return "偏财" if same_polarity else "正财"
    if _ELEMENT_CONTROLS[tg_elem] == dm_elem:
        return "七杀" if same_polarity else "正官"
    return "偏印" if same_polarity else "正印"


def twelve_stage_of(stem_idx: int, branch_idx: int) -> str:
    start_b = _CHANGSHENG_START[stem_idx]
    if stem_idx % 2 == 0:
        offset = (branch_idx - start_b) % 12
    else:
        offset = (start_b - branch_idx) % 12
    return TWELVE_STAGES[offset]


def xunkong_of(stem_idx: int, branch_idx: int) -> str:
    empty_first = (branch_idx - stem_idx + 10) % 12
    empty_second = (empty_first + 1) % 12
    return BRANCHES[empty_first] + BRANCHES[empty_second]


def nayin_of(stem_idx: int, branch_idx: int) -> str:
    gz_idx = sexagenary_index(stem_idx, branch_idx)
    return NAYIN_PAIRS[gz_idx // 2]


def _collect_pillar_shensha(
    pillar_idx: int,
    target_branch: int,
    year_stem: int,
    year_branch: int,
    day_stem: int,
    day_branch: int,
) -> tuple[str, ...]:
    found: list[str] = []

    if target_branch in _TIANYI_NOBLE[day_stem] or target_branch in _TIANYI_NOBLE[year_stem]:
        found.append("天乙贵人")

    if _LU_MAP[day_stem] == target_branch:
        found.append("禄神")

    if day_stem in _YANGREN_MAP and _YANGREN_MAP[day_stem] == target_branch:
        found.append("羊刃")

    if _WENCHANG_MAP[day_stem] == target_branch or _WENCHANG_MAP[year_stem] == target_branch:
        found.append("文昌")

    # Sanhe-based Shensha: Year branch checks Month/Day/Hour; Day branch checks Year/Month/Hour
    check_sources: list[int] = []
    if pillar_idx != 0:
        check_sources.append(year_branch)
    if pillar_idx != 2:
        check_sources.append(day_branch)

    yima_hit = False
    taohua_hit = False
    huagai_hit = False
    for src_b in check_sources:
        yima_b, taohua_b, huagai_b = _SANHE_GROUP_SHENSHA[src_b]
        if target_branch == yima_b:
            yima_hit = True
        if target_branch == taohua_b:
            taohua_hit = True
        if target_branch == huagai_b:
            huagai_hit = True

    if yima_hit:
        found.append("驿马")
    if taohua_hit:
        found.append("桃花")
    if huagai_hit:
        found.append("华盖")

    return tuple(found)


def _compute_element_distribution(
    stems: tuple[int, int, int, int],
    branches: tuple[int, int, int, int],
) -> tuple[dict[str, float], dict[str, int]]:
    # Surface character counts (8 characters)
    counts: dict[str, int] = {el: 0 for el in ELEMENTS_ORDER}
    for s in stems:
        counts[STEM_ELEMENTS[s]] += 1
    for b in branches:
        counts[BRANCH_ELEMENTS[b]] += 1

    # Structural energy weights (Month branch carries seasonal command weight 2.6x)
    stem_weights = (1.0, 1.15, 1.0, 1.0)
    branch_weights = (1.0, 2.6, 1.25, 1.0)
    scores: dict[str, float] = {el: 0.0 for el in ELEMENTS_ORDER}

    for s, w in zip(stems, stem_weights, strict=True):
        scores[STEM_ELEMENTS[s]] += w

    for b, bw in zip(branches, branch_weights, strict=True):
        b_char = BRANCHES[b]
        for hs_char, ratio in HIDDEN_STEMS_TABLE[b_char]:
            hs_idx = STEMS.index(hs_char)
            scores[STEM_ELEMENTS[hs_idx]] += bw * ratio

    total = sum(scores.values())
    percentages = {el: round(scores[el] / total * 100.0, 1) for el in ELEMENTS_ORDER}
    # Ensure exact 100.0% sum after rounding
    drift = round(100.0 - sum(percentages.values()), 1)
    if drift != 0.0:
        dominant = max(ELEMENTS_ORDER, key=lambda k: scores[k])
        percentages[dominant] = round(percentages[dominant] + drift, 1)

    return percentages, counts


def _evaluate_month_command(
    day_stem: int,
    month_branch: int,
    element_percentages: dict[str, float],
) -> tuple[str, str]:
    dm_elem = STEM_ELEMENTS[day_stem]
    mb_elem = BRANCH_ELEMENTS[month_branch]

    if mb_elem == dm_elem:
        state = "旺"
    elif _ELEMENT_GENERATES[mb_elem] == dm_elem:
        state = "相"
    elif _ELEMENT_GENERATES[dm_elem] == mb_elem:
        state = "休"
    elif _ELEMENT_CONTROLS[dm_elem] == mb_elem:
        state = "囚"
    else:
        state = "死"

    # Resource + Companion support percentage
    resource_elem = next(k for k, v in _ELEMENT_GENERATES.items() if v == dm_elem)
    support_pct = round(element_percentages[dm_elem] + element_percentages[resource_elem], 1)
    mb_char = BRANCHES[month_branch]

    if state in {"旺", "相"}:
        if support_pct >= 48.0:
            verdict = f"日主{STEMS[day_stem]}{dm_elem}生于{mb_char}月处「{state}」地得令，印比能量合计 {support_pct}%，原局底盘偏旺，宜顺势泄秀或财官约身。"
        else:
            verdict = f"日主{STEMS[day_stem]}{dm_elem}生于{mb_char}月处「{state}」地得令，但全局克泄耗分流明显（印比 {support_pct}%），属得令中和偏活之象。"
    else:
        if support_pct >= 46.0:
            verdict = f"日主{STEMS[day_stem]}{dm_elem}生于{mb_char}月处「{state}」地失令，但干支印比通根得助（合计 {support_pct}%），属失令有根、身气可任。"
        else:
            verdict = f"日主{STEMS[day_stem]}{dm_elem}生于{mb_char}月处「{state}」地失令，且全局印比仅占 {support_pct}%，原局偏弱，首重印比生扶或顺其强势气机。"

    return state, verdict


def calculate_bazi_chart(
    birth_date: str | date,
    birth_time: str | time,
    city: str | None = "北京",
    gender: str = "male",
    *,
    zi_mode: ZiMode = "23:00",
    longitude: float | None = None,
    latitude: float | None = None,
    tz_name: str | None = None,
    utc_offset_hours: float | None = None,
    auto_dst: bool = True,
    use_true_solar: bool = True,
) -> BaziChartResult:
    """Calculate a complete deterministic Bazi (Four Pillars) chart."""
    if zi_mode not in {"23:00", "00:00"}:
        raise ValueError("zi_mode 仅支持 '23:00'（子初换日）或 '00:00'（零点换日/区分早晚子时）。")

    norm_gender = normalize_gender(gender)
    gender_label = "乾造（男）" if norm_gender == "male" else "坤造（女）"

    solar_res = calculate_true_solar_time(
        birth_date,
        birth_time,
        city,
        longitude=longitude,
        latitude=latitude,
        tz_name=tz_name,
        utc_offset_hours=utc_offset_hours,
        auto_dst=auto_dst,
    )

    if use_true_solar:
        effective_local_dt = solar_res.true_solar_dt
        effective_utc_dt = solar_res.utc_dt
    else:
        raw_clock = parse_birth_clock(birth_date, birth_time)
        effective_local_dt = raw_clock
        std_hours = solar_res.standard_meridian_deg / 15.0
        effective_utc_dt = (raw_clock - timedelta(hours=std_hours)).replace(tzinfo=timezone.utc)

    # 1. Year & Month Pillars from astronomical solar longitude at birth UTC instant
    term_ctx = resolve_solar_term_context(effective_utc_dt)
    year_gz_idx = (term_ctx.bazi_solar_year - 4) % 60
    year_stem, year_branch, _ = ganzhi_from_index(year_gz_idx)

    yin_month_stem = ((year_stem % 5) * 2 + 2) % 10
    month_stem = (yin_month_stem + term_ctx.yin_month_offset) % 10
    month_branch = (2 + term_ctx.yin_month_offset) % 12

    # 2. Day & Hour Pillars from True Solar Time + Zi-hour boundary rule
    zi_note = "非子时出生（早晚子时规则无分歧）"
    day_calc_date = effective_local_dt.date()
    hour_val = effective_local_dt.hour

    if hour_val == 23:
        hour_branch = 0
        if zi_mode == "23:00":
            day_calc_date = day_calc_date + timedelta(days=1)
            day_gz_idx = (day_calc_date.toordinal() + 14) % 60
            day_stem, day_branch, _ = ganzhi_from_index(day_gz_idx)
            hour_stem = ((day_stem % 5) * 2) % 10
            zi_note = "23:00 交子换日模式：23:00–23:59 日柱已进位次日，按次日日干五鼠遁起子时"
        else:
            day_gz_idx = (day_calc_date.toordinal() + 14) % 60
            day_stem, day_branch, _ = ganzhi_from_index(day_gz_idx)
            next_day_stem = (day_stem + 1) % 10
            hour_stem = ((next_day_stem % 5) * 2) % 10
            zi_note = "00:00 零点换日（晚子时）模式：23:00–23:59 日柱守当日不变，时柱按夜子气接次日天干"
    else:
        hour_branch = 0 if hour_val == 0 else (hour_val + 1) // 2
        day_gz_idx = (day_calc_date.toordinal() + 14) % 60
        day_stem, day_branch, _ = ganzhi_from_index(day_gz_idx)
        hour_stem = ((day_stem % 5) * 2 + hour_branch) % 10
        if hour_val == 0:
            zi_note = "早子时（00:00–00:59）：两派日柱与时柱完全一致"

    stems = (year_stem, month_stem, day_stem, hour_stem)
    branches = (year_branch, month_branch, day_branch, hour_branch)
    positions = ("年柱", "月柱", "日柱", "时柱")

    pillar_objs: list[PillarDetail] = []
    for idx, (pos, s_idx, b_idx) in enumerate(zip(positions, stems, branches, strict=True)):
        s_char = STEMS[s_idx]
        b_char = BRANCHES[b_idx]
        if idx == 2:
            main_star = "元男" if norm_gender == "male" else "元女"
        else:
            main_star = ten_god_between(day_stem, s_idx)

        hidden_list: list[HiddenStemInfo] = []
        for hs_char, ratio in HIDDEN_STEMS_TABLE[b_char]:
            hs_idx = STEMS.index(hs_char)
            hidden_list.append(
                HiddenStemInfo(
                    stem=hs_char,
                    element=STEM_ELEMENTS[hs_idx],
                    ten_god=ten_god_between(day_stem, hs_idx),
                    weight=ratio,
                )
            )

        pillar_objs.append(
            PillarDetail(
                position=pos,
                stem=s_char,
                branch=b_char,
                ganzhi=s_char + b_char,
                stem_element=STEM_ELEMENTS[s_idx],
                branch_element=BRANCH_ELEMENTS[b_idx],
                main_star=main_star,
                hidden_stems=tuple(hidden_list),
                nayin=nayin_of(s_idx, b_idx),
                day_master_stage=twelve_stage_of(day_stem, b_idx),
                self_sitting_stage=twelve_stage_of(s_idx, b_idx),
                xunkong=xunkong_of(s_idx, b_idx),
                shensha=_collect_pillar_shensha(idx, b_idx, year_stem, year_branch, day_stem, day_branch),
            )
        )

    elem_pcts, elem_counts = _compute_element_distribution(stems, branches)
    cmd_state, cmd_verdict = _evaluate_month_command(day_stem, month_branch, elem_pcts)

    # 3. Qiyun & 10-step Luck Pillars
    is_yang_year = (year_stem % 2) == 0
    is_forward = (is_yang_year and norm_gender == "male") or ((not is_yang_year) and norm_gender == "female")
    luck_direction = "顺排" if is_forward else "逆排"

    if is_forward:
        jie_diff_sec = max(0.0, (term_ctx.next_jie.utc_dt - effective_utc_dt).total_seconds())
    else:
        jie_diff_sec = max(0.0, (effective_utc_dt - term_ctx.prev_jie.utc_dt).total_seconds())

    # Traditional rule: 3 days (259,200 s) = 1 year (12 months = 360 nominal days -> 365.2425 solar days)
    total_qiyun_months_float = jie_diff_sec / 21600.0  # 1 day (86400s) = 4 months -> 21600s = 1 month
    qiyun_years = int(total_qiyun_months_float // 12)
    rem_months_float = total_qiyun_months_float - qiyun_years * 12
    qiyun_months = int(rem_months_float)
    qiyun_days = int(round((rem_months_float - qiyun_months) * 30.0))
    if qiyun_days >= 30:
        qiyun_days -= 30
        qiyun_months += 1
    if qiyun_months >= 12:
        qiyun_months -= 12
        qiyun_years += 1

    qiyun_real_days = (jie_diff_sec / 259200.0) * 365.2425
    qiyun_dt = effective_local_dt + timedelta(days=qiyun_real_days)
    qiyun_solar_year = qiyun_dt.year
    start_nominal_age = max(1, qiyun_solar_year - effective_local_dt.year)

    month_gz_idx = sexagenary_index(month_stem, month_branch)
    step_sign = 1 if is_forward else -1
    luck_list: list[LuckPillar] = []
    for step in range(1, 11):
        lp_idx = (month_gz_idx + step_sign * step) % 60
        lp_s, lp_b, lp_gz = ganzhi_from_index(lp_idx)
        main_hidden_stem_char = HIDDEN_STEMS_TABLE[BRANCHES[lp_b]][0][0]
        main_hidden_idx = STEMS.index(main_hidden_stem_char)
        s_year = qiyun_solar_year + (step - 1) * 10
        s_age = start_nominal_age + (step - 1) * 10
        luck_list.append(
            LuckPillar(
                step=step,
                ganzhi=lp_gz,
                stem=STEMS[lp_s],
                branch=BRANCHES[lp_b],
                stem_ten_god=ten_god_between(day_stem, lp_s),
                branch_main_ten_god=ten_god_between(day_stem, main_hidden_idx),
                nayin=nayin_of(lp_s, lp_b),
                day_master_stage=twelve_stage_of(day_stem, lp_b),
                start_age=s_age,
                end_age=s_age + 9,
                start_year=s_year,
                end_year=s_year + 9,
            )
        )

    cst_tz = timedelta(hours=8)
    prev_jie_bj = (term_ctx.prev_jie.utc_dt + cst_tz).strftime("%Y-%m-%d %H:%M")
    next_jie_bj = (term_ctx.next_jie.utc_dt + cst_tz).strftime("%Y-%m-%d %H:%M")

    return BaziChartResult(
        gender=norm_gender,
        gender_label=gender_label,
        zi_mode=zi_mode,
        zi_note=zi_note,
        solar_time=solar_res,
        used_true_solar=use_true_solar,
        year_pillar=pillar_objs[0],
        month_pillar=pillar_objs[1],
        day_pillar=pillar_objs[2],
        hour_pillar=pillar_objs[3],
        day_master=STEMS[day_stem],
        day_master_element=STEM_ELEMENTS[day_stem],
        day_master_yin_yang="阳" if day_stem % 2 == 0 else "阴",
        sun_longitude_deg=term_ctx.sun_longitude_deg,
        prev_jie_name=term_ctx.prev_jie.name,
        prev_jie_local_str=prev_jie_bj,
        next_jie_name=term_ctx.next_jie.name,
        next_jie_local_str=next_jie_bj,
        element_percentages=elem_pcts,
        element_counts=elem_counts,
        month_command_state=cmd_state,
        month_command_verdict=cmd_verdict,
        luck_direction=luck_direction,
        qiyun_years=qiyun_years,
        qiyun_months=qiyun_months,
        qiyun_days=qiyun_days,
        qiyun_date=qiyun_dt.strftime("%Y-%m-%d"),
        qiyun_solar_year=qiyun_solar_year,
        luck_pillars=tuple(luck_list),
    )


def compare_solar_bazi(
    birth_date: str | date,
    birth_time: str | time,
    city: str | None = "北京",
    gender: str = "male",
    *,
    zi_mode: ZiMode = "23:00",
    longitude: float | None = None,
    latitude: float | None = None,
    tz_name: str | None = None,
    utc_offset_hours: float | None = None,
    auto_dst: bool = True,
) -> SolarComparisonResult:
    """Compare raw wall-clock Bazi (common LLM hallucination failure mode) vs True Solar Time calibrated Bazi."""
    uncalibrated = calculate_bazi_chart(
        birth_date,
        birth_time,
        city,
        gender,
        zi_mode=zi_mode,
        longitude=longitude,
        latitude=latitude,
        tz_name=tz_name,
        utc_offset_hours=utc_offset_hours,
        auto_dst=auto_dst,
        use_true_solar=False,
    )
    calibrated = calculate_bazi_chart(
        birth_date,
        birth_time,
        city,
        gender,
        zi_mode=zi_mode,
        longitude=longitude,
        latitude=latitude,
        tz_name=tz_name,
        utc_offset_hours=utc_offset_hours,
        auto_dst=auto_dst,
        use_true_solar=True,
    )

    changed: list[str] = []
    for u_p, c_p in zip(uncalibrated.pillars, calibrated.pillars, strict=True):
        if u_p.ganzhi != c_p.ganzhi:
            changed.append(c_p.position)

    dm_changed = uncalibrated.day_master != calibrated.day_master
    st = calibrated.solar_time

    if changed:
        dm_alert = (
            f"，甚至连日主都从「{uncalibrated.day_master}{uncalibrated.day_master_element}」变成了「{calibrated.day_master}{calibrated.day_master_element}」"
            if dm_changed
            else ""
        )
        summary = (
            f"检测到 {'/'.join(changed)} 发生实质翻转（钟表直排：{uncalibrated.four_pillars_str} -> 真太阳时校准：{calibrated.four_pillars_str}{dm_alert}）。"
            f"若不校准 {st.city_name} 经度（{st.longitude:.2f}°）与夏令时/均时差，后续一切推理皆建立在错误四柱之上。"
        )
    else:
        summary = (
            f"经 {st.city_name}（{st.longitude:.2f}°）真太阳时校准后，总时差未跨越时辰或节气交界，四柱保持 {calibrated.four_pillars_str} 一致。"
        )

    return SolarComparisonResult(
        uncalibrated_chart=uncalibrated,
        calibrated_chart=calibrated,
        changed_positions=tuple(changed),
        day_master_changed=dm_changed,
        summary=summary,
    )

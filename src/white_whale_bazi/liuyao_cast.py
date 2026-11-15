"""Deterministic Three-Coin Liuyao casting & Jing Fang Najia (京房纳甲) full hexagram engine with all 64 public-domain Zhouyi texts."""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, time
from typing import Any

from .bazi_chart import BRANCH_ELEMENTS, BRANCHES, calculate_bazi_chart

TRIGRAM_BY_BITS: dict[tuple[int, int, int], tuple[str, str, str]] = {
    # (line1, line2, line3) bottom-up -> (trigram_name, nature_symbol, element)
    (1, 1, 1): ("乾", "天", "金"),
    (1, 1, 0): ("兑", "泽", "金"),
    (1, 0, 1): ("离", "火", "火"),
    (1, 0, 0): ("震", "雷", "木"),
    (0, 1, 1): ("巽", "风", "木"),
    (0, 1, 0): ("坎", "水", "水"),
    (0, 0, 1): ("艮", "山", "土"),
    (0, 0, 0): ("坤", "地", "土"),
}

BITS_BY_TRIGRAM: dict[str, tuple[int, int, int]] = {
    val[0]: bits for bits, val in TRIGRAM_BY_BITS.items()
}

NAJIA_INNER: dict[str, tuple[tuple[str, str], tuple[str, str], tuple[str, str]]] = {
    "乾": (("甲", "子"), ("甲", "寅"), ("甲", "辰")),
    "坎": (("戊", "寅"), ("戊", "辰"), ("戊", "午")),
    "艮": (("丙", "辰"), ("丙", "午"), ("丙", "申")),
    "震": (("庚", "子"), ("庚", "寅"), ("庚", "辰")),
    "巽": (("辛", "丑"), ("辛", "亥"), ("辛", "酉")),
    "离": (("己", "卯"), ("己", "丑"), ("己", "亥")),
    "坤": (("乙", "未"), ("乙", "巳"), ("乙", "卯")),
    "兑": (("丁", "巳"), ("丁", "卯"), ("丁", "丑")),
}

NAJIA_OUTER: dict[str, tuple[tuple[str, str], tuple[str, str], tuple[str, str]]] = {
    "乾": (("壬", "午"), ("壬", "申"), ("壬", "戌")),
    "坎": (("戊", "申"), ("戊", "戌"), ("戊", "子")),
    "艮": (("丙", "戌"), ("丙", "子"), ("丙", "寅")),
    "震": (("庚", "午"), ("庚", "申"), ("庚", "戌")),
    "巽": (("辛", "未"), ("辛", "巳"), ("辛", "卯")),
    "离": (("己", "酉"), ("己", "未"), ("己", "巳")),
    "坤": (("癸", "丑"), ("癸", "亥"), ("癸", "酉")),
    "兑": (("丁", "亥"), ("丁", "酉"), ("丁", "未")),
}

SIX_BEASTS: tuple[str, ...] = ("青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武")
_BEAST_START_BY_DAY_STEM: dict[str, int] = {
    "甲": 0,
    "乙": 0,
    "丙": 1,
    "丁": 1,
    "戊": 2,
    "己": 3,
    "庚": 4,
    "辛": 4,
    "壬": 5,
    "癸": 5,
}

_ELEMENT_GENERATES: dict[str, str] = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
_ELEMENT_CONTROLS: dict[str, str] = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
ALL_SIX_RELATIVES: tuple[str, ...] = ("父母", "兄弟", "子孙", "妻财", "官鬼")

_CLASH_BRANCH_MAP: dict[str, str] = {
    "子": "午",
    "午": "子",
    "丑": "未",
    "未": "丑",
    "寅": "申",
    "申": "寅",
    "卯": "酉",
    "酉": "卯",
    "辰": "戌",
    "戌": "辰",
    "巳": "亥",
    "亥": "巳",
}

LINE_LABELS: tuple[str, ...] = ("初爻", "二爻", "三爻", "四爻", "五爻", "上爻")

# Complete 64 Hexagrams keyed by (upper_trigram, lower_trigram) -> (king_wen_no, short_name, full_name, judgment, image)
ZHOUYI_64_CANON: dict[tuple[str, str], tuple[int, str, str, str, str]] = {
    ("乾", "乾"): (1, "乾", "乾为天", "乾：元，亨，利，贞。", "天行健，君子以自强不息。"),
    ("坤", "坤"): (2, "坤", "坤为地", "坤：元，亨，利牝马之贞。君子有攸往，先迷后得主，利。", "地势坤，君子以厚德载物。"),
    ("坎", "震"): (3, "屯", "水雷屯", "屯：元，亨，利，贞。勿用有攸往，利建侯。", "云雷，屯；君子以经纶。"),
    ("艮", "坎"): (4, "蒙", "山水蒙", "蒙：亨。匪我求童蒙，童蒙求我。初筮告，再三渎，渎则不告。利贞。", "山下出泉，蒙；君子以果行育德。"),
    ("坎", "乾"): (5, "需", "水天需", "需：有孚，光亨，贞吉。利涉大川。", "云上于天，需；君子以饮食宴乐。"),
    ("乾", "坎"): (6, "讼", "天水讼", "讼：有孚，窒惕，中吉，终凶。利见大人，不利涉大川。", "天与水违行，讼；君子以作事谋始。"),
    ("坤", "坎"): (7, "师", "地水师", "师：贞，丈人吉，无咎。", "地中有水，师；君子以容民畜众。"),
    ("坎", "坤"): (8, "比", "水地比", "比：吉。原筮元永贞，无咎。不宁方来，后夫凶。", "地上有水，比；先王以建万国，亲诸侯。"),
    ("巽", "乾"): (9, "小畜", "风天小畜", "小畜：亨。密云不雨，自我西郊。", "风行天上，小畜；君子以懿文德。"),
    ("乾", "兑"): (10, "履", "天泽履", "履：履虎尾，不咥人，亨。", "上天下泽，履；君子以辩上下，定民志。"),
    ("坤", "乾"): (11, "泰", "地天泰", "泰：小往大来，吉亨。", "天地交，泰；后以财成天地之道，辅相天地之宜。"),
    ("乾", "坤"): (12, "否", "天地否", "否：否之匪人，不利君子贞，大往小来。", "天地不交，否；君子以俭德辟难，不可荣以禄。"),
    ("乾", "离"): (13, "同人", "天火同人", "同人：同人于野，亨。利涉大川，利君子贞。", "天与火，同人；君子以类族辨物。"),
    ("离", "乾"): (14, "大有", "火天大有", "大有：元亨。", "火在天上，大有；君子以遏恶扬善，顺天休命。"),
    ("坤", "艮"): (15, "谦", "地山谦", "谦：亨，君子有终。", "地中有山，谦；君子以裒多益寡，称物平施。"),
    ("震", "坤"): (16, "豫", "雷地豫", "豫：利建侯行师。", "雷出地奋，豫；先王以作乐崇德。"),
    ("兑", "震"): (17, "随", "泽雷随", "随：元亨利贞，无咎。", "泽中有雷，随；君子以向晦入宴息。"),
    ("艮", "巽"): (18, "蛊", "山风蛊", "蛊：元亨，利涉大川。先甲三日，后甲三日。", "山下有风，蛊；君子以振民育德。"),
    ("坤", "兑"): (19, "临", "地泽临", "临：元，亨，利，贞。至于八月有凶。", "泽上有地，临；君子以教思无穷，容保民无疆。"),
    ("巽", "坤"): (20, "观", "风地观", "观：盥而不荐，有孚颙若。", "风行地上，观；先王以省方观民设教。"),
    ("离", "震"): (21, "噬嗑", "火雷噬嗑", "噬嗑：亨。利用狱。", "雷电噬嗑；先王以明罚敕法。"),
    ("艮", "离"): (22, "贲", "山火贲", "贲：亨。小利有攸往。", "山下有火，贲；君子以明庶政，无敢折狱。"),
    ("艮", "坤"): (23, "剥", "山地剥", "剥：不利有攸往。", "山附于地，剥；上以厚下安宅。"),
    ("坤", "震"): (24, "复", "地雷复", "复：亨。出入无疾，朋来无咎。反复其道，七日来复，利有攸往。", "雷在地中，复；先王以至日闭关。"),
    ("乾", "震"): (25, "无妄", "天雷无妄", "无妄：元，亨，利，贞。其匪正有眚，不利有攸往。", "天下雷行，物与无妄；先王以茂对时育万物。"),
    ("艮", "乾"): (26, "大畜", "山天大畜", "大畜：利贞，不家食吉，利涉大川。", "天在山中，大畜；君子以多识前言往行，以畜其德。"),
    ("艮", "震"): (27, "颐", "山雷颐", "颐：贞吉。观颐，自求口实。", "山下有雷，颐；君子以慎言语，节饮食。"),
    ("兑", "巽"): (28, "大过", "泽风大过", "大过：栋桡，利有攸往，亨。", "泽灭木，大过；君子以独立不惧，遁世无闷。"),
    ("坎", "坎"): (29, "坎", "坎为水", "习坎：有孚，维心亨，行有尚。", "水洊至，习坎；君子以常德行，习教事。"),
    ("离", "离"): (30, "离", "离为火", "离：利贞，亨。畜牝牛，吉。", "明两作，离；大人以继明照于四方。"),
    ("兑", "艮"): (31, "咸", "泽山咸", "咸：亨，利贞，取女吉。", "山上有泽，咸；君子以虚受人。"),
    ("震", "巽"): (32, "恒", "雷风恒", "恒：亨，无咎，利贞，利有攸往。", "雷风，恒；君子以立不易方。"),
    ("乾", "艮"): (33, "遁", "天山遁", "遁：亨，小利贞。", "天下有山，遁；君子以远小人，不恶而严。"),
    ("震", "乾"): (34, "大壮", "雷天大壮", "大壮：利贞。", "雷在天上，大壮；君子以非礼弗履。"),
    ("离", "坤"): (35, "晋", "火地晋", "晋：康侯用锡马蕃庶，昼日三接。", "明出地上，晋；君子以自昭明德。"),
    ("坤", "离"): (36, "明夷", "地火明夷", "明夷：利艰贞。", "明入地中，明夷；君子以莅众，用晦而明。"),
    ("巽", "离"): (37, "家人", "风火家人", "家人：利女贞。", "风自火出，家人；君子以言有物，而行有恒。"),
    ("离", "兑"): (38, "睽", "火泽睽", "睽：小事吉。", "上火下泽，睽；君子以同而异。"),
    ("坎", "艮"): (39, "蹇", "水山蹇", "蹇：利西南，不利东北；利见大人，贞吉。", "山上有水，蹇；君子以反身修德。"),
    ("震", "坎"): (40, "解", "雷水解", "解：利西南，无所往，其来复吉。有攸往，夙吉。", "雷雨作，解；君子以赦过宥罪。"),
    ("艮", "兑"): (41, "损", "山泽损", "损：有孚，元吉，无咎，可贞，利有攸往。", "山下有泽，损；君子以惩忿窒欲。"),
    ("巽", "震"): (42, "益", "风雷益", "益：利有攸往，利涉大川。", "风雷，益；君子以见善则迁，有过则改。"),
    ("兑", "乾"): (43, "夬", "泽天夬", "夬：扬于王庭，孚号，有厉，告自邑，不利即戎，利有攸往。", "泽上于天，夬；君子以施禄及下，居德则忌。"),
    ("乾", "巽"): (44, "姤", "天风姤", "姤：女壮，勿用取女。", "天下有风，姤；后以施命诰四方。"),
    ("兑", "坤"): (45, "萃", "泽地萃", "萃：亨。王假有庙，利见大人，亨，利贞。用大牲吉，利有攸往。", "泽上于地，萃；君子以除戎器，戒不虞。"),
    ("坤", "巽"): (46, "升", "地风升", "升：元亨，用见大人，勿恤，南征吉。", "地中生木，升；君子以顺德，积小以高大。"),
    ("兑", "坎"): (47, "困", "泽水困", "困：亨，贞，大人吉，无咎，有言不信。", "泽无水，困；君子以致命遂志。"),
    ("坎", "巽"): (48, "井", "水风井", "井：改邑不改井，无丧无得，往来井井。", "木上有水，井；君子以劳民劝相。"),
    ("兑", "离"): (49, "革", "泽火革", "革：己日乃孚，元亨利贞，悔亡。", "泽中有火，革；君子以治历明时。"),
    ("离", "巽"): (50, "鼎", "火风鼎", "鼎：元吉，亨。", "木上有火，鼎；君子以正位凝命。"),
    ("震", "震"): (51, "震", "震为雷", "震：亨。震来虩虩，笑言哑哑。震惊百里，不丧匕鬯。", "洊雷，震；君子以恐惧修省。"),
    ("艮", "艮"): (52, "艮", "艮为山", "艮：艮其背，不获其身，行其庭，不见其人，无咎。", "兼山，艮；君子以思不出其位。"),
    ("巽", "艮"): (53, "渐", "风山渐", "渐：女归吉，利贞。", "山上有木，渐；君子以居贤德善俗。"),
    ("震", "兑"): (54, "归妹", "雷泽归妹", "归妹：征凶，无攸利。", "泽上有雷，归妹；君子以永终知敝。"),
    ("震", "离"): (55, "丰", "雷火丰", "丰：亨，王假之，勿忧，宜日中。", "雷电皆至，丰；君子以折狱致刑。"),
    ("离", "艮"): (56, "旅", "火山旅", "旅：小亨，旅贞吉。", "山上有火，旅；君子以明慎用刑，而不留狱。"),
    ("巽", "巽"): (57, "巽", "巽为风", "巽：小亨，利有攸往，利见大人。", "随风，巽；君子以申命行事。"),
    ("兑", "兑"): (58, "兑", "兑为泽", "兑：亨，利贞。", "丽泽，兑；君子以朋友讲习。"),
    ("巽", "坎"): (59, "涣", "风水涣", "涣：亨。王假有庙，利涉大川，利贞。", "风行水上，涣；先王以享于帝立庙。"),
    ("坎", "兑"): (60, "节", "水泽节", "节：亨。苦节不可贞。", "泽上有水，节；君子以制数度，议德行。"),
    ("巽", "兑"): (61, "中孚", "风泽中孚", "中孚：豚鱼吉，利涉大川，利贞。", "泽上有风，中孚；君子以议狱缓死。"),
    ("震", "艮"): (62, "小过", "雷山小过", "小过：亨，利贞，可小事，不可大事。", "山上有雷，小过；君子以行过乎恭，丧过乎哀，用过乎俭。"),
    ("坎", "离"): (63, "既济", "水火既济", "既济：亨，小利贞，初吉终乱。", "水在火上，既济；君子以思患而豫防之。"),
    ("离", "坎"): (64, "未济", "火水未济", "未济：亨，小狐汔济，濡其尾，无攸利。", "火在水上，未济；君子以慎辨物居方。"),
}


@dataclass(frozen=True, slots=True)
class FushenInfo:
    relative: str
    ganzhi: str
    branch_element: str


@dataclass(frozen=True, slots=True)
class HexagramLineDetail:
    line_index: int  # 1..6 bottom-up
    label: str
    raw_value: int  # 6, 7, 8, 9
    yin_yang: int  # 0=阴, 1=阳
    bar_symbol: str
    moving: bool
    move_marker: str
    shi_ying: str  # "世" / "应" / ""
    najia_ganzhi: str
    branch: str
    element: str
    six_relative: str
    six_beast: str
    fushen: FushenInfo | None
    changed_ganzhi: str | None
    changed_element: str | None
    changed_relative: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "line_index": self.line_index,
            "label": self.label,
            "raw_value": self.raw_value,
            "yin_yang": "阳" if self.yin_yang == 1 else "阴",
            "bar_symbol": self.bar_symbol,
            "moving": self.moving,
            "move_marker": self.move_marker,
            "shi_ying": self.shi_ying,
            "najia_ganzhi": self.najia_ganzhi,
            "branch": self.branch,
            "element": self.element,
            "six_relative": self.six_relative,
            "six_beast": self.six_beast,
            "fushen": (
                {
                    "relative": self.fushen.relative,
                    "ganzhi": self.fushen.ganzhi,
                    "element": self.fushen.branch_element,
                }
                if self.fushen is not None
                else None
            ),
            "changed_to": (
                {
                    "ganzhi": self.changed_ganzhi,
                    "element": self.changed_element,
                    "six_relative": self.changed_relative,
                }
                if self.changed_ganzhi is not None
                else None
            ),
        }


@dataclass(frozen=True, slots=True)
class HexagramBrief:
    king_wen_no: int
    short_name: str
    full_name: str
    upper_trigram: str
    lower_trigram: str
    palace_name: str
    palace_element: str
    palace_rank: str
    judgment_text: str
    image_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "king_wen_no": self.king_wen_no,
            "short_name": self.short_name,
            "full_name": self.full_name,
            "upper_trigram": self.upper_trigram,
            "lower_trigram": self.lower_trigram,
            "palace_name": self.palace_name,
            "palace_element": self.palace_element,
            "palace_rank": self.palace_rank,
            "judgment_text": self.judgment_text,
            "image_text": self.image_text,
        }


@dataclass(frozen=True, slots=True)
class LiuyaoCastResult:
    question: str
    cast_mode: str
    raw_lines: tuple[int, int, int, int, int, int]
    moving_line_numbers: tuple[int, ...]
    cast_time_str: str
    year_ganzhi: str
    month_ganzhi: str
    day_ganzhi: str
    hour_ganzhi: str
    day_xunkong: str
    month_clash_branch: str
    primary_hexagram: HexagramBrief
    nuclear_hexagram: HexagramBrief
    changed_hexagram: HexagramBrief
    lines: tuple[HexagramLineDetail, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "cast_mode": self.cast_mode,
            "raw_lines": list(self.raw_lines),
            "moving_line_numbers": list(self.moving_line_numbers),
            "calendar_stem_branch": {
                "true_solar_cast_time": self.cast_time_str,
                "year_ganzhi": self.year_ganzhi,
                "month_ganzhi": self.month_ganzhi,
                "day_ganzhi": self.day_ganzhi,
                "hour_ganzhi": self.hour_ganzhi,
                "day_xunkong": self.day_xunkong,
                "month_po_branch": self.month_clash_branch,
            },
            "primary_hexagram": self.primary_hexagram.to_dict(),
            "nuclear_hexagram": self.nuclear_hexagram.to_dict(),
            "changed_hexagram": self.changed_hexagram.to_dict(),
            "lines_bottom_up": [ln.to_dict() for ln in self.lines],
        }


def six_relative_of(palace_element: str, line_element: str) -> str:
    """Compute Six Relatives (六亲) of line_element relative to the primary hexagram palace element."""
    if palace_element == line_element:
        return "兄弟"
    if _ELEMENT_GENERATES[line_element] == palace_element:
        return "父母"
    if _ELEMENT_GENERATES[palace_element] == line_element:
        return "子孙"
    if _ELEMENT_CONTROLS[palace_element] == line_element:
        return "妻财"
    return "官鬼"


def resolve_palace_and_shi_ying(
    lower_bits: tuple[int, int, int],
    upper_bits: tuple[int, int, int],
) -> tuple[str, str, str, int, int]:
    """
    Algebraic Jing Fang Eight-Palace (京房八宫) resolver.

    Returns (palace_trigram, palace_element, palace_rank, shi_index_0_5, ying_index_0_5).
    """
    xor = (
        lower_bits[0] ^ upper_bits[0],
        lower_bits[1] ^ upper_bits[1],
        lower_bits[2] ^ upper_bits[2],
    )
    inv_lower = (1 - lower_bits[0], 1 - lower_bits[1], 1 - lower_bits[2])

    if xor == (0, 0, 0):
        palace_bits, rank, shi_idx = upper_bits, "本宫卦", 5
    elif xor == (1, 0, 0):
        palace_bits, rank, shi_idx = upper_bits, "一世卦", 0
    elif xor == (1, 1, 0):
        palace_bits, rank, shi_idx = upper_bits, "二世卦", 1
    elif xor == (1, 1, 1):
        palace_bits, rank, shi_idx = upper_bits, "三世卦", 2
    elif xor == (0, 1, 1):
        palace_bits, rank, shi_idx = inv_lower, "四世卦", 3
    elif xor == (0, 0, 1):
        palace_bits, rank, shi_idx = inv_lower, "五世卦", 4
    elif xor == (1, 0, 1):
        palace_bits, rank, shi_idx = inv_lower, "游魂卦", 3
    else:
        # xor == (0, 1, 0)
        palace_bits, rank, shi_idx = lower_bits, "归魂卦", 2

    ying_idx = (shi_idx + 3) % 6
    palace_name, _, palace_elem = TRIGRAM_BY_BITS[palace_bits]
    return palace_name, palace_elem, rank, shi_idx, ying_idx


def _najia_six_lines(lower_name: str, upper_name: str) -> list[tuple[str, str, str]]:
    """Return 6 (ganzhi, branch, branch_element) bottom-up from lower and upper trigrams."""
    result: list[tuple[str, str, str]] = []
    for stem, branch in NAJIA_INNER[lower_name] + NAJIA_OUTER[upper_name]:
        b_elem = BRANCH_ELEMENTS[BRANCHES.index(branch)]
        result.append((stem + branch, branch, b_elem))
    return result


def _build_hexagram_brief(bits6: tuple[int, int, int, int, int, int]) -> HexagramBrief:
    lower_bits = (bits6[0], bits6[1], bits6[2])
    upper_bits = (bits6[3], bits6[4], bits6[5])
    lower_name = TRIGRAM_BY_BITS[lower_bits][0]
    upper_name = TRIGRAM_BY_BITS[upper_bits][0]
    palace_name, palace_elem, rank, _, _ = resolve_palace_and_shi_ying(lower_bits, upper_bits)
    kw_no, short_name, full_name, judgment, image = ZHOUYI_64_CANON[(upper_name, lower_name)]
    return HexagramBrief(
        king_wen_no=kw_no,
        short_name=short_name,
        full_name=full_name,
        upper_trigram=upper_name,
        lower_trigram=lower_name,
        palace_name=f"{palace_name}宫",
        palace_element=palace_elem,
        palace_rank=rank,
        judgment_text=judgment,
        image_text=image,
    )


def _generate_three_coin_lines(seed: str | None) -> tuple[str, tuple[int, int, int, int, int, int]]:
    """Simulate 6 tosses of 3 bronze coins: each coin yields 2 (yin) or 3 (yang), sum in {6,7,8,9}."""
    if seed is not None and seed.strip():
        digest = hashlib.sha256(seed.strip().encode("utf-8")).digest()
        vals: list[int] = []
        for i in range(6):
            byte_val = digest[i]
            c1 = 3 if (byte_val & 1) else 2
            c2 = 3 if (byte_val & 2) else 2
            c3 = 3 if (byte_val & 4) else 2
            vals.append(c1 + c2 + c3)
        return f"确定性种子起课 (seed={seed.strip()})", (vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])

    rand_vals: list[int] = []
    for _ in range(6):
        bits = secrets.randbits(3)
        c1 = 3 if (bits & 1) else 2
        c2 = 3 if (bits & 2) else 2
        c3 = 3 if (bits & 4) else 2
        rand_vals.append(c1 + c2 + c3)
    return "三枚铜钱随机摇卦", (rand_vals[0], rand_vals[1], rand_vals[2], rand_vals[3], rand_vals[4], rand_vals[5])


def cast_liuyao(
    *,
    lines: Sequence[int] | None = None,
    seed: str | None = None,
    cast_date: str | date = "2026-11-15",
    cast_time: str | time = "12:00",
    city: str | None = "北京",
    question: str = "",
) -> LiuyaoCastResult:
    """
    Cast a full traditional Jing Fang Najia Liuyao hexagram plate.

    - `lines`: Optional sequence of 6 integers (bottom-up: 初爻 -> 上爻), each in {6, 7, 8, 9}:
      6 = 老阴(动变阳), 7 = 少阳(静), 8 = 少阴(静), 9 = 老阳(动变阴).
    - `seed`: Optional deterministic string seed simulating 6 tosses of 3 coins.
    """
    if lines is not None:
        if len(lines) != 6 or any(v not in {6, 7, 8, 9} for v in lines):
            raise ValueError("lines 必须是由初爻至上爻排列的 6 个四象数值，且每个值仅允许为 6(老阴)、7(少阳)、8(少阴)、9(老阳)。")
        raw6 = (int(lines[0]), int(lines[1]), int(lines[2]), int(lines[3]), int(lines[4]), int(lines[5]))
        cast_mode = "指定六爻四象值装卦"
    else:
        cast_mode, raw6 = _generate_three_coin_lines(seed)

    cast_chart = calculate_bazi_chart(cast_date, cast_time, city, "male")

    primary_bits = tuple(1 if v in {7, 9} else 0 for v in raw6)
    changed_bits = tuple(
        (0 if v == 9 else (1 if v == 6 else (1 if v == 7 else 0))) for v in raw6
    )
    p6 = (primary_bits[0], primary_bits[1], primary_bits[2], primary_bits[3], primary_bits[4], primary_bits[5])
    c6 = (changed_bits[0], changed_bits[1], changed_bits[2], changed_bits[3], changed_bits[4], changed_bits[5])
    # Nuclear hexagram (互卦): lines 2,3,4 as lower; lines 3,4,5 as upper
    n6 = (primary_bits[1], primary_bits[2], primary_bits[3], primary_bits[2], primary_bits[3], primary_bits[4])

    primary_brief = _build_hexagram_brief(p6)
    nuclear_brief = _build_hexagram_brief(n6)
    changed_brief = _build_hexagram_brief(c6)

    lower_bits = (p6[0], p6[1], p6[2])
    upper_bits = (p6[3], p6[4], p6[5])
    palace_trigram, palace_elem, _, shi_idx, ying_idx = resolve_palace_and_shi_ying(lower_bits, upper_bits)

    primary_najia = _najia_six_lines(primary_brief.lower_trigram, primary_brief.upper_trigram)
    changed_najia = _najia_six_lines(changed_brief.lower_trigram, changed_brief.upper_trigram)
    pure_palace_najia = _najia_six_lines(palace_trigram, palace_trigram)

    primary_relatives = [six_relative_of(palace_elem, item[2]) for item in primary_najia]
    present_relatives = set(primary_relatives)
    missing_relatives = {rel for rel in ALL_SIX_RELATIVES if rel not in present_relatives}

    # Locate Fushen (伏神) from the Pure Palace hexagram for any missing Six Relatives
    fushen_by_line: dict[int, FushenInfo] = {}
    if missing_relatives:
        for idx, (p_gz, _, p_elem) in enumerate(pure_palace_najia):
            rel = six_relative_of(palace_elem, p_elem)
            if rel in missing_relatives:
                fushen_by_line[idx] = FushenInfo(relative=rel, ganzhi=p_gz, branch_element=p_elem)

    beast_start = _BEAST_START_BY_DAY_STEM[cast_chart.day_pillar.stem]

    line_details: list[HexagramLineDetail] = []
    moving_nums: list[int] = []

    for idx in range(6):
        rv = raw6[idx]
        yy = p6[idx]
        is_moving = rv in {6, 9}
        if is_moving:
            moving_nums.append(idx + 1)

        bar_sym = "━━━━━━" if yy == 1 else "━━  ━━"
        if rv == 9:
            marker = "[O]动->"
        elif rv == 6:
            marker = "[X]动->"
        else:
            marker = ""

        sy = "世" if idx == shi_idx else ("应" if idx == ying_idx else "")
        gz, br, elem = primary_najia[idx]
        rel = primary_relatives[idx]
        beast = SIX_BEASTS[(beast_start + idx) % 6]

        if is_moving:
            c_gz, _, c_elem = changed_najia[idx]
            # Orthodox rule: changed line Six Relative is ALWAYS evaluated against PRIMARY palace element!
            c_rel = six_relative_of(palace_elem, c_elem)
        else:
            c_gz, c_elem, c_rel = None, None, None

        line_details.append(
            HexagramLineDetail(
                line_index=idx + 1,
                label=LINE_LABELS[idx],
                raw_value=rv,
                yin_yang=yy,
                bar_symbol=bar_sym,
                moving=is_moving,
                move_marker=marker,
                shi_ying=sy,
                najia_ganzhi=gz,
                branch=br,
                element=elem,
                six_relative=rel,
                six_beast=beast,
                fushen=fushen_by_line.get(idx),
                changed_ganzhi=c_gz,
                changed_element=c_elem,
                changed_relative=c_rel,
            )
        )

    month_branch = cast_chart.month_pillar.branch
    return LiuyaoCastResult(
        question=question.strip() or "未指定占事（通用纳甲排盘）",
        cast_mode=cast_mode,
        raw_lines=raw6,
        moving_line_numbers=tuple(moving_nums),
        cast_time_str=cast_chart.solar_time.true_solar_dt.strftime("%Y-%m-%d %H:%M:%S"),
        year_ganzhi=cast_chart.year_pillar.ganzhi,
        month_ganzhi=cast_chart.month_pillar.ganzhi,
        day_ganzhi=cast_chart.day_pillar.ganzhi,
        hour_ganzhi=cast_chart.hour_pillar.ganzhi,
        day_xunkong=cast_chart.day_pillar.xunkong,
        month_clash_branch=_CLASH_BRANCH_MAP[month_branch],
        primary_hexagram=primary_brief,
        nuclear_hexagram=nuclear_brief,
        changed_hexagram=changed_brief,
        lines=tuple(line_details),
    )

"""Unit tests for Three-Coin Liuyao casting, Jing Fang Eight Palaces, Najia, Fushen, and all 64 Zhouyi hexagrams."""

from __future__ import annotations

from collections import Counter

from white_whale_bazi.liuyao_cast import (
    TRIGRAM_BY_BITS,
    ZHOUYI_64_CANON,
    cast_liuyao,
    resolve_palace_and_shi_ying,
)


def test_all_64_hexagrams_and_eight_palaces_partition() -> None:
    assert len(ZHOUYI_64_CANON) == 64
    seen_numbers: set[int] = set()
    palace_counter: Counter[str] = Counter()
    rank_counter: Counter[str] = Counter()

    for b0 in (0, 1):
        for b1 in (0, 1):
            for b2 in (0, 1):
                for b3 in (0, 1):
                    for b4 in (0, 1):
                        for b5 in (0, 1):
                            low = (b0, b1, b2)
                            up = (b3, b4, b5)
                            low_name = TRIGRAM_BY_BITS[low][0]
                            up_name = TRIGRAM_BY_BITS[up][0]
                            kw_no, _, full_name, judgment, image = ZHOUYI_64_CANON[(up_name, low_name)]
                            seen_numbers.add(kw_no)
                            assert len(full_name) >= 3
                            assert len(judgment) >= 4
                            assert len(image) >= 6

                            palace_name, _, rank, shi_idx, ying_idx = resolve_palace_and_shi_ying(low, up)
                            palace_counter[palace_name] += 1
                            rank_counter[rank] += 1
                            assert abs(shi_idx - ying_idx) == 3

    assert seen_numbers == set(range(1, 65))
    # Every one of the 8 palaces must contain exactly 8 hexagrams
    assert dict(palace_counter) == {k: 8 for k in ("乾", "兑", "离", "震", "巽", "坎", "艮", "坤")}
    assert dict(rank_counter) == {
        k: 8 for k in ("本宫卦", "一世卦", "二世卦", "三世卦", "四世卦", "五世卦", "游魂卦", "归魂卦")
    }


def test_najia_moving_lines_and_changed_six_relatives() -> None:
    # [7, 8, 9, 7, 6, 8] -> Lower 离 (1,0,1), Upper 震 (1,0,0) = 雷火丰 (坎宫五世卦)
    # Moving line 3 (9 -> 0) and line 5 (6 -> 1) -> Changed: Lower 震 (1,0,0), Upper 兑 (1,1,0) = 泽雷随
    res = cast_liuyao(
        lines=[7, 8, 9, 7, 6, 8],
        cast_date="2026-11-15",
        cast_time="14:20",
        city="北京",
        question="架构上线窗口评估",
    )
    assert res.primary_hexagram.full_name == "雷火丰"
    assert res.primary_hexagram.palace_name == "坎宫"
    assert res.primary_hexagram.palace_rank == "五世卦"
    assert res.nuclear_hexagram.full_name == "泽风大过"
    assert res.changed_hexagram.full_name == "泽雷随"
    assert res.moving_line_numbers == (3, 5)

    # Line 5 (index 4) is Shi (世), Line 2 (index 1) is Ying (应)
    assert res.lines[4].shi_ying == "世"
    assert res.lines[1].shi_ying == "应"
    # Line 3 changes to 庚辰(土); relative to Kan(水) palace, Earth controls Water -> 官鬼!
    assert res.lines[2].changed_ganzhi == "庚辰"
    assert res.lines[2].changed_relative == "官鬼"


def test_fushen_borrowed_from_pure_palace_hexagram() -> None:
    # 天风姤: Lower 巽 (0,1,1 -> 辛丑, 辛亥, 辛酉), Upper 乾 (1,1,1 -> 壬午, 壬申, 壬戌), 乾金宫一世卦
    # Present elements: 土(父母), 水(子孙), 金(兄弟), 火(官鬼) -> Missing 木(妻财)!
    # Pure Qian inner line 2 is 甲寅(木) -> Fushen 妻财甲寅 must appear on line 2 (index 1)!
    res = cast_liuyao(lines=[8, 7, 7, 7, 7, 7], cast_date="2026-11-15", cast_time="12:00", city="北京")
    assert res.primary_hexagram.full_name == "天风姤"
    assert res.lines[1].fushen is not None
    assert res.lines[1].fushen.relative == "妻财"
    assert res.lines[1].fushen.ganzhi == "甲寅"


def test_seed_casting_is_deterministic() -> None:
    r1 = cast_liuyao(seed="white-whale-alpha-42", cast_date="2026-11-15", cast_time="10:00")
    r2 = cast_liuyao(seed="white-whale-alpha-42", cast_date="2026-11-15", cast_time="10:00")
    assert r1.raw_lines == r2.raw_lines
    assert r1.primary_hexagram.full_name == r2.primary_hexagram.full_name

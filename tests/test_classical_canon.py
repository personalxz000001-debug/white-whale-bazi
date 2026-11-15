"""Unit tests verifying 100% coverage of Di Tian Sui (10 stems) and Qiong Tong Bao Jian (120 stem-month pairs)."""

from __future__ import annotations

from white_whale_bazi.bazi_chart import BRANCHES, STEMS, calculate_bazi_chart
from white_whale_bazi.classical_canon import (
    DITIANSUI_CANON,
    QIONGTONG_CANON,
    match_classical_canon,
)


def test_ditiansui_all_ten_stems_present() -> None:
    assert len(DITIANSUI_CANON) == 10
    for stem in STEMS:
        entry = DITIANSUI_CANON[stem]
        assert entry.day_master == stem
        assert len(entry.original_verse) >= 24
        assert len(entry.structural_essence) >= 15


def test_qiongtong_baojian_all_120_combinations_complete() -> None:
    assert len(QIONGTONG_CANON) == 120
    valid_stems = set(STEMS)

    for stem in STEMS:
        for branch in BRANCHES:
            key = (stem, branch)
            assert key in QIONGTONG_CANON, f"Missing Qiong Tong entry for {key}"
            entry = QIONGTONG_CANON[key]
            assert entry.day_master == stem
            assert entry.month_branch == branch
            assert len(entry.climate_gods) >= 1
            assert all(g in valid_stems or g == "申" for g in entry.climate_gods)
            assert len(entry.classical_excerpt) >= 16
            assert len(entry.climate_summary) >= 12


def test_canon_matcher_integration_with_bazi_chart() -> None:
    chart = calculate_bazi_chart("1988-07-15", "00:30", city="乌鲁木齐", gender="female")
    matched = match_classical_canon(chart)
    payload = matched.to_dict()

    assert matched.day_master == "庚"
    assert matched.month_branch == "未"
    assert "丁" in matched.present_climate_gods_in_stems
    assert "甲" in matched.present_climate_gods_in_roots
    assert len(payload["modern_ten_gods_brief"]) >= 1

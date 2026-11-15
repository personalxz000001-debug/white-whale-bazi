"""Unit tests for global True Solar Time, 1986-1991 PRC DST rollback, and cross-city pillar comparisons."""

from __future__ import annotations

import pytest

from white_whale_bazi.bazi_chart import compare_solar_bazi
from white_whale_bazi.cities_data import CITY_CATALOG, lookup_city, search_cities
from white_whale_bazi.true_solar_time import (
    PRC_DST_WINDOWS,
    calculate_true_solar_time,
    equation_of_time_seconds,
)


def test_offline_city_catalog_coverage() -> None:
    assert len(CITY_CATALOG) >= 380
    urumqi = lookup_city("新疆维吾尔自治区乌鲁木齐市")
    assert urumqi.name == "乌鲁木齐"
    assert urumqi.prc_dst is True

    taipei = lookup_city("Taipei")
    assert taipei.name == "台北"
    assert taipei.prc_dst is False

    xj_cities = search_cities("新疆", limit=30)
    assert len(xj_cities) >= 15


def test_urumqi_1988_dst_and_longitude_double_flip() -> None:
    # 1988-07-15 00:30 in Urumqi: -1h PRC DST, -2h09m32s longitude, -5m52s EoT -> 1988-07-14 21:14:36
    comp = compare_solar_bazi("1988-07-15", "00:30", city="乌鲁木齐", gender="female")
    st = comp.calibrated_chart.solar_time

    assert st.dst_active is True
    assert st.dst_offset_seconds == -3600
    assert st.true_solar_dt.strftime("%Y-%m-%d %H:%M") == "1988-07-14 21:14"
    assert comp.uncalibrated_chart.four_pillars_str == "戊辰 己未 辛未 戊子"
    assert comp.calibrated_chart.four_pillars_str == "戊辰 己未 庚午 丁亥"
    assert comp.changed_positions == ("日柱", "时柱")
    assert comp.day_master_changed is True


def test_lhasa_solar_hour_shift_at_lichun_day() -> None:
    # Lhasa (91.1172E): ~1h55m33s behind 120E + ~-14m EoT in early Feb -> >2h09m behind clock
    comp = compare_solar_bazi("2024-02-04", "16:35", city="拉萨", gender="male")
    assert comp.calibrated_chart.year_pillar.ganzhi == "甲辰"
    assert comp.calibrated_chart.month_pillar.ganzhi == "丙寅"
    # Clock 16:35 is Shen hour (申), True Solar ~14:25 is Wei hour (未)
    assert comp.uncalibrated_chart.hour_pillar.branch == "申"
    assert comp.calibrated_chart.hour_pillar.branch == "未"
    assert "时柱" in comp.changed_positions


def test_harbin_eastern_longitude_plus_november_eot_day_rollover() -> None:
    # Harbin (126.535E -> +26m08s) + Nov 3 EoT (+16m25s) = +42m33s -> 22:42 clock crosses 23:24 True Solar!
    comp = compare_solar_bazi("1995-11-03", "22:42", city="哈尔滨", gender="male", zi_mode="23:00")
    st = comp.calibrated_chart.solar_time
    assert st.true_solar_dt.hour == 23
    assert comp.uncalibrated_chart.hour_pillar.branch == "亥"
    assert comp.calibrated_chart.hour_pillar.branch == "子"
    assert comp.changed_positions == ("日柱", "时柱")


def test_taipei_exempt_from_mainland_1988_dst() -> None:
    st = calculate_true_solar_time("1988-07-15", "12:10", city="台北")
    assert st.dst_active is False
    assert st.dst_offset_seconds == 0
    # 121.5654E is ~+6m16s ahead of 120E, July 15 EoT is ~-5m53s -> net offset near +23s
    assert abs(st.total_offset_seconds) < 60.0


@pytest.mark.parametrize("year", [1986, 1987, 1988, 1989, 1990, 1991])
def test_all_prc_dst_windows_boundaries(year: int) -> None:
    start_dt, end_dt = PRC_DST_WINDOWS[year]

    before = calculate_true_solar_time(start_dt.strftime("%Y-%m-%d"), "01:59", city="北京")
    inside = calculate_true_solar_time(start_dt.strftime("%Y-%m-%d"), "02:30", city="北京")
    after = calculate_true_solar_time(end_dt.strftime("%Y-%m-%d"), "02:01", city="北京")

    assert before.dst_active is False
    assert inside.dst_active is True
    assert inside.dst_offset_seconds == -3600
    assert after.dst_active is False


def test_international_new_york_summer_dst_and_eot() -> None:
    st = calculate_true_solar_time("2024-07-15", "12:00", city="纽约")
    assert st.dst_active is True
    assert st.dst_offset_seconds == -3600
    # NYC (-74.006W vs -75W standard meridian -> +3m59s longitude offset)
    assert 230.0 <= st.longitude_offset_seconds <= 245.0
    eot = equation_of_time_seconds(st.utc_dt)
    assert -400.0 <= eot <= -330.0


def test_unknown_birth_time_strictly_rejected() -> None:
    with pytest.raises(ValueError, match="出生时辰未知"):
        calculate_true_solar_time("1992-05-20", "未知", city="上海")
    with pytest.raises(ValueError, match="出生时辰未知"):
        calculate_true_solar_time("1992-05-20", "", city="上海")

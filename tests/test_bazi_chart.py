"""Unit tests for minute-level Lichun year rollover, early/late Zi-hour modes, Shensha, and 10 Luck Cycles."""

from __future__ import annotations

from white_whale_bazi.bazi_chart import calculate_bazi_chart


def test_lichun_minute_level_year_and_month_rollover_2024() -> None:
    # Purple Mountain Observatory 2024 Lichun: 2024-02-04 16:26:53 Beijing Time (UTC+8)
    before_lichun = calculate_bazi_chart("2024-02-04", "16:25", city="北京", gender="male")
    after_lichun = calculate_bazi_chart("2024-02-04", "16:28", city="北京", gender="male")

    assert before_lichun.year_pillar.ganzhi == "癸卯"
    assert before_lichun.month_pillar.ganzhi == "乙丑"

    assert after_lichun.year_pillar.ganzhi == "甲辰"
    assert after_lichun.month_pillar.ganzhi == "丙寅"


def test_lichun_minute_level_year_rollover_2025() -> None:
    # Purple Mountain Observatory 2025 Lichun: 2025-02-03 22:10:13 Beijing Time
    before = calculate_bazi_chart("2025-02-03", "22:08", city="上海", gender="female")
    after = calculate_bazi_chart("2025-02-03", "22:12", city="上海", gender="female")

    assert before.year_pillar.ganzhi == "甲辰"
    assert before.month_pillar.ganzhi == "丁丑"
    assert after.year_pillar.ganzhi == "乙巳"
    assert after.month_pillar.ganzhi == "戊寅"


def test_early_vs_late_zi_hour_modes() -> None:
    # Use custom longitude 120.0E on 2024-04-15 (EoT ~ 0s) at 23:30 so True Solar Time == 23:30
    chart_23 = calculate_bazi_chart(
        "2024-04-15",
        "23:30",
        city="东八基准",
        longitude=120.0,
        gender="male",
        zi_mode="23:00",
    )
    chart_00 = calculate_bazi_chart(
        "2024-04-15",
        "23:30",
        city="东八基准",
        longitude=120.0,
        gender="male",
        zi_mode="00:00",
    )

    # 2024-04-15 is 己酉日; 2024-04-16 is 庚戌日; 庚日五鼠遁起丙子时
    assert chart_00.day_pillar.ganzhi == "己酉"
    assert chart_23.day_pillar.ganzhi == "庚戌"
    assert chart_23.hour_pillar.ganzhi == "丙子"
    assert chart_00.hour_pillar.ganzhi == "丙子"


def test_five_elements_sum_and_luck_pillars_direction() -> None:
    # Yang year (甲辰) male ->顺排; female -> 逆排
    male_chart = calculate_bazi_chart("2024-05-15", "10:30", city="杭州", gender="male")
    female_chart = calculate_bazi_chart("2024-05-15", "10:30", city="杭州", gender="female")

    assert round(sum(male_chart.element_percentages.values()), 1) == 100.0
    assert male_chart.luck_direction == "顺排"
    assert female_chart.luck_direction == "逆排"
    assert len(male_chart.luck_pillars) == 10

    # Month pillar in May 15, 2024 (after Lixia) is 己巳; forward step 1 = 庚午, backward step 1 = 戊辰
    assert male_chart.month_pillar.ganzhi == "己巳"
    assert male_chart.luck_pillars[0].ganzhi == "庚午"
    assert female_chart.luck_pillars[0].ganzhi == "戊辰"

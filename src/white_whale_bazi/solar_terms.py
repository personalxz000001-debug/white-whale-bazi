"""High-precision 24 Solar Terms solver based on truncated VSOP87D planetary series, IAU nutation, aberration, and NASA Delta-T."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache


@dataclass(frozen=True, slots=True)
class SolarTermDef:
    """Metadata of one of the 24 Solar Terms along the ecliptic."""

    name: str
    longitude_deg: float
    approx_month: int
    approx_day: int
    is_jie: bool
    yin_month_offset: int  # 0=寅月, 1=卯月, ..., 10=子月, 11=丑月


@dataclass(frozen=True, slots=True)
class SolarTermEvent:
    """Resolved UTC instant of a specific solar term in a given Gregorian year."""

    name: str
    longitude_deg: float
    is_jie: bool
    yin_month_offset: int
    utc_dt: datetime


@dataclass(frozen=True, slots=True)
class SolarTermContext:
    """Astronomical solar-term context at a specific birth UTC instant."""

    bazi_solar_year: int
    yin_month_offset: int
    sun_longitude_deg: float
    lichun_utc: datetime
    prev_jie: SolarTermEvent
    next_jie: SolarTermEvent
    prev_term: SolarTermEvent
    next_term: SolarTermEvent


# Ordered chronologically within a Gregorian year (Jan -> Dec)
SOLAR_TERM_DEFS: tuple[SolarTermDef, ...] = (
    SolarTermDef("小寒", 285.0, 1, 6, True, 11),
    SolarTermDef("大寒", 300.0, 1, 20, False, 11),
    SolarTermDef("立春", 315.0, 2, 4, True, 0),
    SolarTermDef("雨水", 330.0, 2, 19, False, 0),
    SolarTermDef("惊蛰", 345.0, 3, 6, True, 1),
    SolarTermDef("春分", 0.0, 3, 21, False, 1),
    SolarTermDef("清明", 15.0, 4, 5, True, 2),
    SolarTermDef("谷雨", 30.0, 4, 20, False, 2),
    SolarTermDef("立夏", 45.0, 5, 6, True, 3),
    SolarTermDef("小满", 60.0, 5, 21, False, 3),
    SolarTermDef("芒种", 75.0, 6, 6, True, 4),
    SolarTermDef("夏至", 90.0, 6, 21, False, 4),
    SolarTermDef("小暑", 105.0, 7, 7, True, 5),
    SolarTermDef("大暑", 120.0, 7, 23, False, 5),
    SolarTermDef("立秋", 135.0, 8, 8, True, 6),
    SolarTermDef("处暑", 150.0, 8, 23, False, 6),
    SolarTermDef("白露", 165.0, 9, 8, True, 7),
    SolarTermDef("秋分", 180.0, 9, 23, False, 7),
    SolarTermDef("寒露", 195.0, 10, 8, True, 8),
    SolarTermDef("霜降", 210.0, 10, 23, False, 8),
    SolarTermDef("立冬", 225.0, 11, 7, True, 9),
    SolarTermDef("小雪", 240.0, 11, 22, False, 9),
    SolarTermDef("大雪", 255.0, 12, 7, True, 10),
    SolarTermDef("冬至", 270.0, 12, 22, False, 10),
)

# VSOP87D Earth heliocentric ecliptic longitude periodic series (Meeus Table 32.A)
_L0_TERMS: tuple[tuple[float, float, float], ...] = (
    (175347046, 0.0, 0.0),
    (3341656, 4.6692568, 6283.0758500),
    (34894, 4.62610, 12566.15170),
    (3497, 2.7441, 5753.3849),
    (3418, 2.8289, 3.5231),
    (3136, 3.6277, 77713.7715),
    (2676, 4.4181, 7860.4194),
    (2343, 6.1352, 3930.2097),
    (1324, 0.7425, 11506.7698),
    (1273, 2.0371, 529.6910),
    (1199, 1.1096, 1577.3435),
    (990, 5.233, 5884.927),
    (902, 2.045, 26.298),
    (857, 3.508, 398.149),
    (780, 1.179, 5223.694),
    (753, 2.533, 5507.553),
    (505, 4.583, 18849.228),
    (492, 4.205, 775.523),
    (357, 2.920, 0.067),
    (317, 5.849, 11790.629),
    (284, 1.899, 796.298),
    (271, 0.315, 10977.079),
    (243, 0.345, 5486.778),
    (206, 4.806, 2544.314),
    (205, 1.869, 5573.143),
    (202, 2.458, 6069.777),
    (156, 0.833, 213.299),
    (132, 3.411, 2942.463),
    (126, 1.083, 20.775),
    (115, 0.645, 0.980),
    (103, 0.636, 4694.003),
    (102, 0.976, 15720.839),
    (102, 4.267, 7.114),
    (99, 6.210, 2146.170),
    (98, 0.68, 155.42),
    (86, 5.98, 161000.69),
    (85, 1.30, 6275.96),
    (85, 3.67, 71430.70),
    (80, 1.81, 17260.15),
    (79, 3.04, 12036.46),
    (75, 1.76, 5088.63),
    (74, 3.50, 3154.69),
    (74, 4.68, 801.82),
    (70, 0.83, 9437.76),
    (62, 3.98, 8827.39),
    (61, 1.82, 7084.90),
    (57, 2.78, 6286.60),
    (56, 4.39, 14143.50),
    (56, 3.47, 6279.55),
    (52, 0.19, 12139.55),
    (52, 1.33, 1748.02),
    (51, 0.28, 5856.48),
    (49, 0.49, 1194.45),
    (41, 5.37, 8429.24),
    (41, 2.40, 19651.05),
    (39, 6.17, 10447.39),
    (37, 6.04, 10213.29),
    (37, 2.57, 1059.38),
    (36, 1.71, 2352.87),
    (36, 1.78, 6812.77),
    (33, 0.59, 17789.85),
    (30, 0.44, 83996.85),
    (30, 2.74, 1349.87),
    (25, 3.16, 4690.48),
)

_L1_TERMS: tuple[tuple[float, float, float], ...] = (
    (628331966747, 0.0, 0.0),
    (206059, 2.678235, 6283.075850),
    (4303, 2.6351, 12566.1517),
    (425, 1.590, 3.523),
    (119, 5.796, 26.298),
    (109, 2.966, 1577.344),
    (93, 2.59, 18849.23),
    (72, 1.14, 529.69),
    (68, 1.87, 398.15),
    (67, 4.41, 5507.55),
    (59, 2.89, 5223.69),
    (56, 2.17, 155.42),
    (45, 0.40, 796.30),
    (36, 0.47, 775.52),
    (29, 2.65, 7.11),
    (21, 5.34, 0.98),
    (19, 1.85, 5486.78),
    (19, 4.97, 213.30),
    (17, 2.99, 6275.96),
    (16, 0.03, 2544.31),
    (16, 1.43, 2146.17),
    (15, 1.21, 10977.08),
    (12, 2.83, 1748.02),
    (12, 3.26, 5088.63),
    (12, 5.27, 1194.45),
    (12, 2.08, 4694.00),
    (11, 0.77, 553.57),
    (10, 1.30, 6286.60),
    (10, 4.24, 1349.87),
    (9, 2.70, 242.73),
    (9, 5.64, 951.72),
    (8, 5.30, 2352.87),
    (6, 2.65, 9437.76),
    (6, 4.67, 4690.48),
)

_L2_TERMS: tuple[tuple[float, float, float], ...] = (
    (52919, 0.0, 0.0),
    (8720, 1.0721, 6283.0758),
    (309, 0.867, 12566.152),
    (27, 0.05, 3.52),
    (16, 5.19, 26.30),
    (16, 3.68, 155.42),
    (10, 0.76, 18849.23),
    (9, 2.06, 77713.77),
    (7, 0.83, 775.52),
    (5, 4.66, 1577.34),
    (4, 1.03, 7.11),
    (4, 3.44, 5573.14),
    (3, 5.14, 796.30),
    (3, 6.05, 5507.55),
    (3, 1.19, 242.73),
    (3, 6.12, 529.69),
    (3, 0.31, 398.15),
    (3, 2.28, 553.57),
    (2, 4.38, 5223.69),
    (2, 3.75, 0.98),
)

_L3_TERMS: tuple[tuple[float, float, float], ...] = (
    (289, 5.844, 6283.076),
    (35, 0.0, 0.0),
    (17, 5.49, 12566.15),
    (3, 5.20, 155.42),
    (1, 4.72, 3.52),
    (1, 5.30, 18849.23),
    (1, 5.97, 242.73),
)

_L4_TERMS: tuple[tuple[float, float, float], ...] = (
    (114, 3.142, 0.0),
    (8, 4.13, 6283.08),
    (1, 3.84, 12566.15),
)

_L5_TERMS: tuple[tuple[float, float, float], ...] = ((1, 3.14, 0.0),)


def delta_t_seconds(decimal_year: float) -> float:
    """NASA Espenak & Meeus polynomial approximation of Delta-T = TT - UT1 in seconds."""
    if 1900.0 <= decimal_year < 1920.0:
        t = decimal_year - 1900.0
        return -2.79 + 1.494119 * t - 0.0598939 * t**2 + 0.0061966 * t**3 - 0.000197 * t**4
    if 1920.0 <= decimal_year < 1941.0:
        t = decimal_year - 1920.0
        return 21.20 + 0.84493 * t - 0.076100 * t**2 + 0.0020936 * t**3
    if 1941.0 <= decimal_year < 1961.0:
        t = decimal_year - 1950.0
        return 29.07 + 0.407 * t - t**2 / 233.0 + t**3 / 2547.0
    if 1961.0 <= decimal_year < 1986.0:
        t = decimal_year - 1975.0
        return 45.45 + 1.067 * t - t**2 / 260.0 - t**3 / 718.0
    if 1986.0 <= decimal_year < 2005.0:
        t = decimal_year - 2000.0
        return (
            63.86
            + 0.3345 * t
            - 0.060374 * t**2
            + 0.0017275 * t**3
            + 0.000651814 * t**4
            + 0.00002373599 * t**5
        )
    if 2005.0 <= decimal_year < 2050.0:
        t = decimal_year - 2000.0
        return 62.92 + 0.32217 * t + 0.005589 * t**2
    t = (decimal_year - 1820.0) / 100.0
    return -20.0 + 32.0 * t**2


def _sum_vsop(terms: tuple[tuple[float, float, float], ...], tau: float) -> float:
    return sum(a * math.cos(b + c * tau) for a, b, c in terms)


def jd_from_utc(dt_utc: datetime) -> float:
    """Convert timezone-aware UTC datetime to Julian Day (UT)."""
    if dt_utc.tzinfo is None:
        raise ValueError("dt_utc must be timezone-aware UTC datetime.")
    return dt_utc.timestamp() / 86400.0 + 2440587.5


def utc_from_jd(jd_ut: float) -> datetime:
    """Convert Julian Day (UT) to timezone-aware UTC datetime."""
    return datetime.fromtimestamp((jd_ut - 2440587.5) * 86400.0, tz=timezone.utc)


def solar_apparent_longitude_deg(jd_ut: float) -> float:
    """Compute geocentric apparent solar ecliptic longitude (0..360 deg, within +/- 1 arcsec)."""
    approx_year = 2000.0 + (jd_ut - 2451545.0) / 365.2425
    jd_tt = jd_ut + delta_t_seconds(approx_year) / 86400.0
    tau = (jd_tt - 2451545.0) / 365250.0
    t_cent = tau * 10.0

    l0 = _sum_vsop(_L0_TERMS, tau)
    l1 = _sum_vsop(_L1_TERMS, tau)
    l2 = _sum_vsop(_L2_TERMS, tau)
    l3 = _sum_vsop(_L3_TERMS, tau)
    l4 = _sum_vsop(_L4_TERMS, tau)
    l5 = _sum_vsop(_L5_TERMS, tau)

    earth_lon_rad = (l0 + l1 * tau + l2 * tau**2 + l3 * tau**3 + l4 * tau**4 + l5 * tau**5) / 1e8
    sun_true_lon_deg = (math.degrees(earth_lon_rad) + 180.0) % 360.0

    # Nutation in longitude + Annual aberration + FK5 frame correction
    omega = math.radians(125.04452 - 1934.136261 * t_cent)
    mean_sun = math.radians(280.4665 + 36000.7698 * t_cent)
    mean_moon = math.radians(218.3165 + 481267.8813 * t_cent)
    nutation_arcsec = (
        -17.20 * math.sin(omega)
        - 1.32 * math.sin(2.0 * mean_sun)
        - 0.23 * math.sin(2.0 * mean_moon)
        + 0.21 * math.sin(2.0 * omega)
    )
    aberration_arcsec = -20.4898
    fk5_arcsec = -0.09033
    return (sun_true_lon_deg + (nutation_arcsec + aberration_arcsec + fk5_arcsec) / 3600.0) % 360.0


def _solve_term_utc(year: int, term_def: SolarTermDef) -> SolarTermEvent:
    """Solve exact UTC instant when apparent solar longitude crosses term_def.longitude_deg."""
    seed_utc = datetime(year, term_def.approx_month, term_def.approx_day, 0, 0, tzinfo=timezone.utc)
    jd = jd_from_utc(seed_utc)
    for _ in range(14):
        current_lon = solar_apparent_longitude_deg(jd)
        diff_deg = (term_def.longitude_deg - current_lon + 180.0) % 360.0 - 180.0
        if abs(diff_deg) < 1e-8:
            break
        jd += diff_deg / 0.98564736

    return SolarTermEvent(
        name=term_def.name,
        longitude_deg=term_def.longitude_deg,
        is_jie=term_def.is_jie,
        yin_month_offset=term_def.yin_month_offset,
        utc_dt=utc_from_jd(jd),
    )


@lru_cache(maxsize=256)
def solar_terms_for_year(year: int) -> tuple[SolarTermEvent, ...]:
    """Return all 24 solar term events sorted chronologically for a Gregorian year."""
    if year < 1850 or year > 2150:
        raise ValueError("公历年份支持范围为 1850–2150 年。")
    events = [_solve_term_utc(year, td) for td in SOLAR_TERM_DEFS]
    events.sort(key=lambda e: e.utc_dt)
    return tuple(events)


def resolve_solar_term_context(dt_utc: datetime) -> SolarTermContext:
    """Resolve Bazi solar year, monthly Jie boundary, and nearest solar terms for any UTC instant."""
    if dt_utc.tzinfo is None:
        raise ValueError("dt_utc must be timezone-aware UTC datetime.")

    year = dt_utc.year
    events_window: list[SolarTermEvent] = []
    for y in (year - 1, year, year + 1):
        events_window.extend(solar_terms_for_year(y))
    events_window.sort(key=lambda e: e.utc_dt)

    # Locate Lichun of the current Gregorian year
    current_year_terms = solar_terms_for_year(year)
    lichun_event = next(e for e in current_year_terms if e.name == "立春")
    bazi_solar_year = year if dt_utc >= lichun_event.utc_dt else year - 1

    # Find surrounding 24 solar terms
    prev_term = events_window[0]
    next_term = events_window[-1]
    for idx in range(len(events_window) - 1):
        if events_window[idx].utc_dt <= dt_utc < events_window[idx + 1].utc_dt:
            prev_term = events_window[idx]
            next_term = events_window[idx + 1]
            break

    # Filter only the 12 Jie (month-transition boundaries)
    jie_events = [e for e in events_window if e.is_jie]
    prev_jie = jie_events[0]
    next_jie = jie_events[-1]
    for idx in range(len(jie_events) - 1):
        if jie_events[idx].utc_dt <= dt_utc < jie_events[idx + 1].utc_dt:
            prev_jie = jie_events[idx]
            next_jie = jie_events[idx + 1]
            break

    sun_lon = solar_apparent_longitude_deg(jd_from_utc(dt_utc))
    return SolarTermContext(
        bazi_solar_year=bazi_solar_year,
        yin_month_offset=prev_jie.yin_month_offset,
        sun_longitude_deg=round(sun_lon, 4),
        lichun_utc=lichun_event.utc_dt,
        prev_jie=prev_jie,
        next_jie=next_jie,
        prev_term=prev_term,
        next_term=next_term,
    )

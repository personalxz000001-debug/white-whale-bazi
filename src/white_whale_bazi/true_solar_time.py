"""True Solar Time (Apparent Solar Time) engine with Equation of Time, longitude correction, and 1986-1991 PRC DST rollback."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .cities_data import CityCoord, lookup_city
from .solar_terms import jd_from_utc

# Official PRC Daylight Saving Time windows (State Council notices, 1986-1991)
PRC_DST_WINDOWS: dict[int, tuple[datetime, datetime]] = {
    1986: (datetime(1986, 5, 4, 2, 0, 0), datetime(1986, 9, 14, 2, 0, 0)),
    1987: (datetime(1987, 4, 12, 2, 0, 0), datetime(1987, 9, 13, 2, 0, 0)),
    1988: (datetime(1988, 4, 17, 2, 0, 0), datetime(1988, 9, 11, 2, 0, 0)),
    1989: (datetime(1989, 4, 16, 2, 0, 0), datetime(1989, 9, 17, 2, 0, 0)),
    1990: (datetime(1990, 4, 15, 2, 0, 0), datetime(1990, 9, 16, 2, 0, 0)),
    1991: (datetime(1991, 4, 14, 2, 0, 0), datetime(1991, 9, 15, 2, 0, 0)),
}


@dataclass(frozen=True, slots=True)
class TrueSolarTimeResult:
    """Complete breakdown from wall-clock birth time to second-level True Solar Time."""

    city_name: str
    region: str
    latitude: float
    longitude: float
    tz_name: str
    standard_meridian_deg: float
    clock_dt: datetime
    standard_dt: datetime
    utc_dt: datetime
    mean_solar_dt: datetime
    true_solar_dt: datetime
    dst_active: bool
    dst_offset_seconds: int
    longitude_offset_seconds: float
    eot_seconds: float
    total_offset_seconds: float
    dst_note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "city_name": self.city_name,
            "region": self.region,
            "latitude": round(self.latitude, 4),
            "longitude": round(self.longitude, 4),
            "tz_name": self.tz_name,
            "standard_meridian_deg": round(self.standard_meridian_deg, 2),
            "clock_time": self.clock_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "standard_time": self.standard_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "utc_time": self.utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "mean_solar_time": self.mean_solar_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "true_solar_time": self.true_solar_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "dst_active": self.dst_active,
            "dst_offset_seconds": self.dst_offset_seconds,
            "dst_offset_formatted": format_signed_seconds(self.dst_offset_seconds),
            "longitude_offset_seconds": round(self.longitude_offset_seconds, 2),
            "longitude_offset_formatted": format_signed_seconds(self.longitude_offset_seconds),
            "eot_seconds": round(self.eot_seconds, 2),
            "eot_formatted": format_signed_seconds(self.eot_seconds),
            "total_offset_seconds": round(self.total_offset_seconds, 2),
            "total_offset_formatted": format_signed_seconds(self.total_offset_seconds),
            "dst_note": self.dst_note,
        }


def format_signed_seconds(seconds: float) -> str:
    """Format signed seconds into human-readable '+00h 26m 08s' or '-02h 09m 32s'."""
    rounded = int(round(seconds))
    sign = "+" if rounded >= 0 else "-"
    abs_sec = abs(rounded)
    hours, rem = divmod(abs_sec, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{sign}{hours:02d}h {minutes:02d}m {secs:02d}s"
    return f"{sign}{minutes:02d}m {secs:02d}s"


def parse_birth_clock(birth_date: str | date, birth_time: str | time) -> datetime:
    """Parse birth date and birth time strictly; reject unknown birth hours."""
    if isinstance(birth_date, date) and not isinstance(birth_date, datetime):
        d_obj = birth_date
    elif isinstance(birth_date, str):
        cleaned_d = birth_date.strip()
        if not cleaned_d:
            raise ValueError("出生日期不能为空，请使用 YYYY-MM-DD 格式。")
        d_obj = date.fromisoformat(cleaned_d)
    else:
        raise TypeError("birth_date 须为 YYYY-MM-DD 字符串或 datetime.date 对象。")

    if isinstance(birth_time, time):
        t_obj = birth_time.replace(tzinfo=None)
    elif isinstance(birth_time, str):
        cleaned_t = birth_time.strip()
        if not cleaned_t or cleaned_t.lower() in {"unknown", "未知", "不详", "none", "null"}:
            raise ValueError("出生时辰未知无法排盘：请提供准确的出生小时与分钟（HH:MM）。")
        parts = cleaned_t.split(":")
        if len(parts) == 2:
            t_obj = time(int(parts[0]), int(parts[1]), 0)
        elif len(parts) == 3:
            t_obj = time(int(parts[0]), int(parts[1]), int(parts[2]))
        else:
            raise ValueError(f"时间格式无效 '{birth_time}'，请使用 HH:MM 或 HH:MM:SS。")
    else:
        raise TypeError("birth_time 须为 HH:MM 字符串或 datetime.time 对象。")

    return datetime.combine(d_obj, t_obj)


def is_prc_dst(clock_dt: datetime) -> bool:
    """Return True if a mainland China wall-clock datetime falls inside 1986-1991 DST windows."""
    window = PRC_DST_WINDOWS.get(clock_dt.year)
    if window is None:
        return False
    start_dt, end_dt = window
    return start_dt <= clock_dt < end_dt


def equation_of_time_seconds(dt_utc: datetime) -> float:
    """
    Compute astronomical Equation of Time (Apparent Solar Time - Mean Solar Time) in seconds.

    Uses Jean Meeus (Astronomical Algorithms, Ch. 28) orbital elements with +/- 0.5s precision.
    """
    jd = jd_from_utc(dt_utc)
    t_cent = (jd - 2451545.0) / 36525.0

    eps0_deg = (
        23.43929111
        - 0.013004167 * t_cent
        - 1.63889e-7 * t_cent**2
        + 5.03611e-7 * t_cent**3
    )
    eps_rad = math.radians(eps0_deg)
    y = math.tan(eps_rad / 2.0) ** 2

    l0_deg = (280.4664567 + 36000.76982779 * t_cent + 0.0003032028 * t_cent**2) % 360.0
    l0_rad = math.radians(l0_deg)

    ecc = 0.016708634 - 0.000042037 * t_cent - 0.0000001267 * t_cent**2
    m_deg = (357.5291092 + 35999.0502909 * t_cent - 0.0001536 * t_cent**2) % 360.0
    m_rad = math.radians(m_deg)

    eot_rad = (
        y * math.sin(2.0 * l0_rad)
        - 2.0 * ecc * math.sin(m_rad)
        + 4.0 * ecc * y * math.sin(m_rad) * math.cos(2.0 * l0_rad)
        - 0.5 * y**2 * math.sin(4.0 * l0_rad)
        - 1.25 * ecc**2 * math.sin(2.0 * m_rad)
    )
    return math.degrees(eot_rad) * 240.0


def _resolve_location(
    city: str | None,
    longitude: float | None,
    latitude: float | None,
    tz_name: str | None,
    utc_offset_hours: float | None,
) -> CityCoord:
    if longitude is not None:
        if not (-180.0 <= longitude <= 180.0):
            raise ValueError(f"经度超出有效范围 (-180..180): {longitude}")
        lat_val = latitude if latitude is not None else 35.0
        if not (-90.0 <= lat_val <= 90.0):
            raise ValueError(f"纬度超出有效范围 (-90..90): {latitude}")

        resolved_tz = tz_name or ("Asia/Shanghai" if 73.0 <= longitude <= 135.5 else "UTC")
        if utc_offset_hours is not None:
            std_offset = utc_offset_hours
        elif resolved_tz == "Asia/Shanghai":
            std_offset = 8.0
        else:
            std_offset = float(round(longitude / 15.0))

        is_mainland_custom = resolved_tz == "Asia/Shanghai" and (city is None or city not in {"台北", "香港", "澳门"})
        return CityCoord(
            name=city or f"自定义({longitude:.2f}°)",
            region="自定义坐标",
            lat=lat_val,
            lon=longitude,
            tz=resolved_tz,
            std_utc_offset=std_offset,
            prc_dst=is_mainland_custom,
        )

    return lookup_city(city or "北京")


def calculate_true_solar_time(
    birth_date: str | date,
    birth_time: str | time,
    city: str | None = "北京",
    *,
    longitude: float | None = None,
    latitude: float | None = None,
    tz_name: str | None = None,
    utc_offset_hours: float | None = None,
    auto_dst: bool = True,
) -> TrueSolarTimeResult:
    """
    Calculate second-precision True Solar Time from local wall-clock birth input.

    Steps:
    1. Resolve city coordinates & standard timezone meridian;
    2. Roll back 1 hour if within 1986-1991 PRC DST (or international IANA DST);
    3. Apply longitude offset relative to standard meridian (4 minutes per degree);
    4. Add astronomical Equation of Time (Meeus orbital formula) at exact birth UTC.
    """
    clock_dt = parse_birth_clock(birth_date, birth_time)
    loc = _resolve_location(city, longitude, latitude, tz_name, utc_offset_hours)
    standard_meridian = loc.std_utc_offset * 15.0

    dst_active = False
    dst_offset_seconds = 0
    dst_note = "无夏令时偏移"

    if loc.prc_dst:
        if auto_dst and is_prc_dst(clock_dt):
            dst_active = True
            dst_offset_seconds = -3600
            dst_note = f"{clock_dt.year}年中国历史夏令时生效窗口，已自动回拨 1 小时"
        standard_dt = clock_dt + timedelta(seconds=dst_offset_seconds)
        utc_dt = (standard_dt - timedelta(hours=loc.std_utc_offset)).replace(tzinfo=timezone.utc)
    else:
        # Hong Kong / Macau / Taiwan or international cities via IANA ZoneInfo when available
        resolved_via_iana = False
        if auto_dst and loc.tz != "UTC":
            try:
                zi = ZoneInfo(loc.tz)
                aware_local = clock_dt.replace(tzinfo=zi)
                actual_utc_offset_sec = int((aware_local.utcoffset() or timedelta(0)).total_seconds())
                std_utc_offset_sec = int(round(loc.std_utc_offset * 3600.0))
                dst_delta = std_utc_offset_sec - actual_utc_offset_sec
                if dst_delta != 0:
                    dst_active = True
                    dst_offset_seconds = dst_delta
                    dst_note = f"检测到时区 {loc.tz} 历史夏令时偏移，已校准 {format_signed_seconds(dst_delta)}"
                standard_dt = clock_dt + timedelta(seconds=dst_offset_seconds)
                utc_dt = aware_local.astimezone(timezone.utc)
                resolved_via_iana = True
            except ZoneInfoNotFoundError:
                resolved_via_iana = False

        if not resolved_via_iana:
            standard_dt = clock_dt
            utc_dt = (standard_dt - timedelta(hours=loc.std_utc_offset)).replace(tzinfo=timezone.utc)

        if not dst_active and loc.region in {"台湾", "香港", "澳门"} and 1986 <= clock_dt.year <= 1991:
            dst_note = f"{loc.name}在 {clock_dt.year} 年未实行大陆夏令时，保持东八区标准时"

    longitude_offset_sec = (loc.lon - standard_meridian) * 240.0
    # Equivalent exact physical invariant: LMT = UTC + longitude * 240s
    mean_solar_naive = utc_dt.replace(tzinfo=None) + timedelta(seconds=loc.lon * 240.0)
    eot_sec = equation_of_time_seconds(utc_dt)

    raw_true_solar = mean_solar_naive + timedelta(seconds=eot_sec)
    # Round to nearest whole second for deterministic display & boundary checks
    rounded_epoch_ms = round(raw_true_solar.microsecond / 1_000_000)
    true_solar_dt = raw_true_solar.replace(microsecond=0) + timedelta(seconds=rounded_epoch_ms)
    mean_solar_dt = mean_solar_naive.replace(microsecond=0) + timedelta(
        seconds=round(mean_solar_naive.microsecond / 1_000_000)
    )

    total_offset_sec = (true_solar_dt - clock_dt).total_seconds()
    return TrueSolarTimeResult(
        city_name=loc.name,
        region=loc.region,
        latitude=loc.lat,
        longitude=loc.lon,
        tz_name=loc.tz,
        standard_meridian_deg=standard_meridian,
        clock_dt=clock_dt,
        standard_dt=standard_dt,
        utc_dt=utc_dt,
        mean_solar_dt=mean_solar_dt,
        true_solar_dt=true_solar_dt,
        dst_active=dst_active,
        dst_offset_seconds=dst_offset_seconds,
        longitude_offset_seconds=longitude_offset_sec,
        eot_seconds=eot_sec,
        total_offset_seconds=total_offset_sec,
        dst_note=dst_note,
    )

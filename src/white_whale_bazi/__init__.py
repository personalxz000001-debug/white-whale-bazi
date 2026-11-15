"""White Whale Bazi (白鲸测) — Deterministic True Solar Time Bazi, Public-Domain Classical Canon, & Najia Liuyao Engine."""

from __future__ import annotations

from .bazi_chart import (
    BaziChartResult,
    LuckPillar,
    PillarDetail,
    SolarComparisonResult,
    calculate_bazi_chart,
    compare_solar_bazi,
)
from .cities_data import CITY_CATALOG, CityCoord, lookup_city, search_cities
from .classical_canon import (
    DITIANSUI_CANON,
    QIONGTONG_CANON,
    CanonMatchResult,
    match_classical_canon,
)
from .liuyao_cast import LiuyaoCastResult, cast_liuyao
from .solar_terms import resolve_solar_term_context, solar_terms_for_year
from .true_solar_time import (
    PRC_DST_WINDOWS,
    TrueSolarTimeResult,
    calculate_true_solar_time,
    equation_of_time_seconds,
)

__version__ = "0.2.0"

__all__ = [
    "__version__",
    "BaziChartResult",
    "CITY_CATALOG",
    "CanonMatchResult",
    "CityCoord",
    "DITIANSUI_CANON",
    "LiuyaoCastResult",
    "LuckPillar",
    "PRC_DST_WINDOWS",
    "PillarDetail",
    "QIONGTONG_CANON",
    "SolarComparisonResult",
    "TrueSolarTimeResult",
    "calculate_bazi_chart",
    "calculate_true_solar_time",
    "cast_liuyao",
    "compare_solar_bazi",
    "equation_of_time_seconds",
    "lookup_city",
    "match_classical_canon",
    "resolve_solar_term_context",
    "search_cities",
    "solar_terms_for_year",
]

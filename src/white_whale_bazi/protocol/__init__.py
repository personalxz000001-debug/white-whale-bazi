"""Loader helpers for open protocol JSON schemas and modern Ten Gods glossary."""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Any


@lru_cache(maxsize=4)
def load_anti_hedging_schema() -> dict[str, Any]:
    """Load the open Anti-Hedging JSON Schema protocol."""
    text = (
        resources.files("white_whale_bazi.protocol")
        .joinpath("anti_hedging_schema.json")
        .read_text(encoding="utf-8")
    )
    data: dict[str, Any] = json.loads(text)
    return data


@lru_cache(maxsize=4)
def load_modern_ten_gods_glossary() -> dict[str, Any]:
    """Load the baseline Modern Ten Gods role mapping glossary."""
    text = (
        resources.files("white_whale_bazi.protocol")
        .joinpath("modern_ten_gods_glossary.json")
        .read_text(encoding="utf-8")
    )
    data: dict[str, Any] = json.loads(text)
    return data

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
THIRD_PARTY_BACKTRADER = PROJECT_ROOT / "third_party" / "backtrader"
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default.yaml"


def ensure_backtrader_on_path() -> None:
    """Prefer the cloned Backtrader source over a globally installed package."""

    bt_path = str(THIRD_PARTY_BACKTRADER)
    if THIRD_PARTY_BACKTRADER.exists() and bt_path not in sys.path:
        sys.path.insert(0, bt_path)


def get_project_root() -> Path:
    return PROJECT_ROOT


def resolve_path(path: str | os.PathLike[str]) -> Path:
    p = Path(path)
    return p if p.is_absolute() else PROJECT_ROOT / p


def load_yaml(path: str | os.PathLike[str]) -> dict[str, Any]:
    with open(resolve_path(path), "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def deep_update(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_update(result[key], value)
        else:
            result[key] = value
    return result


def load_config(path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    config = load_yaml(DEFAULT_CONFIG_PATH)
    if path:
        config = deep_update(config, load_yaml(path))
    return config


@dataclass(frozen=True)
class DataQuery:
    exchange: str = "binance"
    market: str = "futures_um"
    symbol: str = "BTCUSDT"
    interval: str = "1h"
    start_date: str | None = None
    end_date: str | None = None

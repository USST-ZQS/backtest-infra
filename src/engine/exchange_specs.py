from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from src.settings import get_project_root, load_yaml


@dataclass(frozen=True)
class SymbolSpec:
    symbol: str
    tick_size: float | None = None
    lot_size: float | None = None
    min_qty: float | None = None
    min_notional: float | None = None
    contract_size: float = 1.0
    max_leverage: float | None = None
    maintenance_margin_rate: float | None = None


@dataclass(frozen=True)
class MarketSpec:
    market: str
    maker_fee: float = 0.0002
    taker_fee: float = 0.0005
    funding_interval_hours: int = 8
    default_leverage: float = 1.0
    max_leverage: float = 20.0
    maintenance_margin_rate: float = 0.005
    symbols: dict[str, SymbolSpec] = field(default_factory=dict)


@dataclass(frozen=True)
class ExchangeSpec:
    exchange: str
    markets: dict[str, MarketSpec]


def load_exchange_specs(path: str | Path | None = None) -> dict[str, ExchangeSpec]:
    config_path = Path(path) if path else get_project_root() / "config" / "exchanges.yaml"
    raw = load_yaml(config_path)
    exchanges: dict[str, ExchangeSpec] = {}
    for exchange, markets in raw.items():
        market_specs = {}
        for market, cfg in (markets or {}).items():
            symbols = {
                sym: SymbolSpec(symbol=sym, **spec)
                for sym, spec in (cfg.get("symbols", {}) or {}).items()
                if isinstance(spec, dict)
            }
            market_specs[market] = MarketSpec(
                market=market,
                maker_fee=float(cfg.get("maker_fee", 0.0002)),
                taker_fee=float(cfg.get("taker_fee", 0.0005)),
                funding_interval_hours=int(cfg.get("funding_interval_hours", 8)),
                default_leverage=float(cfg.get("default_leverage", 1.0)),
                max_leverage=float(cfg.get("max_leverage", 20.0)),
                maintenance_margin_rate=float(cfg.get("maintenance_margin_rate", 0.005)),
                symbols=symbols,
            )
        exchanges[exchange] = ExchangeSpec(exchange=exchange, markets=market_specs)
    return exchanges


def get_exchange_spec(exchange: str, market: str) -> MarketSpec:
    specs = load_exchange_specs()
    if exchange not in specs:
        return MarketSpec(market=market)
    return specs[exchange].markets.get(market, MarketSpec(market=market))


def get_fee_rate(exchange: str, market: str, liquidity: str = "taker") -> float:
    spec = get_exchange_spec(exchange, market)
    return spec.maker_fee if liquidity == "maker" else spec.taker_fee


def get_funding_interval(exchange: str, market: str) -> int:
    return get_exchange_spec(exchange, market).funding_interval_hours


def get_default_margin_params(exchange: str, market: str) -> dict[str, Any]:
    spec = get_exchange_spec(exchange, market)
    return {
        "default_leverage": spec.default_leverage,
        "max_leverage": spec.max_leverage,
        "maintenance_margin_rate": spec.maintenance_margin_rate,
        "funding_interval_hours": spec.funding_interval_hours,
    }

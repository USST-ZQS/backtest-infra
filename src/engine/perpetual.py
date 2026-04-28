from __future__ import annotations


def calculate_position_notional(size: float, price: float) -> float:
    return abs(float(size) * float(price))


def calculate_initial_margin(notional: float, leverage: float) -> float:
    leverage = max(float(leverage), 1e-12)
    return abs(float(notional)) / leverage


def calculate_maintenance_margin(notional: float, maintenance_margin_rate: float) -> float:
    return abs(float(notional)) * float(maintenance_margin_rate)


def calculate_unrealized_pnl(entry_price: float, mark_price: float, size: float, side: str) -> float:
    direction = 1.0 if side == "long" else -1.0
    return (float(mark_price) - float(entry_price)) * abs(float(size)) * direction


def estimate_liquidation_price(entry_price: float, leverage: float, side: str, maintenance_margin_rate: float) -> float:
    """Research approximation for cross-margin liquidation threshold."""

    entry = float(entry_price)
    lev = max(float(leverage), 1e-12)
    mmr = float(maintenance_margin_rate)
    if side == "long":
        return max(0.0, entry * (1.0 - 1.0 / lev + mmr))
    return entry * (1.0 + 1.0 / lev - mmr)


def calculate_funding_payment(position_notional: float, funding_rate: float, side: str) -> float:
    """Positive value means income, negative value means cost."""

    direction = -1.0 if side == "long" else 1.0
    return abs(float(position_notional)) * float(funding_rate) * direction


def apply_funding_to_equity(equity: float, funding_payment: float) -> float:
    return float(equity) + float(funding_payment)

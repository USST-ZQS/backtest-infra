from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt


class CryptoCommissionInfo(bt.CommInfoBase):
    """Simple percentage notional fee model for crypto markets."""

    params = (
        ("taker_fee", 0.0005),
        ("maker_fee", 0.0002),
        ("use_maker", False),
        ("stocklike", True),
        ("commtype", bt.CommInfoBase.COMM_PERC),
        ("percabs", True),
    )

    def _getcommission(self, size, price, pseudoexec):
        fee = self.p.maker_fee if self.p.use_maker else self.p.taker_fee
        return abs(size) * price * fee

    def getsize(self, price, cash):
        """Return fractional crypto quantity for a target cash amount.

        Backtrader's stock-style default truncates to an integer share count,
        which turns a 20,000 USDT target on BTC at 60,000 USDT into size 0.
        Crypto spot/perpetual markets support fractional base quantities, so
        target-percent orders must keep the decimal size.
        """
        if price <= 0:
            return 0.0
        return self.p.leverage * (cash / price)


def fee_for_exchange(config: dict, exchange: str, market: str) -> tuple[float, float]:
    fees = config.get("fees", {}).get(exchange, {}).get(market, {})
    return float(fees.get("taker_fee", 0.0005)), float(fees.get("maker_fee", 0.0002))

from __future__ import annotations

from src.settings import ensure_backtrader_on_path

ensure_backtrader_on_path()

import backtrader as bt


class CryptoPandasData(bt.feeds.PandasData):
    """PandasData feed with crypto derivatives research fields.

    Optional columns use Backtrader's autodetect mode (-1), so a dataset can
    omit funding/open-interest fields and still run.
    """

    lines = (
        "quote_volume",
        "trade_count",
        "taker_buy_base_volume",
        "taker_buy_quote_volume",
        "funding_rate",
        "open_interest",
        "open_interest_value",
        "mark_price",
        "index_price",
        "basis",
        "basis_rate",
        "return_1",
        "return_5",
        "return_20",
        "volatility_20",
        "volume_ma_20",
    )

    params = (
        ("datetime", None),
        ("open", "open"),
        ("high", "high"),
        ("low", "low"),
        ("close", "close"),
        ("volume", "volume"),
        ("openinterest", None),
        ("quote_volume", -1),
        ("trade_count", -1),
        ("taker_buy_base_volume", -1),
        ("taker_buy_quote_volume", -1),
        ("funding_rate", -1),
        ("open_interest", -1),
        ("open_interest_value", -1),
        ("mark_price", -1),
        ("index_price", -1),
        ("basis", -1),
        ("basis_rate", -1),
        ("return_1", -1),
        ("return_5", -1),
        ("return_20", -1),
        ("volatility_20", -1),
        ("volume_ma_20", -1),
    )

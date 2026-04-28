from .breakout_strategy import BreakoutStrategy
from .atr_trend_breakout import ATRTrendBreakoutStrategy
from .bollinger_mean_reversion import BollingerMeanReversionStrategy
from .crypto_rotation import CryptoRotationStrategy
from .funding_filter_strategy import FundingFilterStrategy
from .multi_factor_strategy import MultiFactorStrategy
from .rsi_mean_reversion import RSIMeanReversionStrategy
from .sma_cross import SMACrossStrategy


STRATEGY_REGISTRY = {
    "sma_cross": SMACrossStrategy,
    "rsi_mean_reversion": RSIMeanReversionStrategy,
    "breakout": BreakoutStrategy,
    "funding_filter": FundingFilterStrategy,
    "multi_factor": MultiFactorStrategy,
    "bollinger_mean_reversion": BollingerMeanReversionStrategy,
    "atr_trend_breakout": ATRTrendBreakoutStrategy,
    "crypto_rotation": CryptoRotationStrategy,
}

STRATEGY_SCHEMAS = {name: cls.PARAM_SCHEMA for name, cls in STRATEGY_REGISTRY.items() if hasattr(cls, "PARAM_SCHEMA")}

__all__ = [
    "STRATEGY_REGISTRY",
    "STRATEGY_SCHEMAS",
    "SMACrossStrategy",
    "RSIMeanReversionStrategy",
    "BreakoutStrategy",
    "FundingFilterStrategy",
    "MultiFactorStrategy",
    "BollingerMeanReversionStrategy",
    "ATRTrendBreakoutStrategy",
    "CryptoRotationStrategy",
]

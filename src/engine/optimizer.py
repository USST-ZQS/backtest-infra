from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.engine.cerebro_runner import BacktestRunner
from src.settings import get_project_root


class GridSearchOptimizer:
    def __init__(self, runner: BacktestRunner | None = None):
        self.runner = runner or BacktestRunner()

    def run(self, strategy_name: str, param_grid: dict[str, list[Any]], output_path: str | Path | None = None, **kwargs) -> pd.DataFrame:
        result = self.runner.optimize(strategy_name=strategy_name, param_grid=param_grid, **kwargs)
        if output_path is None:
            output_path = get_project_root() / "reports_output" / f"optimization_{strategy_name}.csv"
        p = Path(output_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        result.to_csv(p, index=False)
        return result

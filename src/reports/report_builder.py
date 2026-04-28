from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.reports.export_csv import export_dataframe_csv
from src.reports.export_html import build_report_html, export_html_report
from src.reports.export_parquet import export_dataframe_parquet
from src.settings import get_project_root
from src.utils.file_utils import ensure_dir, write_json


class ReportBuilder:
    def __init__(self, output_root: str | Path | None = None):
        self.output_root = Path(output_root) if output_root else get_project_root() / "reports_output"

    def save(self, result: dict[str, Any]) -> dict[str, str]:
        run_id = result.get("run_id") or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        out_dir = ensure_dir(self.output_root / run_id)
        metrics = result.get("metrics", {})
        equity_curve = pd.DataFrame(result.get("equity_curve", []))
        drawdown_curve = pd.DataFrame(result.get("drawdown_curve", []))
        trades = pd.DataFrame(result.get("trades", []))
        orders = pd.DataFrame(result.get("orders", []))
        benchmark = pd.DataFrame(result.get("benchmark", []))
        funding_records = pd.DataFrame(result.get("funding_records", []))
        liquidation_records = pd.DataFrame(result.get("liquidation_records", []))
        risk_rejections = pd.DataFrame(result.get("risk_rejections", []))

        paths = {
            "output_dir": str(out_dir),
            "metrics_json": str(write_json(metrics, out_dir / "metrics.json")),
            "config_json": str(write_json(result.get("config", {}), out_dir / "config.json")),
            "equity_csv": str(export_dataframe_csv(equity_curve, out_dir / "equity_curve.csv")),
            "equity_parquet": str(export_dataframe_parquet(equity_curve, out_dir / "equity_curve.parquet")),
            "drawdown_csv": str(export_dataframe_csv(drawdown_curve, out_dir / "drawdown_curve.csv")),
            "trades_csv": str(export_dataframe_csv(trades, out_dir / "trades.csv")),
            "trades_parquet": str(export_dataframe_parquet(trades, out_dir / "trades.parquet")),
            "orders_csv": str(export_dataframe_csv(orders, out_dir / "orders.csv")),
            "funding_csv": str(export_dataframe_csv(funding_records, out_dir / "funding_records.csv")),
            "liquidation_csv": str(export_dataframe_csv(liquidation_records, out_dir / "liquidation_records.csv")),
            "risk_rejections_csv": str(export_dataframe_csv(risk_rejections, out_dir / "risk_rejections.csv")),
        }
        if not benchmark.empty:
            paths["benchmark_csv"] = str(export_dataframe_csv(benchmark, out_dir / "benchmark.csv"))
        html = build_report_html(metrics, equity_curve, trades, result=result)
        paths["html"] = str(export_html_report(html, out_dir / "report.html"))
        write_json(paths, out_dir / "artifacts.json")
        return paths

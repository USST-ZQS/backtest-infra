from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.settings import get_project_root
from src.utils.file_utils import ensure_dir


class RunRegistry:
    """JSONL registry for successful and failed local backtest tasks."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else get_project_root() / "reports_output" / "run_registry.jsonl"
        ensure_dir(self.path.parent)

    def append(self, record: dict[str, Any]) -> None:
        item = {"created_at": datetime.now(timezone.utc).isoformat(), **record}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(item, ensure_ascii=False, default=str) + "\n")

    def list_runs(self, limit: int | None = None) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        rows = []
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        rows = sorted(rows, key=lambda x: x.get("created_at", ""), reverse=True)
        return rows[:limit] if limit else rows

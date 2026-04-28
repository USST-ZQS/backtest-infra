from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal


ParamType = Literal["int", "float", "bool", "select"]


@dataclass(frozen=True)
class StrategyParam:
    name: str
    label: str
    type: ParamType
    default: Any
    min_value: float | int | None = None
    max_value: float | int | None = None
    step: float | int | None = None
    options: list[Any] | None = None
    help: str = ""


@dataclass(frozen=True)
class StrategySchema:
    name: str
    label: str
    description: str
    params: list[StrategyParam]

    def defaults(self) -> dict[str, Any]:
        return {p.name: p.default for p in self.params}


COMMON_STAKE_PARAM = StrategyParam("stake_pct", "目标仓位比例", "float", 0.2, 0.01, 1.0, 0.01, help="每个标的的目标权益占比")


def schema_to_grid_defaults(schema: StrategySchema) -> dict[str, list[Any]]:
    grid = {}
    for p in schema.params:
        if p.type in {"int", "float"} and p.min_value is not None and p.max_value is not None:
            grid[p.name] = [p.default]
    return grid

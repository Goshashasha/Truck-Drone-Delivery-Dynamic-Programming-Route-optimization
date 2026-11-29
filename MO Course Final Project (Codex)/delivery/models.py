"""Persistable inputs and independently replayable route solutions."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
import json
import numpy as np


@dataclass
class Instance:
    id: int
    seed: int
    customers: list[dict]
    # Access index 0 is the depot; customer IDs equal their array indices.
    access_xy: list[list[float]]
    customer_xy: list[list[float]]
    access_nodes: list[int]
    truck_s: np.ndarray
    drone_out_s: np.ndarray  # access i -> actual customer j
    drone_in_s: np.ndarray  # actual customer j -> access k
    road_paths: dict[str, list[int]]
    metadata: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.customers)

    def flight(self, i: int, j: int, k: int) -> float:
        return float(self.drone_out_s[i, j] + self.drone_in_s[j, k])

    def save(self, path: Path) -> None:
        obj = asdict(self)
        for key in ["truck_s", "drone_out_s", "drone_in_s"]:
            obj[key] = obj[key].tolist()
        path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> Instance:
        obj = json.loads(path.read_text(encoding="utf-8"))
        for key in ["truck_s", "drone_out_s", "drone_in_s"]:
            obj[key] = np.asarray(obj[key], dtype=float)
        return cls(**obj)


@dataclass
class Move:
    truck: list[int]
    drone_customer: int | None = None
    launch_s: float = 0.0
    recovery_s: float = 0.0


@dataclass
class Solution:
    scenario: str
    status: str
    completion_s: float
    moves: list[Move]
    runtime_s: float = 0.0
    metadata: dict = field(default_factory=dict)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")

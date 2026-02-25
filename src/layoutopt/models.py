from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Activity:
    activity_id: str
    trade: str
    start_day: int
    end_day: int
    crew_count: int
    requires_laydown: bool
    material_source_zone: str


@dataclass(frozen=True)
class Zone:
    zone_id: str
    x: float
    y: float
    width: float
    height: float

    @property
    def centroid(self) -> tuple[float, float]:
        return (self.x + self.width / 2.0, self.y + self.height / 2.0)

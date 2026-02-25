from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, List, Tuple

from .models import Activity, Zone


@dataclass
class Evaluation:
    objective: float
    violations: int
    travel_distance: float
    relocations: int
    clash_rows: List[dict]


def manhattan_distance(zone_a: Zone, zone_b: Zone) -> float:
    ax, ay = zone_a.centroid
    bx, by = zone_b.centroid
    return abs(ax - bx) + abs(ay - by)


def active_days(activity: Activity) -> range:
    return range(activity.start_day, activity.end_day + 1)


def relocation_pairs(activities: Iterable[Activity]) -> List[Tuple[str, str]]:
    by_trade: Dict[str, List[Activity]] = defaultdict(list)
    for activity in activities:
        if activity.requires_laydown:
            by_trade[activity.trade].append(activity)

    pairs: List[Tuple[str, str]] = []
    for trade_activities in by_trade.values():
        ordered = sorted(trade_activities, key=lambda a: (a.start_day, a.activity_id))
        for i in range(1, len(ordered)):
            pairs.append((ordered[i - 1].activity_id, ordered[i].activity_id))
    return pairs


def evaluate_assignment(
    activities: List[Activity],
    zones: Dict[str, Zone],
    capacities: Dict[str, dict],
    assignment: Dict[str, str],
    violation_penalty: float = 1_000_000.0,
    relocation_weight: float = 100.0,
) -> Evaluation:
    day_zone_crews: Dict[tuple[int, str], int] = defaultdict(int)
    activity_by_id = {a.activity_id: a for a in activities}

    for activity in activities:
        zid = assignment[activity.activity_id]
        for d in active_days(activity):
            day_zone_crews[(d, zid)] += activity.crew_count

    clash_rows: List[dict] = []
    total_violations = 0
    for (day, zid), crews in sorted(day_zone_crews.items()):
        max_crews = int(capacities.get(zid, {}).get("max_crews", 0))
        if crews > max_crews:
            over = crews - max_crews
            total_violations += over
            clash_rows.append(
                {
                    "day": day,
                    "zone_id": zid,
                    "assigned_crews": crews,
                    "max_crews": max_crews,
                    "severity": round(over / max(max_crews, 1), 3),
                }
            )

    travel_distance = 0.0
    for activity in activities:
        source = zones[activity.material_source_zone]
        dest = zones[assignment[activity.activity_id]]
        travel_distance += manhattan_distance(source, dest)

    relocations = 0
    for a_id, b_id in relocation_pairs(activities):
        relocations += int(assignment[a_id] != assignment[b_id])

    objective = violation_penalty * total_violations + travel_distance + relocation_weight * relocations
    return Evaluation(
        objective=objective,
        violations=total_violations,
        travel_distance=travel_distance,
        relocations=relocations,
        clash_rows=clash_rows,
    )

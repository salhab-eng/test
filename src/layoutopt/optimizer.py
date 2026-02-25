from __future__ import annotations

import math
import random
from typing import Dict, List

from .metrics import evaluate_assignment
from .models import Activity, Zone


def baseline_greedy(
    activities: List[Activity], zones: Dict[str, Zone], capacities: Dict[str, dict]
) -> Dict[str, str]:
    """Naive baseline: assign each activity to its source zone (or first available zone)."""
    del capacities
    fallback_zone = sorted(zones)[0]
    assignment: Dict[str, str] = {}
    for activity in activities:
        assignment[activity.activity_id] = (
            activity.material_source_zone if activity.material_source_zone in zones else fallback_zone
        )
    return assignment



def _cp_sat_optimize(
    activities: List[Activity], zones: Dict[str, Zone], capacities: Dict[str, dict]
) -> Dict[str, str] | None:
    try:
        from ortools.sat.python import cp_model
    except Exception:
        return None

    model = cp_model.CpModel()
    zone_ids = sorted(zones)
    activity_ids = [a.activity_id for a in activities]
    act_idx = {a.activity_id: i for i, a in enumerate(activities)}

    x = {}
    for a in activity_ids:
        for z in zone_ids:
            x[(a, z)] = model.NewBoolVar(f"x_{a}_{z}")
        model.Add(sum(x[(a, z)] for z in zone_ids) == 1)

    violations = []
    for day in range(min(a.start_day for a in activities), max(a.end_day for a in activities) + 1):
        for zid in zone_ids:
            cap = int(capacities.get(zid, {}).get("max_crews", 0))
            load = sum(
                activities[act_idx[aid]].crew_count * x[(aid, zid)]
                for aid in activity_ids
                if activities[act_idx[aid]].start_day <= day <= activities[act_idx[aid]].end_day
            )
            over = model.NewIntVar(0, 10_000, f"over_{day}_{zid}")
            model.Add(over >= load - cap)
            violations.append(over)

    d_terms = []
    for a in activities:
        src = zones[a.material_source_zone]
        for zid in zone_ids:
            dist = int(abs(src.centroid[0] - zones[zid].centroid[0]) + abs(src.centroid[1] - zones[zid].centroid[1]))
            d_terms.append(dist * x[(a.activity_id, zid)])

    reloc_terms = []
    by_trade = {}
    for a in activities:
        if a.requires_laydown:
            by_trade.setdefault(a.trade, []).append(a)
    for t_acts in by_trade.values():
        ordered = sorted(t_acts, key=lambda a: (a.start_day, a.activity_id))
        for i in range(1, len(ordered)):
            a_prev = ordered[i - 1].activity_id
            a_cur = ordered[i].activity_id
            reloc = model.NewBoolVar(f"reloc_{a_prev}_{a_cur}")
            for zid in zone_ids:
                model.Add(x[(a_prev, zid)] - x[(a_cur, zid)] <= reloc)
                model.Add(x[(a_cur, zid)] - x[(a_prev, zid)] <= reloc)
            reloc_terms.append(reloc)

    model.Minimize(1_000_000 * sum(violations) + sum(d_terms) + 100 * sum(reloc_terms))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None

    assignment = {}
    for a in activity_ids:
        for z in zone_ids:
            if solver.Value(x[(a, z)]) == 1:
                assignment[a] = z
                break
    return assignment


def _simulated_annealing(
    activities: List[Activity], zones: Dict[str, Zone], capacities: Dict[str, dict], initial: Dict[str, str]
) -> Dict[str, str]:
    rng = random.Random(42)
    zone_ids = sorted(zones)
    current = dict(initial)
    current_eval = evaluate_assignment(activities, zones, capacities, current)
    best = dict(current)
    best_eval = current_eval

    temp = 50.0
    for step in range(4000):
        aid = rng.choice(activities).activity_id
        new_zone = rng.choice(zone_ids)
        if new_zone == current[aid]:
            continue

        candidate = dict(current)
        candidate[aid] = new_zone
        cand_eval = evaluate_assignment(activities, zones, capacities, candidate)
        delta = cand_eval.objective - current_eval.objective

        if delta <= 0 or rng.random() < math.exp(-delta / max(temp, 1e-6)):
            current = candidate
            current_eval = cand_eval
            if cand_eval.objective < best_eval.objective:
                best = dict(candidate)
                best_eval = cand_eval

        temp *= 0.999
        if step % 400 == 0:
            temp = max(temp, 1.0)

    return best


def improved_optimizer(
    activities: List[Activity], zones: Dict[str, Zone], capacities: Dict[str, dict], baseline: Dict[str, str]
) -> Dict[str, str]:
    cp_solution = _cp_sat_optimize(activities, zones, capacities)
    if cp_solution is not None:
        return cp_solution
    return _simulated_annealing(activities, zones, capacities, baseline)

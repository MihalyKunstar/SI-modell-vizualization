"""I/O and aggregation utilities for contact events."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def ensure_output_dirs(base_output_dir: Path) -> tuple[Path, Path]:
    """Create output and figures directories."""
    figures_dir = base_output_dir / "figures"
    base_output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)
    return base_output_dir, figures_dir


def _sort_undirected_pair(a_id: str, a_type: str, b_id: str, b_type: str):
    if a_id <= b_id:
        return a_id, a_type, b_id, b_type
    return b_id, b_type, a_id, a_type


def aggregate_edges(visit_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate directed event log into undirected daily edge list."""
    records = []
    for row in visit_df.itertuples(index=False):
        u_id, u_type, v_id, v_type = _sort_undirected_pair(
            row.actor_id, row.actor_type, row.target_id, row.target_type
        )
        records.append(
            {
                "run_id": row.run_id,
                "u_id": u_id,
                "u_type": u_type,
                "v_id": v_id,
                "v_type": v_type,
                "time_min": row.time_min,
            }
        )

    rec_df = pd.DataFrame(records)
    grouped = (
        rec_df.groupby(["run_id", "u_id", "u_type", "v_id", "v_type"], as_index=False)
        .agg(
            total_contact_count=("time_min", "count"),
            first_time_min=("time_min", "min"),
            last_time_min=("time_min", "max"),
        )
        .sort_values(["total_contact_count", "u_id", "v_id"], ascending=[False, True, True])
    )
    return grouped


def summarize_run(model, visit_df: pd.DataFrame, edge_df: pd.DataFrame) -> pd.DataFrame:
    """Build one-row run summary with event category counters and top nodes."""

    def count_pair(t1: str, t2: str) -> int:
        mask = (
            ((visit_df["actor_type"] == t1) & (visit_df["target_type"] == t2))
            | ((visit_df["actor_type"] == t2) & (visit_df["target_type"] == t1))
        )
        return int(mask.sum())

    degree_neighbors: dict[str, set[str]] = {}
    weighted_degree: dict[str, int] = {}

    for row in edge_df.itertuples(index=False):
        degree_neighbors.setdefault(row.u_id, set()).add(row.v_id)
        degree_neighbors.setdefault(row.v_id, set()).add(row.u_id)
        weighted_degree[row.u_id] = weighted_degree.get(row.u_id, 0) + int(row.total_contact_count)
        weighted_degree[row.v_id] = weighted_degree.get(row.v_id, 0) + int(row.total_contact_count)

    degree_map = {k: len(v) for k, v in degree_neighbors.items()}
    top5_degree = sorted(degree_map.items(), key=lambda x: (-x[1], x[0]))[:5]
    top5_weight = sorted(weighted_degree.items(), key=lambda x: (-x[1], x[0]))[:5]

    summary = {
        "run_id": model.run_id,
        "seed": model.seed,
        "N_patients": model.n_patients,
        "N_nurses": model.n_nurses,
        "N_doctors": model.n_doctors,
        "N_rooms": model.n_rooms,
        "dt_min": model.dt_min,
        "ticks_per_day": model.ticks_per_day,
        "total_events": len(visit_df),
        "unique_edges": len(edge_df),
        "total_PP_events": count_pair("patient", "patient"),
        "total_PN_events": count_pair("patient", "nurse"),
        "total_PD_events": count_pair("patient", "doctor"),
        "total_NN_events": count_pair("nurse", "nurse"),
        "total_ND_events": count_pair("nurse", "doctor"),
        "total_DD_events": count_pair("doctor", "doctor"),
        "top5_nodes_by_degree": json.dumps(top5_degree),
        "top5_nodes_by_weighted_degree": json.dumps(top5_weight),
    }

    return pd.DataFrame([summary])


def write_csv_outputs(
    visit_df: pd.DataFrame,
    edge_df: pd.DataFrame,
    summary_df: pd.DataFrame,
    output_dir: Path,
) -> dict[str, Path]:
    """Persist required CSV outputs and return their paths."""
    visit_path = output_dir / "visit_log.csv"
    edge_path = output_dir / "aggregated_edges.csv"
    summary_path = output_dir / "run_summary.csv"

    visit_df.to_csv(visit_path, index=False)
    edge_df.to_csv(edge_path, index=False)
    summary_df.to_csv(summary_path, index=False)

    return {
        "visit_log": visit_path,
        "aggregated_edges": edge_path,
        "run_summary": summary_path,
    }

"""Static visualization helpers using matplotlib + networkx."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd


ROLE_COLORS = {
    "patient": "#4C78A8",
    "nurse": "#F58518",
    "doctor": "#54A24B",
}


def plot_network(edge_df: pd.DataFrame, seed: int, output_path: Path) -> None:
    """Plot weighted contact network from aggregated edge table."""
    g = nx.Graph()

    for row in edge_df.itertuples(index=False):
        g.add_node(row.u_id, role=row.u_type)
        g.add_node(row.v_id, role=row.v_type)
        g.add_edge(row.u_id, row.v_id, weight=row.total_contact_count)

    pos = nx.spring_layout(g, seed=seed)
    node_colors = [ROLE_COLORS.get(g.nodes[n].get("role", "patient"), "gray") for n in g.nodes]
    edge_widths = [min(1 + d["weight"] * 0.15, 6) for _, _, d in g.edges(data=True)]

    plt.figure(figsize=(11, 8))
    nx.draw_networkx_nodes(g, pos, node_size=120, node_color=node_colors, alpha=0.9)
    nx.draw_networkx_edges(g, pos, width=edge_widths, alpha=0.4)
    plt.title("Hospital Contact Network (1 day aggregated)")
    plt.axis("off")
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def plot_timeseries(visit_df: pd.DataFrame, output_path: Path, ticks_per_day: int) -> None:
    """Plot 5-min tick level total, PN and PD event counts."""
    counts_total = visit_df.groupby("tick").size().reindex(range(ticks_per_day), fill_value=0)

    pn_mask = (
        ((visit_df["actor_type"] == "patient") & (visit_df["target_type"] == "nurse"))
        | ((visit_df["actor_type"] == "nurse") & (visit_df["target_type"] == "patient"))
    )
    pd_mask = (
        ((visit_df["actor_type"] == "patient") & (visit_df["target_type"] == "doctor"))
        | ((visit_df["actor_type"] == "doctor") & (visit_df["target_type"] == "patient"))
    )

    counts_pn = visit_df[pn_mask].groupby("tick").size().reindex(range(ticks_per_day), fill_value=0)
    counts_pd = visit_df[pd_mask].groupby("tick").size().reindex(range(ticks_per_day), fill_value=0)

    x = list(range(ticks_per_day))

    plt.figure(figsize=(12, 5))
    plt.plot(x, counts_total.values, label="Total events", linewidth=1.7)
    plt.plot(x, counts_pn.values, label="PN events", linewidth=1.4)
    plt.plot(x, counts_pd.values, label="PD events", linewidth=1.4)
    plt.xlabel("Tick (5 min)")
    plt.ylabel("Event count")
    plt.title("Event Time Series")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def plot_degree_hist(edge_df: pd.DataFrame, output_path: Path) -> None:
    """Histogram of weighted degree by role."""
    node_role = {}
    weighted_degree = {}

    for row in edge_df.itertuples(index=False):
        node_role[row.u_id] = row.u_type
        node_role[row.v_id] = row.v_type
        weighted_degree[row.u_id] = weighted_degree.get(row.u_id, 0) + int(row.total_contact_count)
        weighted_degree[row.v_id] = weighted_degree.get(row.v_id, 0) + int(row.total_contact_count)

    role_to_values = {"patient": [], "nurse": [], "doctor": []}
    for node_id, degree_value in weighted_degree.items():
        role = node_role.get(node_id, "patient")
        role_to_values[role].append(degree_value)

    plt.figure(figsize=(10, 6))
    bins = 15
    for role, values in role_to_values.items():
        if values:
            plt.hist(values, bins=bins, alpha=0.55, label=f"{role} weighted degree", color=ROLE_COLORS[role])
    plt.xlabel("Weighted degree (sum of contact_count)")
    plt.ylabel("Node count")
    plt.title("Weighted Degree Distribution by Role")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def generate_all_figures(
    visit_df: pd.DataFrame,
    edge_df: pd.DataFrame,
    figures_dir: Path,
    seed: int,
    ticks_per_day: int,
) -> dict[str, Path]:
    """Generate all required static PNG figures."""
    network_path = figures_dir / "network.png"
    timeseries_path = figures_dir / "timeseries.png"
    degree_hist_path = figures_dir / "degree_hist.png"

    plot_network(edge_df=edge_df, seed=seed, output_path=network_path)
    plot_timeseries(visit_df=visit_df, output_path=timeseries_path, ticks_per_day=ticks_per_day)
    plot_degree_hist(edge_df=edge_df, output_path=degree_hist_path)

    return {
        "network": network_path,
        "timeseries": timeseries_path,
        "degree_hist": degree_hist_path,
    }

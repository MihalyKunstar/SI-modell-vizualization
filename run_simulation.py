"""Entry point to run one-day hospital contact simulation and export outputs."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.io_utils import aggregate_edges, ensure_output_dirs, summarize_run, write_csv_outputs
from src.model import HospitalContactModel
from src.viz import generate_all_figures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Hospital contact simulation (no infection model)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible run")
    parser.add_argument("--run-id", type=int, default=None, help="Optional run id; otherwise timestamp-based")
    parser.add_argument("--output-dir", type=str, default="outputs", help="Output folder")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    model = HospitalContactModel(seed=args.seed, run_id=args.run_id)
    events = model.run_day()
    visit_df = pd.DataFrame(events)

    output_dir, figures_dir = ensure_output_dirs(Path(args.output_dir))

    edge_df = aggregate_edges(visit_df)
    summary_df = summarize_run(model=model, visit_df=visit_df, edge_df=edge_df)

    csv_paths = write_csv_outputs(
        visit_df=visit_df,
        edge_df=edge_df,
        summary_df=summary_df,
        output_dir=output_dir,
    )
    figure_paths = generate_all_figures(
        visit_df=visit_df,
        edge_df=edge_df,
        figures_dir=figures_dir,
        seed=args.seed,
        ticks_per_day=model.ticks_per_day,
    )

    total_events = int(summary_df.loc[0, "total_events"])
    unique_edges = int(summary_df.loc[0, "unique_edges"])

    print("Simulation finished successfully.")
    print(f"run_id: {model.run_id} | seed: {model.seed}")
    print(f"total_events: {total_events} | unique_edges: {unique_edges}")
    print("\nCSV outputs:")
    for key, path in csv_paths.items():
        print(f"- {key}: {path}")
    print("\nFigure outputs:")
    for key, path in figure_paths.items():
        print(f"- {key}: {path}")


if __name__ == "__main__":
    main()

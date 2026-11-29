"""Commands: prepare, run, demo and plot."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from .config import load_config, validate_config


def main() -> int:
    parser = argparse.ArgumentParser(description="Paired truck/drone delivery experiment")
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ["prepare", "run", "demo"]:
        item = sub.add_parser(command)
        item.add_argument("--config", default="config.json")
        item.add_argument("--output", help="New results directory")
        item.add_argument("--runs", type=int, help="Override number of instances")
        item.add_argument("--customers", type=int, help="Override customer count")
        if command != "prepare":
            item.add_argument("--resume", action="store_true", help="Verify/reuse saved solutions")
    item = sub.add_parser("plot")
    item.add_argument("--output", default="results/osm")
    item.add_argument("--config", help="Override plot styling and map count; physical data stays saved")
    args = parser.parse_args()
    try:
        from .experiment import prepare, replot, run
        if args.command == "plot":
            replot(Path(args.output), args.config)
            return 0
        cfg = load_config(args.config)
        if args.output:
            cfg["experiment"]["output_dir"] = args.output
        elif args.command == "demo":
            cfg["experiment"]["output_dir"] = "results/demo"
        if args.runs is not None:
            cfg["experiment"]["n_runs"] = args.runs
        elif args.command == "demo":
            cfg["experiment"]["n_runs"] = 3
        if args.customers is not None:
            cfg["experiment"]["n_customers"] = args.customers
        validate_config(cfg)
        if args.command == "prepare":
            prepare(cfg)
        else:
            output = run(cfg, synthetic=args.command == "demo", resume=args.resume)
            status = json.loads((output / "run_status.json").read_text(encoding="utf-8"))
            return 0 if status["complete"] else 2
        return 0
    except (ValueError, RuntimeError, OSError, ImportError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

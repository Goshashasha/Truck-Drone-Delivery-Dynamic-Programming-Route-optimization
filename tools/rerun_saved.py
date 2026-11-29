"""Recompute a saved batch offline in a new directory; never overwrite the source."""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

from delivery.config import load_config
from delivery.experiment import fingerprint, run, write_json


def rerun(source: Path, output: Path) -> Path:
    source, output = source.resolve(), output.resolve()
    if output == source or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError("Source and output must be separate, non-nested directories")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output must be a new or empty directory")
    cfg = load_config(source / "effective_config.json")
    original = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    cfg["experiment"]["output_dir"] = str(output)
    synthetic = original["source_kind"] == "synthetic"
    output.mkdir(parents=True, exist_ok=True)
    (output / "instances").mkdir(exist_ok=True)
    (output / "solutions").mkdir(exist_ok=True)
    shutil.copy2(source / "map.json", output / "map.json")
    for number in range(cfg["experiment"]["n_runs"]):
        name = f"{number:03d}.json"
        shutil.copy2(source / "instances" / name, output / "instances" / name)
    manifest = dict(original)
    manifest.update({
        "fingerprint": fingerprint(cfg, synthetic),
        "reproduced_from_fingerprint": original["fingerprint"],
        "rerun_started_utc": datetime.now(timezone.utc).isoformat(),
    })
    # Original manifest versions describe input provenance, not the rerun environment.
    import importlib.metadata
    import platform
    manifest["python"] = platform.python_version()
    manifest["packages"] = {}
    for name in ["numpy", "networkx", "matplotlib", "requests", "shapely", "pyproj", "numba", "pillow"]:
        manifest["packages"][name] = importlib.metadata.version(name)
    write_json(output / "effective_config.json", cfg)
    write_json(output / "manifest.json", manifest)
    result = run(cfg, synthetic=synthetic)
    status = json.loads((result / "run_status.json").read_text(encoding="utf-8"))
    if not status["complete"]:
        raise RuntimeError(f"Rerun incomplete; inspect {result / 'errors.log'} and plot_errors.json")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("results/experiment_03"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rerun(args.source, args.output)


if __name__ == "__main__":
    main()

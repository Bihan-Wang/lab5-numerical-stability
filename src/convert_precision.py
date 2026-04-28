from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from common import read_simple_yaml


def copy_metadata(source_dir: Path, target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "metadata.csv"
    target.write_text((source_dir / "metadata.csv").read_text(encoding="utf-8"), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    cfg = read_simple_yaml(args.config)
    source_dir = Path(cfg["features"]["reference_dir"])
    precision_root = Path(cfg["features"]["precision_root"])
    reps = np.load(source_dir / "representations.npz")["representations"].astype(np.float64)

    for precision in cfg["analysis"]["precisions"]:
        out_dir = precision_root / precision
        if precision == "float64":
            print(f"Reusing existing {precision} representations in {source_dir}")
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        copy_metadata(source_dir, out_dir)
        if precision == "float32":
            arr = reps.astype(np.float32)
            np.savez_compressed(out_dir / "representations.npz", representations=arr)
        elif precision == "float16":
            arr = reps.astype(np.float16)
            np.savez_compressed(out_dir / "representations.npz", representations=arr)
        elif precision == "int8":
            max_abs = float(np.max(np.abs(reps)))
            scale = max_abs / 127.0 if max_abs > 0 else 1.0
            quantized = np.clip(np.round(reps / scale), -127, 127).astype(np.int8)
            np.savez_compressed(out_dir / "representations.npz", representations=quantized, scale=scale)
        else:
            raise ValueError(f"Unknown precision: {precision}")
        print(f"Wrote {precision} representations to {out_dir}")


if __name__ == "__main__":
    main()

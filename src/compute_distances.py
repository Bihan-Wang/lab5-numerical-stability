from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np

from common import file_size_mb, read_csv, read_simple_yaml, write_csv, write_json


def load_representations(path: Path) -> np.ndarray:
    bundle = np.load(path)
    reps = bundle["representations"]
    if reps.dtype == np.int8:
        reps = reps.astype(np.float32) * float(bundle["scale"])
    return reps.astype(np.float64)


def cosine_distance_matrix(reps: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(reps, axis=1, keepdims=True)
    safe = np.where(norms == 0, 1.0, norms)
    normalized = reps / safe
    similarity = normalized @ normalized.T
    return 1.0 - np.clip(similarity, -1.0, 1.0)


def collect_pairs(metadata: list[dict[str, str]], distances: np.ndarray) -> list[dict]:
    rows = []
    n_items = len(metadata)
    for i in range(n_items):
        for j in range(i + 1, n_items):
            left = metadata[i]
            right = metadata[j]
            if left["word"] != right["word"]:
                continue
            same_speaker = left["speaker"] == right["speaker"]
            label = "intra" if same_speaker else "inter"
            rows.append(
                {
                    "left_id": left["item_id"],
                    "right_id": right["item_id"],
                    "word": left["word"],
                    "left_speaker": left["speaker"],
                    "right_speaker": right["speaker"],
                    "pair_type": label,
                    "distance": float(distances[i, j]),
                }
            )
    return rows


def mean_or_nan(values: list[float]) -> float:
    return float(np.mean(values)) if values else float("nan")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    cfg = read_simple_yaml(args.config)
    output_root = Path("results/distances")
    summaries = []
    reference = None

    for precision in cfg["analysis"]["precisions"]:
        feature_dir = Path(cfg["features"]["precision_root"]) / precision
        bundle_path = feature_dir / "representations.npz"
        metadata = read_csv(feature_dir / "metadata.csv")
        reps = load_representations(bundle_path)

        start = time.perf_counter()
        distances = cosine_distance_matrix(reps)
        elapsed = time.perf_counter() - start

        if precision == "float64":
            reference = distances

        precision_dir = output_root / precision
        precision_dir.mkdir(parents=True, exist_ok=True)
        np.save(precision_dir / "distance_matrix.npy", distances)
        pairs = collect_pairs(metadata, distances)
        write_csv(
            precision_dir / "pairs.csv",
            pairs,
            ["left_id", "right_id", "word", "left_speaker", "right_speaker", "pair_type", "distance"],
        )

        intra = [row["distance"] for row in pairs if row["pair_type"] == "intra"]
        inter = [row["distance"] for row in pairs if row["pair_type"] == "inter"]
        intra_mean = mean_or_nan(intra)
        inter_mean = mean_or_nan(inter)
        ratio = inter_mean / intra_mean if intra_mean and not np.isnan(intra_mean) else float("nan")

        max_abs_error = float(np.max(np.abs(distances - reference))) if reference is not None else 0.0
        mean_abs_error = float(np.mean(np.abs(distances - reference))) if reference is not None else 0.0

        summary = {
            "precision": precision,
            "n_items": len(metadata),
            "n_pairs": len(pairs),
            "n_intra_pairs": len(intra),
            "n_inter_pairs": len(inter),
            "representation_size_mb": file_size_mb(bundle_path),
            "distance_time_seconds": elapsed,
            "mean_intra_distance": intra_mean,
            "mean_inter_distance": inter_mean,
            "inter_intra_ratio": ratio,
            "mean_abs_error_vs_float64": mean_abs_error,
            "max_abs_error_vs_float64": max_abs_error,
        }
        write_json(precision_dir / "metrics.json", summary)
        summaries.append(summary)

    write_csv(
        output_root / "summary.csv",
        summaries,
        [
            "precision",
            "n_items",
            "n_pairs",
            "n_intra_pairs",
            "n_inter_pairs",
            "representation_size_mb",
            "distance_time_seconds",
            "mean_intra_distance",
            "mean_inter_distance",
            "inter_intra_ratio",
            "mean_abs_error_vs_float64",
            "max_abs_error_vs_float64",
        ],
    )
    print(f"Wrote metrics to {output_root}")


if __name__ == "__main__":
    main()

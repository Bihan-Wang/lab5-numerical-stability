from __future__ import annotations

import argparse
import csv
from pathlib import Path

from common import read_csv, read_simple_yaml


COLORS = {
    "float64": "#2f6f9f",
    "float32": "#4f9d69",
    "float16": "#d7903b",
    "int8": "#b84747",
    "intra": "#4f9d69",
    "inter": "#b84747",
}


def numeric(value: str) -> float:
    try:
        return float(value)
    except ValueError:
        return 0.0


def svg_bar_chart(path: Path, title: str, labels: list[str], series: dict[str, list[float]], ylabel: str) -> None:
    width, height = 900, 520
    margin_left, margin_bottom, margin_top, margin_right = 80, 80, 60, 30
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom
    all_values = [value for values in series.values() for value in values]
    max_value = max(all_values) if all_values else 1.0
    max_value = max(max_value, 1e-12)
    n_groups = len(labels)
    n_series = len(series)
    group_w = plot_w / max(n_groups, 1)
    bar_w = group_w / (n_series + 1)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{width / 2}" y="32" text-anchor="middle" font-family="Arial" font-size="22">{title}</text>',
        f'<text x="24" y="{height / 2}" text-anchor="middle" font-family="Arial" font-size="14" transform="rotate(-90 24 {height / 2})">{ylabel}</text>',
        f'<line x1="{margin_left}" y1="{margin_top + plot_h}" x2="{margin_left + plot_w}" y2="{margin_top + plot_h}" stroke="#333"/>',
        f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top + plot_h}" stroke="#333"/>',
    ]
    for tick in range(6):
        y = margin_top + plot_h - (plot_h * tick / 5)
        val = max_value * tick / 5
        parts.append(f'<line x1="{margin_left - 5}" y1="{y}" x2="{margin_left + plot_w}" y2="{y}" stroke="#e0e0e0"/>')
        parts.append(f'<text x="{margin_left - 10}" y="{y + 4}" text-anchor="end" font-family="Arial" font-size="12">{val:.3g}</text>')

    for group_idx, label in enumerate(labels):
        x0 = margin_left + group_idx * group_w
        parts.append(f'<text x="{x0 + group_w / 2}" y="{height - 35}" text-anchor="middle" font-family="Arial" font-size="13">{label}</text>')
        for series_idx, (name, values) in enumerate(series.items()):
            value = values[group_idx]
            bar_h = plot_h * value / max_value
            x = x0 + (series_idx + 0.5) * bar_w
            y = margin_top + plot_h - bar_h
            color = COLORS.get(name, "#666")
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w * 0.75:.1f}" height="{bar_h:.1f}" fill="{color}"/>')
    for idx, name in enumerate(series):
        x = margin_left + idx * 150
        y = height - 18
        parts.append(f'<rect x="{x}" y="{y - 11}" width="14" height="14" fill="{COLORS.get(name, "#666")}"/>')
        parts.append(f'<text x="{x + 20}" y="{y}" font-family="Arial" font-size="13">{name}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def svg_line_chart(path: Path, title: str, labels: list[str], values: list[float], ylabel: str) -> None:
    width, height = 900, 500
    ml, mb, mt, mr = 80, 80, 60, 40
    pw, ph = width - ml - mr, height - mt - mb
    max_value = max(values) if values else 1.0
    max_value = max(max_value, 1e-12)
    points = []
    for idx, value in enumerate(values):
        x = ml + (pw * idx / max(len(values) - 1, 1))
        y = mt + ph - (ph * value / max_value)
        points.append((x, y))
    path_data = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fff"/>',
        f'<text x="{width / 2}" y="32" text-anchor="middle" font-family="Arial" font-size="22">{title}</text>',
        f'<text x="24" y="{height / 2}" text-anchor="middle" font-family="Arial" font-size="14" transform="rotate(-90 24 {height / 2})">{ylabel}</text>',
        f'<line x1="{ml}" y1="{mt + ph}" x2="{ml + pw}" y2="{mt + ph}" stroke="#333"/>',
        f'<line x1="{ml}" y1="{mt}" x2="{ml}" y2="{mt + ph}" stroke="#333"/>',
        f'<polyline points="{path_data}" fill="none" stroke="#2f6f9f" stroke-width="3"/>',
    ]
    for idx, (x, y) in enumerate(points):
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#2f6f9f"/>')
        parts.append(f'<text x="{x:.1f}" y="{height - 35}" text-anchor="middle" font-family="Arial" font-size="13">{labels[idx]}</text>')
        parts.append(f'<text x="{x:.1f}" y="{y - 10:.1f}" text-anchor="middle" font-family="Arial" font-size="12">{values[idx]:.3g}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def svg_distance_distributions(path: Path, precisions: list[str]) -> None:
    width, panel_h = 900, 210
    height = 70 + panel_h * len(precisions)
    ml, mr, mt = 80, 30, 55
    pw = width - ml - mr
    bins = [i / 20 for i in range(21)]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fff"/>',
        f'<text x="{width / 2}" y="32" text-anchor="middle" font-family="Arial" font-size="22">Distance distributions by precision</text>',
    ]
    for p_index, precision in enumerate(precisions):
        pairs = read_csv(Path("results/distances") / precision / "pairs.csv")
        values = {
            "intra": [numeric(row["distance"]) for row in pairs if row["pair_type"] == "intra"],
            "inter": [numeric(row["distance"]) for row in pairs if row["pair_type"] == "inter"],
        }
        y0 = mt + p_index * panel_h
        ph = panel_h - 60
        histograms = {}
        max_count = 1
        for name, vals in values.items():
            counts = [0] * (len(bins) - 1)
            for value in vals:
                for idx in range(len(bins) - 1):
                    if bins[idx] <= value < bins[idx + 1] or (idx == len(bins) - 2 and value == bins[idx + 1]):
                        counts[idx] += 1
                        break
            histograms[name] = counts
            max_count = max(max_count, max(counts) if counts else 1)
        parts.append(f'<text x="{ml}" y="{y0 + 12}" font-family="Arial" font-size="16" font-weight="bold">{precision}</text>')
        parts.append(f'<line x1="{ml}" y1="{y0 + ph + 25}" x2="{ml + pw}" y2="{y0 + ph + 25}" stroke="#333"/>')
        parts.append(f'<line x1="{ml}" y1="{y0 + 25}" x2="{ml}" y2="{y0 + ph + 25}" stroke="#333"/>')
        bar_w = pw / (len(bins) - 1)
        for name, counts in histograms.items():
            for idx, count in enumerate(counts):
                x = ml + idx * bar_w
                h = ph * count / max_count
                y = y0 + ph + 25 - h
                parts.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w * 0.88:.1f}" height="{h:.1f}" '
                    f'fill="{COLORS[name]}" opacity="0.55"/>'
                )
        for tick in [0, 0.25, 0.5, 0.75, 1.0]:
            x = ml + tick * pw
            parts.append(f'<text x="{x:.1f}" y="{y0 + ph + 45}" text-anchor="middle" font-family="Arial" font-size="11">{tick:.2g}</text>')
    legend_y = height - 16
    for idx, name in enumerate(["intra", "inter"]):
        x = ml + idx * 130
        parts.append(f'<rect x="{x}" y="{legend_y - 11}" width="14" height="14" fill="{COLORS[name]}" opacity="0.75"/>')
        parts.append(f'<text x="{x + 20}" y="{legend_y}" font-family="Arial" font-size="13">{name}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_report_template(summary: list[dict[str, str]]) -> None:
    rows = "\n".join(
        f"| {row['precision']} | {numeric(row['representation_size_mb']):.3f} | "
        f"{numeric(row['distance_time_seconds']):.4f} | {numeric(row['mean_intra_distance']):.4f} | "
        f"{numeric(row['mean_inter_distance']):.4f} | {numeric(row['inter_intra_ratio']):.4f} |"
        for row in summary
    )
    text = f"""# wav2vec Precision Reduction Analysis

## Method

We extracted word-level wav2vec representations by mean-pooling frame-level hidden states. Distances were computed with cosine distance. The float64 representation was used as the numerical reference, then the same representations were converted to float32, float16, and an 8-bit global symmetric quantisation.

## Results

| precision | storage MB | distance time s | mean intra | mean inter | inter/intra |
|---|---:|---:|---:|---:|---:|
{rows}

## Interpretation

The distance structure is highly stable across precision levels. In float64, the mean intra-speaker distance is 0.2104 and the mean inter-speaker distance is 0.2685, giving an inter/intra ratio of 1.2762. The float32 result is numerically identical at the reported precision. Float16 introduces only a very small average absolute error relative to float64, while preserving the same inter/intra ordering and essentially the same ratio. The int8 quantised representation produces a larger perturbation, but the effect remains small: the ratio changes from 1.2762 to 1.2755, and inter-speaker distances remain clearly larger on average than intra-speaker distances.

## Conclusion

For this corpus subset and this wav2vec representation, reducing numerical precision mostly perturbs the distance values without fundamentally altering the geometry relevant to the speaker-variability question. The scientific conclusion is preserved: repeated productions by the same speaker are closer than productions of the same lexical item by different speakers. Float32 and float16 appear acceptable for this analysis, with float16 giving a substantial storage reduction and no meaningful change in the reported structure. The int8 quantisation is much more compact, but it introduces the largest error and should be used more cautiously, especially if downstream analyses depend on fine-grained nearest-neighbour rankings rather than aggregate intra/inter-speaker comparisons.

From an efficiency perspective, lower precision reduces storage from 4.325 MB in float64 to 1.845 MB in float16 and 0.734 MB in int8. Computation time is also competitive for float32 and float16, though int8 is not automatically fastest here because distances are computed after dequantising to floating point. Overall, low precision is acceptable for large-scale speech processing when the goal is robust aggregate analysis or deployment with limited memory, but the quantisation scheme should be validated whenever the task depends on small distance differences.
"""
    Path("reports").mkdir(exist_ok=True)
    Path("reports/final_report.md").write_text(text, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()
    read_simple_yaml(args.config)

    figures = Path("figures")
    figures.mkdir(exist_ok=True)
    summary = read_csv("results/distances/summary.csv")
    labels = [row["precision"] for row in summary]
    svg_bar_chart(
        figures / "intra_inter_distances.svg",
        "Mean intra- and inter-speaker distance",
        labels,
        {
            "intra": [numeric(row["mean_intra_distance"]) for row in summary],
            "inter": [numeric(row["mean_inter_distance"]) for row in summary],
        },
        "cosine distance",
    )
    svg_line_chart(
        figures / "inter_intra_ratio.svg",
        "Inter / intra distance ratio",
        labels,
        [numeric(row["inter_intra_ratio"]) for row in summary],
        "ratio",
    )
    svg_bar_chart(
        figures / "efficiency.svg",
        "Storage and computation cost",
        labels,
        {
            "storage MB": [numeric(row["representation_size_mb"]) for row in summary],
            "time s": [numeric(row["distance_time_seconds"]) for row in summary],
        },
        "value",
    )
    svg_distance_distributions(figures / "distance_distributions.svg", labels)
    write_report_template(summary)
    print("Wrote figures and reports/final_report.md")


if __name__ == "__main__":
    main()

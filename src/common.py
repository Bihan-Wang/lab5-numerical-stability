from __future__ import annotations

import csv
import json
from pathlib import Path


def read_simple_yaml(path: str | Path) -> dict:
    """Small YAML reader for the simple config used in this lab."""
    root: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root)]
    for raw_line in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line:
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        stripped = line.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if stripped.startswith("- "):
            continue
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value == "":
            new_dict: dict = {}
            parent[key] = new_dict
            stack.append((indent, new_dict))
        else:
            parent[key] = parse_scalar(value)
    # Handle the one list field in config.yaml.
    text = Path(path).read_text(encoding="utf-8").splitlines()
    precisions = []
    in_precisions = False
    for raw_line in text:
        stripped = raw_line.strip()
        if stripped == "precisions:":
            in_precisions = True
            continue
        if in_precisions and stripped.startswith("- "):
            precisions.append(stripped[2:].strip())
        elif in_precisions and stripped and not raw_line.startswith(" "):
            in_precisions = False
    if precisions:
        root.setdefault("analysis", {})["precisions"] = precisions
    return root


def parse_scalar(value: str):
    if value.isdigit():
        return int(value)
    try:
        return float(value)
    except ValueError:
        return value


def read_csv(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def read_delimited(path: str | Path, delimiter: str) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def write_csv(path: str | Path, rows: list[dict], fieldnames: list[str]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: str | Path, payload: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def file_size_mb(path: str | Path) -> float:
    return Path(path).stat().st_size / (1024 * 1024)

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from common import read_delimited, read_simple_yaml, write_csv


def read_word_intervals(path: Path) -> list[tuple[str, float, float]]:
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle, delimiter=";")
        for row in reader:
            if len(row) < 3:
                continue
            token = row[0].strip().strip('"').lower()
            rows.append((token, float(row[1]), float(row[2])))
    return rows


def find_phrase_interval(intervals: list[tuple[str, float, float]], phrase: str) -> tuple[float, float, str] | None:
    tokens = phrase.lower().split()
    if not tokens:
        return None
    words = [(token, start, end) for token, start, end in intervals if token]
    for index in range(0, len(words) - len(tokens) + 1):
        window = words[index : index + len(tokens)]
        if [token for token, _, _ in window] == tokens:
            return window[0][1], window[-1][2], " ".join(token for token, _, _ in window)
    return None


def filename_language_code(l1: str) -> str:
    return {"ru": "rus", "fr": "fra"}.get(l1.lower(), l1.lower())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    cfg = read_simple_yaml(args.config)
    speaker_metadata_csv = Path(cfg["data"]["metadata_csv"])
    occurrences_csv = Path(cfg["data"]["word_occurrences_csv"])
    corpus_dir = Path(cfg["data"]["corpus_dir"])
    manifest_csv = Path(cfg["data"]["manifest_csv"])

    speaker_rows = read_delimited(speaker_metadata_csv, ";")
    occurrence_rows = read_delimited(occurrences_csv, "\t")
    speakers = {
        row["spk"]: {
            "speaker": row["spk"],
            "l1": row["L1"],
        }
        for row in speaker_rows
    }

    rows = []
    for occurrence_row in occurrence_rows:
        phrase = occurrence_row["Word"].strip().lower()
        if phrase == "distractor":
            continue
        occurrence_ids = [
            value
            for key, value in occurrence_row.items()
            if key.startswith("occ.") and value and value.strip().isdigit()
        ]
        for speaker, info in speakers.items():
            speaker_dir = corpus_dir / speaker
            if not speaker_dir.exists():
                continue
            prefix = f"{speaker.lower()}_{filename_language_code(info['l1'])}_list1_FRcorp"
            for occurrence_id in occurrence_ids:
                stem = f"{prefix}{occurrence_id}"
                wav_path = speaker_dir / f"{stem}.wav"
                words_path = speaker_dir / f"{stem}_words.csv"
                if not wav_path.exists() or not words_path.exists():
                    continue
                match = find_phrase_interval(read_word_intervals(words_path), phrase)
                if match is None:
                    continue
                start, end, transcript = match
                rows.append(
                    {
                        "audio_path": str(wav_path),
                        "speaker": speaker,
                        "l1": info["l1"],
                        "word": phrase,
                        "recording_id": occurrence_id,
                        "segment_start": f"{start:.6f}",
                        "segment_end": f"{end:.6f}",
                        "transcript": transcript,
                    }
                )

    min_reps = int(cfg["analysis"]["min_repetitions_per_speaker_word"])
    counts = {}
    for row in rows:
        counts[(row["speaker"], row["word"])] = counts.get((row["speaker"], row["word"]), 0) + 1
    filtered = [row for row in rows if counts[(row["speaker"], row["word"])] >= min_reps]

    if not filtered:
        raise ValueError("No usable target-word segments were found.")

    for index, row in enumerate(filtered):
        row["item_id"] = f"utt_{index:05d}"

    write_csv(
        manifest_csv,
        filtered,
        ["item_id", "audio_path", "speaker", "l1", "word", "recording_id", "segment_start", "segment_end", "transcript"],
    )
    print(f"Wrote {len(filtered)} rows to {manifest_csv}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch

from common import read_csv, read_simple_yaml, write_csv


def load_audio(path: str):
    try:
        import soundfile as sf
    except ImportError as exc:
        raise ImportError("Install soundfile to read corpus audio: pip install soundfile") from exc
    waveform, sample_rate = sf.read(path)
    if waveform.ndim > 1:
        waveform = waveform.mean(axis=1)
    return waveform.astype(np.float32), sample_rate


def crop_segment(waveform: np.ndarray, sample_rate: int, start: str, end: str) -> np.ndarray:
    start_sample = max(0, int(round(float(start) * sample_rate)))
    end_sample = min(len(waveform), int(round(float(end) * sample_rate)))
    if end_sample <= start_sample:
        raise ValueError(f"Invalid segment boundaries: {start} - {end}")
    return waveform[start_sample:end_sample]


def resample_linear(waveform: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    if source_rate == target_rate:
        return waveform.astype(np.float32)
    if len(waveform) == 0:
        return waveform.astype(np.float32)
    duration = len(waveform) / source_rate
    target_length = max(1, int(round(duration * target_rate)))
    source_times = np.linspace(0.0, duration, num=len(waveform), endpoint=False)
    target_times = np.linspace(0.0, duration, num=target_length, endpoint=False)
    return np.interp(target_times, source_times, waveform).astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config.yaml")
    args = parser.parse_args()

    try:
        from transformers import Wav2Vec2Model, Wav2Vec2Processor
    except ImportError as exc:
        raise ImportError("Install transformers before extracting wav2vec features.") from exc

    cfg = read_simple_yaml(args.config)
    manifest = read_csv(cfg["data"]["manifest_csv"])
    output_dir = Path(cfg["features"]["reference_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)

    processor = Wav2Vec2Processor.from_pretrained(cfg["model"]["name"])
    model = Wav2Vec2Model.from_pretrained(cfg["model"]["name"])
    model.eval()

    vectors = []
    kept_rows = []
    with torch.no_grad():
        for index, row in enumerate(manifest, start=1):
            waveform, sample_rate = load_audio(row["audio_path"])
            waveform = crop_segment(waveform, sample_rate, row["segment_start"], row["segment_end"])
            target_rate = processor.feature_extractor.sampling_rate
            waveform = resample_linear(waveform, sample_rate, target_rate)
            inputs = processor(waveform, sampling_rate=target_rate, return_tensors="pt")
            hidden = model(**inputs).last_hidden_state.squeeze(0)
            if cfg["model"]["pooling"] != "mean":
                raise ValueError("Only mean pooling is implemented.")
            vector = hidden.mean(dim=0).cpu().numpy().astype(np.float64)
            vectors.append(vector)
            kept_rows.append(row)
            if index % 50 == 0 or index == len(manifest):
                print(f"Extracted {index}/{len(manifest)} segments")

    representations = np.vstack(vectors)
    np.savez_compressed(output_dir / "representations.npz", representations=representations)
    write_csv(
        output_dir / "metadata.csv",
        kept_rows,
        ["item_id", "audio_path", "speaker", "l1", "word", "recording_id", "segment_start", "segment_end", "transcript"],
    )
    print(f"Wrote {representations.shape} float64 vectors to {output_dir}")


if __name__ == "__main__":
    main()

# Lab 5: wav2vec Precision Reduction Analysis

This project follows the numerical stability assignment and is adapted to the original
Russian-French interference corpus layout.

## Data format

Expected raw files:

```text
data/raw/metadata_RUFR.csv
data/raw/audio/RUFRcorr.csv
data/raw/audio/wav_et_textgrids/FRcorp_textgrids_only/<speaker>/*.wav
data/raw/audio/wav_et_textgrids/FRcorp_textgrids_only/<speaker>/*_words.csv
```

`prepare_data.py` uses `RUFRcorr.csv` to select the target lexical items and the
`*_words.csv` files to crop each word/phrase segment from the corresponding wav.

## Run

Install dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Then run:

```bash
dvc repro
```

or run stages manually:

```bash
.venv/bin/python src/prepare_data.py
.venv/bin/python src/extract_features.py
.venv/bin/python src/convert_precision.py
.venv/bin/python src/compute_distances.py
.venv/bin/python src/make_plots.py
```

Final outputs:

- `results/distances/summary.csv`
- `figures/*.svg`
- `reports/final_report.md`

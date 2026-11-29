# Spotify GDPR Streaming Analyzer

Zero-dependency Python CLI tool to parse and analyze **Spotify Extended Streaming History** (`Streaming_History_Audio_*.json`) GDPR exports.

Computes **Wrapped projections**, **true skip rates**, **rewind habits (`backbtn`)**, **device breakdowns**, and **continuous listening marathons** directly from raw JSON logs without external libraries or API tokens.

* **License:** MIT

---

## How to Get Your Data

1. Open your **Spotify Account Privacy Settings** in a browser.
2. Scroll to **Download your data** and request **Extended streaming history** *(not the standard "Account data" package)*.
3. Wait for the confirmation email and download the ZIP archive containing `Streaming_History_Audio_*.json`.

---

## Requirements

* **Python 3.10+** (standard library only — no `pip install` needed).

---

## Usage

Run all reports on every `Streaming_History_Audio_*.json` file in the current directory:

    python spotify_gdpr_analyzer.py

Test immediately using the bundled dummy sample:

    python spotify_gdpr_analyzer.py --files examples/sample_history.json

### Common Commands

* **Simulate Wrapped 2026 (30s minimum stream, mid-November cutoff):**

      python spotify_gdpr_analyzer.py --dir ./export --year 2026 --mode wrapped --cutoff 11-15

* **Analyze skip graveyard & average time before skipping (Top 15):**

      python spotify_gdpr_analyzer.py --dir ./export --mode skips --top 15

* **Check most rewound tracks (`backbtn`) and `reason_end` stats:**

      python spotify_gdpr_analyzer.py --dir ./export --mode rewind

* **Reconstruct continuous listening marathons (custom 15-minute max gap):**

      python spotify_gdpr_analyzer.py --dir ./export --mode sessions --gap 900

---

## CLI Options

| Flag | Description | Default |
| :--- | :--- | :--- |
| `-f`, `--files` | One or more `Streaming_History_Audio_*.json` file paths | Auto-detect in `.` |
| `-d`, `--dir` | Directory containing `Streaming_History_Audio_*.json` files | None |
| `-m`, `--mode` | Report mode: `all`, `wrapped`, `overview`, `skips`, `rewind`, `sessions` | `all` |
| `-y`, `--year` | Filter events by year prefix (e.g. `2025`, `2026`) | All years |
| `-n`, `--top` | Number of ranked rows per table | `10` |
| `--cutoff` | Exclude events on or after `MM-DD` (e.g. `11-15`) | None |
| `--min-ms` | Minimum stream duration in milliseconds for `wrapped` mode | `30000` (30s) |
| `--gap` | Maximum pause in seconds between tracks within the same session | `600` (10m) |
| `--include-local` | Include podcasts and local files lacking `spotify_track_uri` | `False` |

---

## Privacy Note

Spotify Extended Streaming History files contain sensitive metadata (IP addresses, user agents, and timestamped activity). A `.gitignore` rule for `*.json`, `*.csv`, and `*.zip` is included — **keep your personal exports outside tracked paths** (use `!examples/sample_history.json` in `.gitignore` if you commit the sample file).

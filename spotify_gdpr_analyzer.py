#!/usr/bin/env python3
"""
Spotify Extended Streaming History (GDPR) Analyzer
Zero-dependency CLI tool to extract Wrapped projections, skip metrics,
rewind habits, platform stats, and listening marathons.
"""

import argparse
import glob
import json
import os
from collections import Counter, defaultdict
from datetime import datetime


def normalize_platform(raw: str) -> str:
    p = (raw or "unknown").lower()
    if "android" in p:
        return "Android"
    if any(k in p for k in ("ios", "iphone", "ipad")):
        return "iOS"
    if "windows" in p:
        return "Windows"
    if any(k in p for k in ("playstation", "ps4", "ps5")):
        return "PlayStation"
    if "tizen" in p:
        return "Tizen (TV)"
    if "linux" in p:
        return "Linux"
    if "mac" in p or "osx" in p:
        return "macOS"
    return raw or "Unknown"


def load_events(files: list[str], year: str | None = None, include_local: bool = False) -> list[dict]:
    events = []
    for path in files:
        if not os.path.isfile(path):
            print(f"[!] File not found: {path}")
            continue
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for entry in data:
            ts = entry.get("ts", "")
            if year and not ts.startswith(year):
                continue
            if not include_local and not entry.get("spotify_track_uri"):
                continue
            events.append(entry)
    return events


def report_wrapped(events: list[dict], top_n: int, cutoff: str | None, min_ms: int) -> None:
    artists_ms = Counter()
    tracks_plays = Counter()
    tracks_ms = Counter()
    albums_plays = Counter()
    albums_ms = Counter()

    raw_ms = 0
    filtered_ms = 0

    for x in events:
        ms = x.get("ms_played", 0)
        ts = x.get("ts", "")
        raw_ms += ms

        # Optional Wrapped cutoff (e.g. "11-15" excludes >= YYYY-11-15)
        if cutoff and len(ts) >= 10 and ts[5:10] >= cutoff:
            continue

        if ms < min_ms:
            continue

        artist = x.get("master_metadata_album_artist_name") or "Unknown"
        track = x.get("master_metadata_track_name") or "Unknown"
        album = x.get("master_metadata_album_album_name") or "Unknown"

        t_key = f"{artist} - {track}"
        a_key = f"{artist} - {album}"

        filtered_ms += ms
        artists_ms[artist] += ms
        tracks_plays[t_key] += 1
        tracks_ms[t_key] += ms
        albums_plays[a_key] += 1
        albums_ms[a_key] += ms

    print("\n" + "=" * 76)
    print(f"WRAPPED PROJECTION (min stream: {min_ms/1000:.0f}s | cutoff: {cutoff or 'none'})")
    print("=" * 76)
    print(f"Raw time      : {raw_ms / 60000:,.1f} min ({raw_ms / 3600000:,.1f} h)")
    print(f"Filtered time : {filtered_ms / 60000:,.1f} min ({filtered_ms / 3600000:,.1f} h)")

    print(f"\n--- TOP {top_n} ARTISTS ---")
    for i, (art, ms) in enumerate(artists_ms.most_common(top_n), 1):
        print(f"{i:<2} | {art[:32]:<32} | {ms / 60000:>8.1f} min")

    print(f"\n--- TOP {top_n} TRACKS (BY VALID PLAYS) ---")
    for i, (tr, plays) in enumerate(tracks_plays.most_common(top_n), 1):
        print(f"{i:<2} | {tr[:44]:<44} | {plays:>4} plays ({tracks_ms[tr] / 60000:>6.1f} min)")

    print(f"\n--- TOP {top_n} ALBUMS (BY VALID PLAYS) ---")
    for i, (alb, plays) in enumerate(albums_plays.most_common(top_n), 1):
        print(f"{i:<2} | {alb[:44]:<44} | {plays:>4} plays ({albums_ms[alb] / 60000:>6.1f} min)")


def report_overview(events: list[dict], top_n: int) -> None:
    artists_ms = Counter()
    tracks_ms = Counter()
    albums_ms = Counter()

    skip_artist = defaultdict(lambda: [0, 0])
    skip_track = defaultdict(lambda: [0, 0])
    skip_album = defaultdict(lambda: [0, 0])

    for x in events:
        ms = x.get("ms_played", 0)
        artist = x.get("master_metadata_album_artist_name") or "Unknown"
        track = x.get("master_metadata_track_name") or "Unknown"
        album = x.get("master_metadata_album_album_name") or "Unknown"

        t_key = f"{artist} - {track}"
        a_key = f"{artist} - {album}"
        is_skip = bool(x.get("skipped"))

        artists_ms[artist] += ms
        tracks_ms[t_key] += ms
        albums_ms[a_key] += ms

        skip_artist[artist][1] += 1
        skip_track[t_key][1] += 1
        skip_album[a_key][1] += 1
        if is_skip:
            skip_artist[artist][0] += 1
            skip_track[t_key][0] += 1
            skip_album[a_key][0] += 1

    print("\n" + "=" * 76)
    print("RAW OVERVIEW & SKIP RATES")
    print("=" * 76)

    print(f"\n--- TOP {top_n} ARTISTS ---")
    print(f"{'#':<3} | {'ARTIST':<30} | {'MINUTES':>8} | {'EVENTS':>7} | {'SKIP':>5}")
    print("-" * 64)
    for i, (art, ms) in enumerate(artists_ms.most_common(top_n), 1):
        sk, tot = skip_artist[art]
        perc = (sk / tot * 100) if tot else 0
        print(f"{i:<3} | {art[:30]:<30} | {ms / 60000:>8.1f} | {tot:>7} | {perc:>4.0f}%")

    print(f"\n--- TOP {top_n} TRACKS ---")
    print(f"{'#':<3} | {'TRACK':<42} | {'MINUTES':>8} | {'EVENTS':>7} | {'SKIP':>5}")
    print("-" * 76)
    for i, (tr, ms) in enumerate(tracks_ms.most_common(top_n), 1):
        sk, tot = skip_track[tr]
        perc = (sk / tot * 100) if tot else 0
        print(f"{i:<3} | {tr[:42]:<42} | {ms / 60000:>8.1f} | {tot:>7} | {perc:>4.0f}%")

    print(f"\n--- TOP {top_n} ALBUMS ---")
    print(f"{'#':<3} | {'ALBUM':<42} | {'MINUTES':>8} | {'EVENTS':>7} | {'SKIP':>5}")
    print("-" * 76)
    for i, (alb, ms) in enumerate(albums_ms.most_common(top_n), 1):
        sk, tot = skip_album[alb]
        perc = (sk / tot * 100) if tot else 0
        print(f"{i:<3} | {alb[:42]:<42} | {ms / 60000:>8.1f} | {tot:>7} | {perc:>4.0f}%")


def report_skips(events: list[dict], top_n: int, min_skips: int = 3) -> None:
    artist_skips = Counter()
    track_stats = defaultdict(lambda: {"skip": 0, "tot": 0, "ms_skip": 0})
    end_reasons = Counter()
    skips_by_year = Counter()

    total_events = len(events)
    total_skips = 0
    lost_ms = 0

    for x in events:
        ms = x.get("ms_played", 0)
        ts = x.get("ts", "")
        yr = ts[:4] if len(ts) >= 4 else "N/A"
        reason = x.get("reason_end") or "unknown"
        artist = x.get("master_metadata_album_artist_name") or "Unknown"
        track = x.get("master_metadata_track_name") or "Unknown"
        t_key = f"{artist} - {track}"

        track_stats[t_key]["tot"] += 1
        is_skip = (x.get("skipped") is True) or (reason in ("fwdbtn", "backbtn"))
        if not is_skip:
            continue

        total_skips += 1
        lost_ms += ms
        skips_by_year[yr] += 1
        artist_skips[artist] += 1
        end_reasons[reason] += 1

        track_stats[t_key]["skip"] += 1
        track_stats[t_key]["ms_skip"] += ms

    skip_pct = (total_skips / total_events * 100) if total_events else 0

    print("\n" + "=" * 76)
    print("SKIP GRAVEYARD ANALYSIS")
    print("=" * 76)
    print(f"Total tracked events : {total_events}")
    print(f"Total skips          : {total_skips} ({skip_pct:.1f}%)")
    print(f"Time before skipping : {lost_ms / 60000:.1f} min")
    if skips_by_year:
        by_yr_str = " | ".join(f"{y}: {c}" for y, c in sorted(skips_by_year.items()))
        print(f"Breakdown by year    : {by_yr_str}")

    print("\n--- SKIP END REASONS ---")
    for reason, count in end_reasons.most_common():
        print(f"  {reason:<18} : {count}")

    print(f"\n--- TOP {top_n} MOST SKIPPED ARTISTS ---")
    for i, (art, count) in enumerate(artist_skips.most_common(top_n), 1):
        print(f"{i:<2} | {art[:32]:<32} | {count:>4} skips")

    ranked_tracks = sorted(
        [(k, v) for k, v in track_stats.items() if v["skip"] >= min_skips],
        key=lambda item: item[1]["skip"],
        reverse=True,
    )

    print(f"\n--- TOP {top_n} MOST SKIPPED TRACKS (min {min_skips} skips) ---")
    print(f"{'#':<2} | {'TRACK':<42} | {'SKIP':>4} | {'% SKIP':>6} | {'AVG SEC':>7}")
    print("-" * 74)
    for i, (tr, v) in enumerate(ranked_tracks[:top_n], 1):
        perc = (v["skip"] / v["tot"]) * 100
        avg_sec = (v["ms_skip"] / v["skip"]) / 1000
        print(f"{i:<2} | {tr[:42]:<42} | {v['skip']:>4} | {perc:>5.0f}% | {avg_sec:>6.1f}s")


def report_rewind(events: list[dict], top_n: int) -> None:
    reasons = Counter()
    tracks = defaultdict(lambda: {"back": 0, "plays": 0, "ms": 0})
    total_plays = 0

    for x in events:
        ms = x.get("ms_played", 0)
        if ms <= 0:
            continue
        reason = (x.get("reason_end") or "unknown").strip()
        artist = x.get("master_metadata_album_artist_name") or "Unknown"
        track = x.get("master_metadata_track_name") or "Unknown"
        t_key = f"{artist} - {track}"

        reasons[reason] += 1
        total_plays += 1
        tracks[t_key]["plays"] += 1
        tracks[t_key]["ms"] += ms
        if reason == "backbtn":
            tracks[t_key]["back"] += 1

    print("\n" + "=" * 76)
    print("REWIND & END-REASON DISTRIBUTION")
    print("=" * 76)
    for m, c in reasons.most_common():
        perc = (c / total_plays * 100) if total_plays else 0
        print(f"  {m:<22} : {c:>5} ({perc:>4.1f}%)")

    rewound = [(k, v) for k, v in tracks.items() if v["back"] > 0]
    rewound.sort(key=lambda item: (item[1]["back"], item[1]["ms"]), reverse=True)

    print(f"\n--- TOP {top_n} MOST REWOUND TRACKS (backbtn) ---")
    print(f"{'#':<2} | {'REWIND':>6} | {'PLAYS':>6} | {'% REW':>5} | {'TRACK'}")
    print("-" * 74)
    for i, (name, v) in enumerate(rewound[:top_n], 1):
        perc = (v["back"] / v["plays"] * 100) if v["plays"] else 0
        print(f"{i:<2} | {v['back']:>6} | {v['plays']:>6} | {perc:>4.0f}% | {name[:46]}")


def report_sessions(events: list[dict], top_n: int, gap_sec: int = 600) -> None:
    timeline = []
    plat_ms = Counter()
    plat_plays = Counter()
    plat_skips = Counter()

    for x in events:
        ms = x.get("ms_played", 0)
        ts_str = x.get("ts", "")
        reason = x.get("reason_end") or "unknown"
        plat = normalize_platform(x.get("platform", ""))

        plat_ms[plat] += ms
        plat_plays[plat] += 1
        if (reason == "fwdbtn") or (reason == "endplay" and ms < 45000):
            plat_skips[plat] += 1

        try:
            dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
            artist = x.get("master_metadata_album_artist_name") or "Unknown"
            timeline.append((dt, ms, artist, plat))
        except ValueError:
            continue

    timeline.sort(key=lambda e: e[0])

    sessions = []
    if timeline:
        start_dt, cur_ms, first_art, cur_plat = timeline[0]
        last_dt = start_dt
        sess_artists = Counter({first_art: cur_ms})

        for dt, ms, art, plat in timeline[1:]:
            if (dt - last_dt).total_seconds() <= gap_sec:
                cur_ms += ms
                sess_artists[art] += ms
                last_dt = dt
            else:
                top_art = sess_artists.most_common(1)[0][0]
                sessions.append((cur_ms, start_dt.strftime("%Y-%m-%d %H:%M"), cur_plat, top_art))
                start_dt = last_dt = dt
                cur_ms = ms
                sess_artists = Counter({art: ms})
                cur_plat = plat

        top_art = sess_artists.most_common(1)[0][0]
        sessions.append((cur_ms, start_dt.strftime("%Y-%m-%d %H:%M"), cur_plat, top_art))

    sessions.sort(reverse=True)

    print("\n" + "=" * 76)
    print("PLATFORMS & LISTENING MARATHONS")
    print("=" * 76)
    print("\n--- BEHAVIOR BY PLATFORM ---")
    for plat, ms in plat_ms.most_common():
        plays = plat_plays[plat]
        skips = plat_skips[plat]
        perc = (skips / plays * 100) if plays else 0
        print(f"  {plat:<15} | {ms / 60000:>8.1f} min | {plays:>5} events | true skip: {perc:>4.1f}%")

    print(f"\n--- TOP {top_n} CONTINUOUS LISTENING MARATHONS (max gap: {gap_sec//60}m) ---")
    for i, (ms, start_str, plat, top_art) in enumerate(sessions[:top_n], 1):
        print(
            f"{i:<2} | {start_str} UTC | {ms / 3600000:>4.1f}h ({ms / 60000:>5.1f}m) | "
            f"{plat:<13} | Top: {top_art}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Analyze Spotify Extended Streaming History (GDPR JSON exports)."
    )
    parser.add_argument(
        "-f", "--files",
        nargs="+",
        help="Path(s) to Streaming_History_Audio_*.json files",
    )
    parser.add_argument(
        "-d", "--dir",
        help="Directory containing Streaming_History_Audio_*.json files",
    )
    parser.add_argument(
        "-m", "--mode",
        choices=["all", "wrapped", "overview", "skips", "rewind", "sessions"],
        default="all",
        help="Analysis report mode (default: all)",
    )
    parser.add_argument("-y", "--year", help="Filter events by year (e.g. 2025 or 2026)")
    parser.add_argument("-n", "--top", type=int, default=10, help="Number of top items to display (default: 10)")
    parser.add_argument("--cutoff", default=None, help="Wrapped cutoff MM-DD (e.g. 11-15)")
    parser.add_argument("--min-ms", type=int, default=30000, help="Minimum stream duration in ms for Wrapped mode (default: 30000)")
    parser.add_argument("--gap", type=int, default=600, help="Max pause in seconds between tracks in a session (default: 600)")
    parser.add_argument("--include-local", action="store_true", help="Include podcasts and local tracks without spotify_track_uri")

    args = parser.parse_args()

    target_files = []
    if args.files:
        target_files.extend(args.files)
    if args.dir:
        target_files.extend(sorted(glob.glob(os.path.join(args.dir, "Streaming_History_Audio_*.json"))))
    if not target_files:
        target_files = sorted(glob.glob("Streaming_History_Audio_*.json"))

    if not target_files:
        parser.error("No JSON files found. Pass --files or --dir pointing to your Spotify GDPR export.")

    events = load_events(target_files, year=args.year, include_local=args.include_local)
    if not events:
        print("No matching streaming events found.")
        return

    print(f"Loaded {len(events):,} events from {len(target_files)} file(s).")

    if args.mode in ("all", "wrapped"):
        report_wrapped(events, top_n=args.top, cutoff=args.cutoff, min_ms=args.min_ms)
    if args.mode in ("all", "overview"):
        report_overview(events, top_n=args.top)
    if args.mode in ("all", "skips"):
        report_skips(events, top_n=args.top)
    if args.mode in ("all", "rewind"):
        report_rewind(events, top_n=args.top)
    if args.mode in ("all", "sessions"):
        report_sessions(events, top_n=args.top, gap_sec=args.gap)


if __name__ == "__main__":
    main()
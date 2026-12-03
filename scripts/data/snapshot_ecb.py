"""Store a snapshot of every ECB series and compare it with the previous one (issue #43).

For each series in ``series.ALL_SERIES``: request it with its observation status, store
the snapshot under snapshots/ezb/<series>/ and compare it with the previous snapshot
(revised values, status changes, added and removed periods). Needs network. snapshots/
is ignored by git; ECB data may be shared, but snapshots stay local like other data.

Usage:
    python scripts/data/snapshot_ecb.py
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

from climate_risk_tracker.data.ecb_client import EcbError
from climate_risk_tracker.data.series import ALL_SERIES
from climate_risk_tracker.data.snapshot import (
    SNAPSHOT_DIR,
    compare_snapshots,
    format_comparison,
    list_snapshots,
    load_snapshot,
    save_snapshot,
    snapshot_time,
    take_snapshot,
)

TIME_ZONE = "Europe/Berlin"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="EZB-Reihen sichern und mit dem vorherigen Abruf vergleichen.")
    parser.add_argument("--ordner", type=Path, default=SNAPSHOT_DIR, help="Ordner für die Snapshots")
    args = parser.parse_args(argv)

    as_of = pd.Timestamp.now(tz=TIME_ZONE).floor("s")
    failed = []
    for series in ALL_SERIES:
        previous = list_snapshots(series.name, args.ordner)
        try:
            frame = take_snapshot(series)
        except EcbError as exc:
            print(f"{series.name}: Abruf fehlgeschlagen: {exc}", file=sys.stderr)
            failed.append(series.name)
            continue
        path = save_snapshot(frame, series.name, as_of, args.ordner)
        not_final = int((frame["status"].fillna("<NA>") != "A").sum())
        if previous:
            comparison = compare_snapshots(load_snapshot(previous[-1]), frame)
            print(format_comparison(series.name, comparison, snapshot_time(previous[-1]), snapshot_time(path)))
        else:
            print(f"{series.name}: erster Snapshot, noch kein Vergleich möglich")
        print(f"  {len(frame)} Werte, davon {not_final} mit Status ungleich A; gespeichert: {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

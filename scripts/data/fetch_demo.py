"""Manual check: fetch a real series from the ECB API and print it.

Usage:
    python scripts/data/fetch_demo.py
    python scripts/data/fetch_demo.py FM D.U2.EUR.4F.KR.MRR_FR.LEV 2024-01-01
        python scripts/data/fetch_demo.py CSEC M.N.U2.W0.S11.S1.N.L.LE.F3.T._Z.EUR._T.F.V.N.G_XX 2024-01
"""

import sys

from climate_risk_tracker.data.ecb_client import EcbError, fetch


def main() -> int:
    dataflow, key, start = sys.argv[1:4] if len(sys.argv) == 4 else ("FM", "D.U2.EUR.4F.KR.MRR_FR.LEV", "2024-01-01")
    try:
        df = fetch(dataflow, key, start)
    except EcbError as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    print(f"{dataflow}/{key} ab {start}: {len(df)} Beobachtungen\n")
    print(df.head(3).to_string(index=False))
    print("...")
    print(df.tail(3).to_string(index=False))
    print(f"\n{df.dtypes.to_string()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Back up every downloaded research dataset, compressed, to the Turso research_archive table
(psx-data-capture DB) so future analyses never need to re-scrape.

Each folder of per-day CSVs is stacked into ONE gzip'd CSV and saved with analysis/research_archive.py
(<=900 KB chunks, sha256-checked). Single files are saved as they are.

  python scripts/backup_research_data.py                       # everything that exists
  python scripts/backup_research_data.py --extra name=path.csv  # add more files
  python analysis/research_archive.py list                      # what is stored
  python analysis/research_archive.py load nccpl_mts_open out.csv.gz   # restore one dataset
"""
import argparse
import glob
import gzip
import io
import os
import sys
import tempfile

import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "analysis"))
import research_archive as ra  # noqa: E402

FOLDERS = {
    "nccpl_mts_open": ("data/nccpl/mts_open", "KHistocks ajax/mts_rates (NCCPL MTS open positions, per symbol/day)"),
    "nccpl_mfs_open": ("data/nccpl/mfs_open", "KHistocks ajax/mfs_rates (NCCPL MFS open positions, per symbol/day)"),
    "nccpl_fipi_lipi_sector": ("data/nccpl/fipi_lipi", "SCS FIPILIPI.aspx/loadfipisector (sector x participant, USD mn, per day)"),
    "nccpl_fipi_lipi_totals": ("data/nccpl/fipi_lipi_totals", "SCS FIPILIPI.aspx/loadfipi+loadlipi (participant x market incl. off-market, PKR, per day)"),
}


def stack(folder):
    fs = sorted(glob.glob(os.path.join(ROOT, folder, "*.csv")))
    parts = [pd.read_csv(f) for f in fs if os.path.getsize(f) > 0]
    return (pd.concat(parts, ignore_index=True), len(fs)) if parts else (None, 0)


def save_df(name, df, source, tmp):
    p = os.path.join(tmp, name + ".csv.gz")
    with gzip.open(p, "wt") as fh:
        df.to_csv(fh, index=False)
    ra.save(name, p, rows=len(df), source=source)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--extra", action="append", default=[], help="name=path[.csv|.csv.gz|.pkl] (repeatable)")
    ap.add_argument("--source", action="append", default=[], help="name=description for --extra items")
    a = ap.parse_args(argv)
    src = dict(s.split("=", 1) for s in a.source)
    tmp = tempfile.mkdtemp(prefix="research_backup_")
    done = []
    for name, (folder, source) in FOLDERS.items():
        df, n = stack(folder)
        if df is None:
            print(f"skip {name}: no files in {folder}"); continue
        d = df["date"].astype(str)
        save_df(name, df, f"{source}; {n} files; {d.min()}..{d.max()}", tmp)
        done.append((name, len(df)))
    for item in a.extra:
        name, path = item.split("=", 1)
        if not os.path.exists(path):
            print(f"skip {name}: {path} missing"); continue
        if path.endswith(".pkl"):
            df = pd.read_pickle(path)
        else:
            df = pd.read_csv(path)
        save_df(name, df, src.get(name, os.path.basename(path)), tmp)
        done.append((name, len(df)))
    print("\nbacked up:", ", ".join(f"{n} ({r:,} rows)" for n, r in done))
    ra.list_()


if __name__ == "__main__":
    main()

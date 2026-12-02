"""Compressed research-data archive in Turso (psx-data-capture DB).

Each dataset is stored as gzip'd CSV split into <=900 KB BLOB chunks in one table:
  research_archive(dataset, chunk_no, n_chunks, rows, sha256, source, created_utc, data)

  python analysis/research_archive.py save  <dataset> <file.csv.gz> --rows N --source "..."
  python analysis/research_archive.py load  <dataset> <out.csv.gz>
  python analysis/research_archive.py list
Auth: the session proxy injects the Turso token; set TURSO_TOKEN to run elsewhere.
"""
import argparse, base64, hashlib, os, sys
from datetime import datetime, timezone
import requests

DB = os.getenv("ARCHIVE_DB_URL", "https://psx-data-capture-turso202601.aws-us-east-1.turso.io")
CHUNK = 900_000
DDL = """CREATE TABLE IF NOT EXISTS research_archive (
  dataset TEXT NOT NULL, chunk_no INTEGER NOT NULL, n_chunks INTEGER NOT NULL,
  rows INTEGER, sha256 TEXT NOT NULL, source TEXT, created_utc TEXT NOT NULL,
  data BLOB NOT NULL, PRIMARY KEY (dataset, chunk_no))"""


def _exec(stmts):
    body = {"requests": [{"type": "execute", "stmt": s} for s in stmts] + [{"type": "close"}]}
    r = requests.post(DB + "/v2/pipeline", json=body, timeout=120,
                      headers={"Authorization": "Bearer " + os.getenv("TURSO_TOKEN", "proxy-injected")})
    r.raise_for_status()
    out = r.json()["results"]
    for x in out:
        if x["type"] == "error":
            raise RuntimeError(x["error"]["message"])
    return out


def _arg(v):
    if isinstance(v, bytes):
        return {"type": "blob", "base64": base64.b64encode(v).decode()}
    if v is None:
        return {"type": "null"}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    return {"type": "text", "value": str(v)}


def save(dataset, path, rows=None, source=None):
    raw = open(path, "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    parts = [raw[i:i + CHUNK] for i in range(0, len(raw), CHUNK)]
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _exec([{"sql": DDL}, {"sql": "DELETE FROM research_archive WHERE dataset = ?", "args": [_arg(dataset)]}])
    for i, p in enumerate(parts):
        _exec([{"sql": "INSERT INTO research_archive VALUES (?,?,?,?,?,?,?,?)",
                "args": [_arg(dataset), _arg(i), _arg(len(parts)), _arg(rows), _arg(sha),
                         _arg(source), _arg(now), _arg(p)]}])
    print(f"saved {dataset}: {len(raw)/1e6:.2f} MB in {len(parts)} chunks, sha256 {sha[:12]}")


def load(dataset, out):
    res = _exec([{"sql": "SELECT chunk_no, n_chunks, sha256, data FROM research_archive WHERE dataset = ? ORDER BY chunk_no",
                  "args": [_arg(dataset)]}])
    rows = res[0]["response"]["result"]["rows"]
    if not rows:
        sys.exit(f"no dataset {dataset}")
    pad = lambda s: s + "=" * (-len(s) % 4)   # Turso may return unpadded base64
    raw = b"".join(base64.b64decode(pad(r[3]["base64"])) for r in rows)
    if len(rows) != int(rows[0][1]["value"]) or hashlib.sha256(raw).hexdigest() != rows[0][2]["value"]:
        sys.exit("chunk count or checksum mismatch")
    open(out, "wb").write(raw)
    print(f"loaded {dataset} -> {out} ({len(raw)/1e6:.2f} MB, checksum ok)")


def list_():
    res = _exec([{"sql": "SELECT dataset, max(n_chunks), max(rows), round(sum(length(data))/1e6,2), max(source), max(created_utc) "
                         "FROM research_archive GROUP BY dataset ORDER BY dataset"}])
    for r in res[0]["response"]["result"]["rows"]:
        print(" | ".join(str(c.get("value")) for c in r))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["save", "load", "list"])
    ap.add_argument("dataset", nargs="?"); ap.add_argument("path", nargs="?")
    ap.add_argument("--rows", type=int); ap.add_argument("--source")
    a = ap.parse_args()
    {"save": lambda: save(a.dataset, a.path, a.rows, a.source),
     "load": lambda: load(a.dataset, a.path), "list": list_}[a.cmd]()

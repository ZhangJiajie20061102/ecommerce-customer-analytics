"""Download UCI Online Retail II (CC BY 4.0) into data/raw/.

Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii
The raw file is not committed to git; this script fetches it and
verifies the SHA-256 so a changed upstream file is noticed, not
silently analysed.
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
EXPECTED_SHA256 = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    xlsx = RAW / "online_retail_II.xlsx"
    if xlsx.exists():
        print(f"already present: {xlsx} ({xlsx.stat().st_size/1e6:.1f} MB)")
        return 0
    zip_path = RAW / "online_retail_ii.zip"
    print(f"downloading {URL} ...")
    urllib.request.urlretrieve(URL, zip_path)
    digest = sha256(zip_path)
    print(f"sha256: {digest}")
    if digest != EXPECTED_SHA256:
        print("WARNING: checksum differs from the recorded one; "
              "upstream file may have changed. Inspect before trusting results.",
              file=sys.stderr)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(RAW)
    if not xlsx.exists():
        print(f"ERROR: {xlsx} not found after unzip; contents: {list(RAW.iterdir())}",
              file=sys.stderr)
        return 1
    print(f"done: {xlsx} ({xlsx.stat().st_size/1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

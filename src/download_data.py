"""Phase 1: download the raw files and record a checksum for each.

Run:  python src/download_data.py            (skips files already present)
      python src/download_data.py --refresh  (downloads everything again)
"""
import csv
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "reports" / "data_manifest.csv"

CKAN_URL = ("https://ckan0.cf.opendata.inter.prod-toronto.ca"
            "/api/3/action/package_show")
# Environment Canada's official API. (Its website's bulk-download page is meant
# for browsers and returns a web page to scripts.)
WEATHER_URL = "https://api.weather.gc.ca/collections/climate-daily/items"

# Resource name on the portal -> file name we save it under.
TTC_FILES = {f"ttc-subway-delay-data-{y}": f"ttc_{y}.xlsx" for y in range(2018, 2025)}
TTC_FILES |= {
    "TTC Subway Delay Data since 2025.csv": "ttc_2025_onward.csv",
    "ttc-subway-delay-codes": "codes_old.xlsx",
    "Code Descriptions.csv": "codes_new.csv",
    "ttc-subway-delay-data-readme": "ttc_readme.xlsx",
}
# Environment Canada climate IDs (from its station inventory).
STATIONS = {"toronto_city": "6158355", "pearson": "6158731"}


def build_jobs():
    """Return (file name, url, params) for everything we need."""
    reply = requests.get(CKAN_URL, params={"id": "ttc-subway-delay-data"}, timeout=60)
    reply.raise_for_status()
    urls = {r["name"]: r["url"] for r in reply.json()["result"]["resources"]}
    missing = set(TTC_FILES) - set(urls)
    if missing:
        raise SystemExit(f"Not on the portal any more: {sorted(missing)}")
    jobs = [(name, urls[resource], None) for resource, name in TTC_FILES.items()]
    for label, climate_id in STATIONS.items():
        params = {"CLIMATE_IDENTIFIER": climate_id, "f": "csv", "limit": 10000,
                  "datetime": f"2018-01-01/{date.today().isoformat()}"}
        jobs.append((f"weather_{label}.csv", WEATHER_URL, params))
    return jobs


def fetch(job):
    name, url, params = job
    path = RAW / name
    if not path.exists() or "--refresh" in sys.argv:
        reply = requests.get(url, params=params, timeout=120)
        reply.raise_for_status()
        # A site can answer "200 OK" with a web page instead of data. Refuse it.
        if reply.content.lstrip()[:15].lower().startswith((b"<!doctype", b"<html")):
            raise SystemExit(f"{name}: got a web page, not data")
        path.write_bytes(reply.content)
    content = path.read_bytes()
    saved = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    return [name, url, len(content), hashlib.sha256(content).hexdigest(),
            saved.strftime("%Y-%m-%d")]


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:  # polite parallel download
        rows = sorted(pool.map(fetch, build_jobs()))
    with MANIFEST.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["file", "source", "bytes", "sha256", "downloaded_utc"])
        writer.writerows(rows)
    print(f"{len(rows)} files ready in {RAW.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

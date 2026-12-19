"""Phase 0 check: are the folders, packages and data source ready?

Run from anywhere:  python src/check_setup.py
"""
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FOLDERS = ["data/raw", "data/processed", "notebooks", "sql",
           "dashboard", "reports", "images", "src"]

CKAN_URL = ("https://ckan0.cf.opendata.inter.prod-toronto.ca"
            "/api/3/action/package_show")
DATASET_ID = "ttc-subway-delay-data"


def required_packages():
    """Read package names from requirements.txt so there is one source of truth."""
    lines = (ROOT / "requirements.txt").read_text().splitlines()
    return [line.split("==")[0].strip() for line in lines
            if line.strip() and not line.startswith("#")]


def main():
    problems = 0

    print(f"Python {sys.version.split()[0]}  ({sys.executable})")
    if sys.prefix == sys.base_prefix:
        print("  WARNING: no virtual environment is active")

    print("\nFolders")
    for folder in FOLDERS:
        ok = (ROOT / folder).is_dir()
        problems += not ok
        print(f"  {'ok     ' if ok else 'MISSING'} {folder}")

    print("\nPackages")
    for name in required_packages():
        try:
            print(f"  ok      {name} {version(name)}")
        except PackageNotFoundError:
            problems += 1
            print(f"  MISSING {name}")

    print("\nToronto Open Data")
    try:
        import requests
        response = requests.get(CKAN_URL, params={"id": DATASET_ID}, timeout=30)
        response.raise_for_status()
        dataset = response.json()["result"]
        print(f"  ok      {dataset['title']}: {len(dataset['resources'])} files listed")
    except Exception as error:  # report any failure and keep going
        problems += 1
        print(f"  FAILED  {error}")

    print("\nAll good." if problems == 0 else f"\n{problems} problem(s) to fix.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

"""Phase 7: pack the cleaned data into dashboard/data.js for the web dashboard.

Every incident is stored in 8 bytes, then compressed, so the page can filter all
190,000 rows in the browser with no server.  Run:  python src/build_dashboard.py
"""
import base64
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
LINES = ["YU", "BD", "SRT", "SHP"]  # index 0-3; anything else is stored as 4


def main():
    fact = pd.read_csv(DATA / "fact_delays.csv")
    station, code, date, weather = (pd.read_csv(DATA / f"dim_{n}.csv", keep_default_na=False)
                                    for n in ("station", "code", "date", "weather"))
    day = pd.Series(range(len(date)), index=date["date_key"])
    rows = np.empty(len(fact), dtype=[("day", "<u2"), ("delay", "<u2"), ("hour", "u1"),
                                      ("station", "u1"), ("code", "u1"), ("line", "u1")])
    rows["day"] = fact["date_key"].map(day)
    rows["delay"] = fact["delay_min"]
    rows["hour"] = fact["hour"]
    rows["station"] = fact["station_key"] - 1
    rows["code"] = fact["code_key"] - 1
    rows["line"] = fact["line"].map({l: i for i, l in enumerate(LINES)}).fillna(4)
    assert int(rows["delay"].sum()) == int(fact["delay_min"].sum())

    categories = (fact.merge(code, on="code_key").groupby("category")["delay_min"].sum()
                  .sort_values(ascending=False).index.tolist())
    types = ["Normal", "Light snow (0.2-5 cm)", "Heavy rain (20+ mm)", "Heavy snow (5+ cm)",
             "Extreme cold (-15C or below)", "Extreme heat (31C or above)", "Unknown"]
    meta = {
        "start": date["date"].iloc[0], "end": date["date"].iloc[-1], "rows": len(rows),
        "stations": [n if t == "Station" else None
                     for n, t in zip(station["station_name"], station["location_type"])],
        "codes": [[c, d, categories.index(k)] for c, d, k in
                  zip(code["code"], code["description"], code["category"])],
        "categories": categories, "weatherTypes": types,
        "weather": [types.index(w) for w in weather["weather_type"]],
    }
    packed = base64.b64encode(gzip.compress(rows.tobytes(), 9)).decode()
    out = ROOT / "dashboard/data.js"
    out.write_text(f"window.TTC_META={json.dumps(meta, separators=(',', ':'))};\n"
                   f'window.TTC_ROWS="{packed}";\n')
    print(f"{len(rows):,} incidents packed into dashboard/data.js ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()

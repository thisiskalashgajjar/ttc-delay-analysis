"""Phase 3: clean the data, build the star schema and log every change.

Run src/audit.py first, then:  python src/clean.py

Writes data/processed/{fact_delays,dim_station,dim_code,dim_date,dim_weather}.csv
       reports/cleaning_log.md, reports/station_mapping.csv, reports/code_categories.csv
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from rapidfuzz import fuzz, process

from audit import COLUMNS, load_codes, table

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT, REPORTS = ROOT / "data/raw", ROOT / "data/processed", ROOT / "reports"

# ---------------------------------------------------------------- stations
# Official name -> lines that serve it. Interchanges are one physical station.
LINE_1 = ("Finch|North York Centre|York Mills|Lawrence|Eglinton|Davisville|St Clair|"
          "Summerhill|Rosedale|Wellesley|College|TMU (Dundas)|Queen|King|Union|St Andrew|"
          "Osgoode|St Patrick|Queen's Park|Museum|Dupont|St Clair West|"
          "Cedarvale (Eglinton West)|Glencairn|Lawrence West|Yorkdale|Wilson|Sheppard West|"
          "Downsview Park|Finch West|York University|Pioneer Village|Highway 407|"
          "Vaughan Metropolitan Centre").split("|")
LINE_2 = ("Kipling|Islington|Royal York|Old Mill|Jane|Runnymede|High Park|Keele|Dundas West|"
          "Lansdowne|Dufferin|Ossington|Christie|Bathurst|Bay|Sherbourne|Castle Frank|"
          "Broadview|Chester|Pape|Donlands|Greenwood|Coxwell|Woodbine|Main Street|"
          "Victoria Park|Warden").split("|")
LINE_3 = "Lawrence East|Ellesmere|Midland|Scarborough Centre|McCowan".split("|")
LINE_4 = "Bayview|Bessarion|Leslie|Don Mills".split("|")
STATION_LINES = ({s: "YU" for s in LINE_1} | {s: "BD" for s in LINE_2} |
                 {s: "SRT" for s in LINE_3} | {s: "SHP" for s in LINE_4} |
                 {"Bloor-Yonge": "YU/BD", "St George": "YU/BD", "Spadina": "YU/BD",
                  "Sheppard-Yonge": "YU/SHP", "Kennedy": "BD/SRT"})

# Spellings seen in the data that differ from the official name.
ALIASES = {
    "BLOOR": "Bloor-Yonge", "YONGE BD": "Bloor-Yonge", "YONGE AND BLOOR": "Bloor-Yonge",
    "YONGE-BLOOR": "Bloor-Yonge", "YONGE STATION": "Bloor-Yonge", "BLOOR-YONGE": "Bloor-Yonge",
    "SHEPPARD": "Sheppard-Yonge", "YONGE SHP": "Sheppard-Yonge",
    "YONGE SHEP": "Sheppard-Yonge", "YONGE-SHEPPARD": "Sheppard-Yonge",
    "DUNDAS": "TMU (Dundas)", "TMU": "TMU (Dundas)",
    "EGLINTON WEST": "Cedarvale (Eglinton West)", "CEDARVALE": "Cedarvale (Eglinton West)",
    "VMC": "Vaughan Metropolitan Centre", "VAUGHAN MC": "Vaughan Metropolitan Centre",
    "VAUGHAN": "Vaughan Metropolitan Centre",
    "NORTH YORK CTR": "North York Centre", "NORTH YORK CENTRE": "North York Centre",
    "SCARBOROUGH CTR": "Scarborough Centre", "SCARB CTR": "Scarborough Centre",
    "QUEENS PARK": "Queen's Park", "DUNDAS WES": "Dundas West", "SHEPPARD WE": "Sheppard West",
    "LAWRENCE SRT": "Lawrence East", "MAIN ST": "Main Street", "HWY 407": "Highway 407",
}
LOOKUP = {name.upper(): name for name in STATION_LINES
          if "(" not in name} | ALIASES
# Longest first, so DUNDAS WEST is found before DUNDAS.
NAME_PATTERN = re.compile(r"(?<![A-Z])(" + "|".join(
    re.escape(k) for k in sorted(LOOKUP, key=len, reverse=True)) + r")(?![A-Z'])")
LINE_WIDE = re.compile(
    r"SUBWAY$|SUBWAY CLOSURE|\bLINE\b|\bLINES\b|YONGE.{0,3}UNIV|BLOOR.{1,3}DANF|"
    r"RAPID TRAN|TORONTO TRANSIT|SYSTEM|CLOSURE|SCARBOROUGH (S?RT|RA)|^YUS?\b|^BD\b|^SRT\b|^ALL\b|TERRITORY|TRANSIT CONTROL")
FACILITY = re.compile(
    r"\bYARD|CAR ?HOUSE|HOSTLER|BUILD.?UP|\bSHOPS?\b|PORTAL|\bWYE\b|DIVISION|BUI?LD?ING|BLDG|"
    r"\bTAIL|CENTRE TR|SUBSTATION|\bEE\b|EMERGENCY|^\d{2,}|MCBRIEN|THEATRE|POCKET|STRUCTURE|"
    r"HOSLTER|BUID.UP|GARAGE|COMPLEX|COMPEX|TRAINING|GATEHOUSE|TRACK AND|TRACK TRAI|SIGNALS OFFI|"
    r"PARKING LOT|SUB STATION|INTERLOCKING")
# Places that contain a station's name but are somewhere else (found in manual review).
NOT_A_STATION = re.compile(r"QUEEN'?S?'? QUAY|BRUNSWICK|ABERFOYLE|VIA ?DUCT|EXHIBITION")


def classify_station(raw):
    """Return (station or None, location type, how it was matched)."""
    text = re.sub(r"\s+", " ", raw.upper().replace("ST.", "ST ")).strip()
    if LINE_WIDE.search(text):
        return None, "Line-wide", "rule"
    if FACILITY.search(text):
        return None, "Yard or facility", "rule"
    if NOT_A_STATION.search(text):
        return None, "Unknown", "manual exclusion"
    # "UNION STATION (TO KING" is AT Union; the bracket only gives direction.
    main = re.split(r"\(|TOWARD", text)[0]
    found = [LOOKUP[m] for m in NAME_PATTERN.findall(main)]
    # "HIGH PARK AND LANSDOWN": the second station was cut off by the field length.
    tail = re.split(r" AND | - ", main)[-1].strip()
    cut_off = len(tail) >= 5 and any(k.startswith(tail) and LOOKUP[k] not in found
                                     for k in LOOKUP)
    if len(set(found)) > 1 or (found and cut_off) or (found and re.search(r"\sTO(\s|$)", main)):
        return None, "Between stations", "rule"
    if found:
        exact = re.sub(r" (STATIO?N?|STN)$", "", main.strip())
        exact = re.sub(r" (BD|YUS?|SRT|SHP)$", "", exact) if exact not in LOOKUP else exact
        return found[0], "Station", "exact" if exact in LOOKUP else "name inside text"
    # Fuzzy match only what is left, and only when very close.
    stem = re.sub(r"\b(STATION?|STN|STAITON|BD|YUS?|SRT|SHP)\b", "", main).strip(" -")
    best = process.extractOne(stem, list(LOOKUP), scorer=fuzz.ratio, score_cutoff=84)
    if best and len(stem) >= 4:
        return LOOKUP[best[0]], "Station", f"fuzzy {best[1]:.0f}"
    return None, "Unknown", "no match"


# ---------------------------------------------------------------- lines
def classify_line(raw):
    """Map a raw Line value to YU, BD, SHP, SRT, MULTI, OTHER or UNKNOWN."""
    if pd.isna(raw):
        return "UNKNOWN"
    text = raw.upper().strip()
    if re.match(r"^\d{2,3} [A-Z]", text):       # "29 DUFFERIN" is a bus or streetcar route
        return "OTHER"
    hits = set()
    if re.search(r"YU|\bY/|ONGE|LINE ?1", text):
        hits.add("YU")
    if re.search(r"BD|B/D|/DB|BLOOR|\bBL$|DANF|LINE ?2|1/2", text):
        hits.add("BD")
    if re.search(r"SHP|SHEP", text):
        hits.add("SHP")
    if re.search(r"^S?RT$", text):
        hits.add("SRT")
    if len(hits) > 1:
        return "MULTI"
    return hits.pop() if hits else "UNKNOWN"


# ---------------------------------------------------------------- causes
# First match wins. SRT codes are the subway codes with R as the second letter.
CATEGORY_RULES = [
    ("Weather", r"M[UR]WEA|PUTIS|PUSIS|T[UR]ST"),
    ("Person at Track Level", r"S[UR]UT|M[UR]PR1"),
    ("Injury & Illness", r"MUI|MUIRS?|MUIS|MRUIR?|PUMEL|PUMST|PREL|PRST"),
    ("Passenger Alarms & Doors",
     r"M[UR]PAA|S[UR]EAS|M[UR]DD?|M[UR]SAN"),
    # SUO is "Passenger Other" in the old lookup but "Security Other" in the new one.
    ("Security & Disorder", r"S[UR].+"),
    ("Fire & Smoke", r"M[UR]PL[ABC]|M[UR]FS"),
    ("Vehicle & Equipment", r"E[UR].+"),
    ("Signals & Communications",
     r"MUATC|PUATC|PUOPO|PUS.+|PUC.+|PUDCS|PRS.*|PRTST|PRO|MRTO|PUTSC|PUTTC"),
    ("Track, Power & Facilities",
     r"PUT.+|PUE.+|PRW|PUMO|PUFA|MRSTM|MUEC|MUPF|MUODC"),
    ("Staff & Operations",
     r"T[UR].+|M[UR]NOA|M[UR]ESA|MUTO|MUTD|M[UR]CL|M[UR]IE|MUWR|MUNCA|MUCSA|M[UR]LD"),
]


def categorize(code):
    for category, pattern in CATEGORY_RULES:
        if re.fullmatch(pattern, code):
            return category
    return "Other / Unclassified"


# ---------------------------------------------------------------- weather
def load_weather():
    """Pearson daily weather, with gaps filled from Toronto City and flagged."""
    names = {"MAX_TEMPERATURE": "max_temp_c", "MIN_TEMPERATURE": "min_temp_c",
             "TOTAL_PRECIPITATION": "precip_mm", "TOTAL_RAIN": "rain_mm",
             "TOTAL_SNOW": "snow_cm", "SNOW_ON_GROUND": "snow_on_ground_cm"}

    def read(label):
        frame = pd.read_csv(RAW / f"weather_{label}.csv")
        frame["date"] = pd.to_datetime(frame["LOCAL_DATE"]).dt.normalize()
        return frame.set_index("date").rename(columns=names)[list(names.values())]

    pearson, city = read("pearson"), read("toronto_city")
    weather = pearson.fillna(city[["max_temp_c", "min_temp_c", "precip_mm"]])
    weather["filled_from_city"] = (pearson.isna() & weather.notna()).any(axis=1).astype(int)
    # One label per day, most disruptive first. Thresholds are our own choice.
    weather["weather_type"] = np.select(
        [weather["snow_cm"] >= 5, weather["min_temp_c"] <= -15, weather["rain_mm"] >= 20,
         weather["snow_cm"] >= 0.2, weather["max_temp_c"] >= 31],
        ["Heavy snow (5+ cm)", "Extreme cold (-15C or below)", "Heavy rain (20+ mm)",
         "Light snow (0.2-5 cm)", "Extreme heat (31C or above)"], "Normal")
    # Without temperatures we cannot call a day normal.
    weather.loc[weather[["min_temp_c", "max_temp_c", "precip_mm"]].isna().any(axis=1) &
                weather["weather_type"].eq("Normal"), "weather_type"] = "Unknown"
    return weather


def main():
    df = pd.read_csv(OUT / "combined_raw.csv", parse_dates=["Date"],
                     dtype={"Time": str, "Line": str, "Bound": str}, low_memory=False)
    log = []

    def note(step, rows, why):
        log.append({"step": step, "rows affected": f"{int(rows):,}", "reason": why})

    note("Start: combined raw rows", len(df), "From src/audit.py")

    # 1. Exact duplicates
    dup = df[COLUMNS].duplicated()
    df = df[~dup].copy()
    note("Dropped exact duplicate rows", dup.sum(),
         "All 10 fields match, including minute and vehicle, so a double entry is the "
         "most likely explanation")

    # 2. Text tidy
    df["Code"] = df["Code"].str.strip().str.upper()

    # 3. Stations
    names = df["Station"].value_counts()
    mapping = pd.DataFrame([(raw, *classify_station(raw), n) for raw, n in names.items()],
                           columns=["raw_value", "station", "location_type", "method", "rows"])
    mapping.to_csv(REPORTS / "station_mapping.csv", index=False)
    df = df.merge(mapping[["raw_value", "station", "location_type", "method"]],
                  left_on="Station", right_on="raw_value", how="left")
    for kind, n in df["location_type"].value_counts().items():
        note(f"Location classified: {kind}", n,
             {"Station": f"{df['Station'].nunique():,} raw spellings reduced to "
                         f"{df['station'].nunique()} stations",
              "Line-wide": "Names a whole line, not a place",
              "Between stations": "A range; assigning it to one end would be a guess",
              "Yard or facility": "Not a passenger station",
              "Unknown": "No confident match; kept, but not in station rankings"}[kind])
    fuzzy = df["method"].str.startswith("fuzzy")
    note("...of which matched by fuzzy matching", fuzzy.sum(),
         "Score of 84+; every pair is listed in station_mapping.csv for review")

    # 4. Lines
    df["line"] = df["Line"].map(classify_line)
    changed = df["Line"].notna() & df["line"].ne(df["Line"])
    note("Standardized Line values", changed.sum(),
         "Spelling variants mapped to YU/BD/SHP/SRT; rows naming 2+ lines become MULTI "
         "because splitting them would double-count minutes")
    only_line = df["station"].map(STATION_LINES)
    can_infer = df["line"].eq("UNKNOWN") & only_line.isin(["YU", "BD", "SHP", "SRT"])
    df["line_inferred"] = can_infer.astype(int)
    df.loc[can_infer, "line"] = only_line[can_infer]
    note("Inferred a missing Line from the station", can_infer.sum(),
         "Only where one line serves the station; flagged in line_inferred")
    note("Line still unknown or a surface route", df["line"].isin(["UNKNOWN", "OTHER"]).sum(),
         "Kept in system totals, left out of line comparisons")
    clash = (only_line.isin(["YU", "BD", "SHP", "SRT"]) & df["line"].isin(["YU", "BD", "SHP", "SRT"])
             & only_line.ne(df["line"]))
    note("Line disagrees with the station (left as recorded)", clash.sum(),
         "We cannot tell which field is wrong, so neither is changed")

    # 5. Bound
    df["bound"] = df["Bound"].where(df["Bound"].isin(list("NSEWB")), "Unknown")
    note("Set blank or invalid Bound to Unknown", df["bound"].eq("Unknown").sum(),
         "Often legitimately blank (station incidents). B (both) is kept")

    # 6. Date and time
    df["occurred_at"] = pd.to_datetime(df["Date"].dt.strftime("%Y-%m-%d") + " " + df["Time"],
                                       format="%Y-%m-%d %H:%M")
    when = df["occurred_at"].dt
    wrong_day = df["Day"].str.strip().ne(when.day_name())
    note("Recalculated weekday from Date", wrong_day.sum(), "Day text disagreed with the date")
    df["hour"] = when.hour
    weekday = when.day_of_week < 5
    df["is_rush_hour"] = (weekday & df["hour"].isin([6, 7, 8, 15, 16, 17, 18])).astype(int)
    note("Flagged rush hour", df["is_rush_hour"].sum(),
         "Weekdays 6:00-8:59 and 15:00-18:59. Holidays are not excluded")

    # 7. Delay minutes
    df = df.rename(columns={"Min Delay": "delay_min", "Min Gap": "gap_min",
                            "Vehicle": "vehicle", "Code": "code"})
    df["has_delay"] = (df["delay_min"] > 0).astype(int)
    note("Zero-minute rows kept, flagged has_delay = 0", (df["has_delay"] == 0).sum(),
         "Real incidents that did not hold up service. They count as incidents but are "
         "left out of average/median duration, which they would drag toward zero")
    positive = df.loc[df["has_delay"] == 1, "delay_min"]
    q1, q3 = positive.quantile([.25, .75])
    fence = q3 + 1.5 * (q3 - q1)
    df["is_outlier"] = (df["delay_min"] > fence).astype(int)
    df["delay_min_capped"] = df["delay_min"].clip(upper=int(fence))
    share = df.loc[df["is_outlier"] == 1, "delay_min"].sum() / df["delay_min"].sum()
    note(f"Flagged outliers above {fence:g} minutes (IQR rule)", df["is_outlier"].sum(),
         f"NOT deleted: they are real events holding {share:.0%} of all delay minutes. "
         "delay_min_capped allows sensitivity checks")

    # 8. Codes
    codes, _, _ = load_codes()
    used = df.groupby("code").agg(incidents=("code", "size"), delay_minutes=("delay_min", "sum"))
    dim_code = used.reset_index().merge(codes, on="code", how="left")
    note("Codes with no description in either lookup",
         dim_code.loc[dim_code["description"].isna(), "incidents"].sum(),
         "Labelled 'Not in lookup' rather than guessed")
    dim_code["description"] = dim_code["description"].fillna("Not in lookup")
    dim_code["category"] = dim_code["code"].map(categorize)
    dim_code.loc[dim_code["description"].eq("Not in lookup"), "category"] = "Other / Unclassified"
    dim_code.sort_values(["category", "delay_minutes"], ascending=[True, False])[
        ["category", "code", "description", "incidents", "delay_minutes"]
    ].to_csv(REPORTS / "code_categories.csv", index=False)
    note(f"Grouped {len(dim_code)} codes into {dim_code['category'].nunique()} categories",
         len(df), "Full mapping in code_categories.csv")

    # 9. Dimensions with integer keys
    dim_station = pd.DataFrame(
        [(s, "Station", l, int("/" in l)) for s, l in sorted(STATION_LINES.items())] +
        [(k, k, "", 0) for k in ["Between stations", "Line-wide", "Yard or facility", "Unknown"]],
        columns=["station_name", "location_type", "lines_served", "is_interchange"])
    dim_station.insert(0, "station_key", range(1, len(dim_station) + 1))
    dim_code.insert(0, "code_key", range(1, len(dim_code) + 1))

    days = pd.DataFrame({"date": pd.date_range(df["Date"].min(), df["Date"].max())})
    d = days["date"].dt
    days.insert(0, "date_key", d.strftime("%Y%m%d").astype(int))
    days["year"], days["quarter"], days["month"] = d.year, d.quarter, d.month
    days["month_name"] = d.strftime("%b")
    days["year_month"] = d.strftime("%Y-%m")
    days["weekday_num"], days["weekday"] = d.day_of_week + 1, d.day_name()
    days["is_weekend"] = (d.day_of_week >= 5).astype(int)
    days["season"] = d.month.map({12: "Winter", 1: "Winter", 2: "Winter", 3: "Spring",
                                  4: "Spring", 5: "Spring", 6: "Summer", 7: "Summer",
                                  8: "Summer", 9: "Fall", 10: "Fall", 11: "Fall"})
    weather = load_weather().reindex(days["date"]).reset_index()
    weather.insert(0, "date_key", days["date_key"])
    note("Days of weather joined", len(weather),
         f"{int(weather['filled_from_city'].sum())} days filled from Toronto City, "
         f"{int(weather['weather_type'].eq('Unknown').sum())} left Unknown")

    # 10. Fact table
    station_name = df["station"].fillna(df["location_type"])
    df["station_key"] = station_name.map(dim_station.set_index("station_name")["station_key"])
    df["code_key"] = df["code"].map(dim_code.set_index("code")["code_key"])
    df["date_key"] = df["Date"].dt.strftime("%Y%m%d").astype(int)
    df = df.sort_values("occurred_at", kind="stable").reset_index(drop=True)
    df.insert(0, "delay_id", df.index + 1)
    fact = df[["delay_id", "date_key", "station_key", "code_key", "occurred_at", "hour", "line",
               "line_inferred", "bound", "vehicle", "delay_min", "delay_min_capped", "gap_min",
               "has_delay", "is_outlier", "is_rush_hour"]]
    note("End: rows in fact_delays", len(fact), "")

    # Checks: stop rather than export something wrong.
    assert fact.notna().all().all(), "null in fact table"
    assert set(fact["date_key"]) <= set(days["date_key"])
    assert len(fact) == len(dup) - dup.sum()

    dim_code = dim_code[["code_key", "code", "description", "category"]]
    for name, frame in {"fact_delays": fact, "dim_station": dim_station, "dim_code": dim_code,
                        "dim_date": days, "dim_weather": weather.drop(columns="date")}.items():
        frame.to_csv(OUT / f"{name}.csv", index=False)

    text = ("# Cleaning log\n\nGenerated by `src/clean.py`. Raw files are never edited.\n\n"
            + table(pd.DataFrame(log).rename_axis("#")) + "\n")
    (REPORTS / "cleaning_log.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()

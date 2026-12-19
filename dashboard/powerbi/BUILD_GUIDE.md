# Power BI build guide

Power BI Desktop only runs on Windows, and this project was built on a Mac. These measures
and steps have **not yet been run in Power BI**. Use the check table at the end to confirm them.

## 1. Load
1. Run `src/audit.py` and `src/clean.py`, then copy `data/processed/` to the Windows PC.
2. **Get data > Text/CSV** for `fact_delays`, `dim_station`, `dim_code`, `dim_date`, `dim_weather`.
   (Or connect to the MySQL database `ttc_delays`.)
3. In Power Query, set `date` to Date, `occurred_at` to Date/Time and the `_key` columns to Whole number.
4. **View > Themes > Browse for themes**: choose `theme.json`.

## 2. Model (star schema)

| From | To | Type |
|---|---|---|
| dim_date[date_key] | fact_delays[date_key] | One to many, single direction |
| dim_station[station_key] | fact_delays[station_key] | One to many, single direction |
| dim_code[code_key] | fact_delays[code_key] | One to many, single direction |
| dim_weather[date_key] | dim_date[date_key] | One to one |

- Mark `dim_date` as the date table, using `date`.
- Sort `month_name` by `month`, and `weekday` by `weekday_num`.
- Hide the key columns from report view.

## 3. Measures
Add each one from `measures.dax`. Format the share and change measures as percentages.

## 4. Pages
Put the same slicers at the top of every page and sync them: **year, line, category**.

**Page 1, Executive Overview**
- Cards: Total Incidents, Total Delay Minutes, Avg Delay, % Rush-Hour Delays, YoY % Change, Top Cause with Top Cause Share
- Line chart: Delay Minutes per Day by `year_month`
- Title: "Lost time jumped in 2022 and has not come back down"

**Page 2, Where & When**
- Bar chart: top 15 `station_name` by Total Delay Minutes, filtered to `location_type = Station`
- Matrix: `weekday` by `hour`, value Delays, with a single-colour background scale
- Title: "Bloor-Yonge and Kennedy lose the most time"

**Page 3, Why**
- Pareto: `category` by Total Delay Minutes (columns) with Cumulative Cause % (line). This is the
  one accepted use of a second axis; fix it at 0-100%.
- Bar chart: Delay Minutes per Day by `weather_type`
- Title: "Security is the largest cause, but no single cause explains the problem"

## 5. Layout and accessibility
- Most important number top left. No more than six visuals a page.
- One accent colour. Use line colours only to mean subway lines.
- Never rely on colour alone: keep data labels or a legend.
- Add alt text to each visual and set the tab order (View > Selection > Tab order).

## 6. Check your numbers

| Filter | Incidents | Delay minutes | Avg delay | Rush-hour share |
|---|---|---|---|---|
| None | 190,864 | 541,083 | 7.5 | 33% |
| Year 2022 | 19,881 | 73,094 | 8.1 | 33% |
| Station Bloor-Yonge | 10,642 | 23,672 | 7.1 | 32% |
| Line BD | 77,948 | 207,385 | 7.7 | 33% |

YoY % Change for 2026 should be +5.1%.

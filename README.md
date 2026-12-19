# Why Is the TTC Late?

**An analysis of 190,864 Toronto subway incidents, January 2018 to October 2026**

Lost time on the subway is about 55% higher than in 2019. It jumped around the start of 2022 and has
stayed high. This project finds where, when and why, using Python, MySQL and an interactive dashboard.

**[Open the live dashboard](https://thisiskalashgajjar.github.io/ttc-delay-analysis/dashboard/)**

[![Dashboard: a subway map with a circle at each station sized by lost time](images/dashboard_overview.jpg)](https://thisiskalashgajjar.github.io/ttc-delay-analysis/dashboard/)

Choose a station on the map to filter everything, or press play to watch 2018 to 2026.

## The question

Framed as work for the TTC's Service Planning team (a hypothetical client; this project is not
affiliated with the TTC): where, when and why do delays happen, are they getting worse, and does
weather matter?

## What I found

| | |
|---|---|
| **Lost time rose in one step, not steadily.** 194 delay minutes a day in 2025 against 125 in 2019 (+55%, 95% CI 40% to 76%). | ![Delay minutes per day by year](images/01_trend_by_year.png) |
| **Security is the largest cause** at 21% of lost time, but it takes 7 of 11 causes to reach 80%. | ![Causes ranked by share of delay minutes](images/06_cause_pareto.png) |
| **Rush hour has 46% more delays per hour, but shorter ones** (6.6 against 7.6 minutes on average). | ![Delays by hour and weekday](images/04_hour_weekday_heatmap.png) |
| **Heavy snow adds 69% more lost time** after controlling for season, year and weekday, or 33% without the three worst storm days. | ![Delay minutes by weather](images/08_weather.png) |

Delays of 20+ minutes are 5% of delays but 29% of lost time.

**Recommendations:** pilot faster security response at five stations, find the root cause of
door-monitoring faults, trigger a storm plan at 5 cm of forecast snow, and review every delay of 20+
minutes. Evidence for each is in [the findings](reports/findings.md), and there is a
[one-page summary](reports/executive_summary.md).

## How it works

```mermaid
flowchart LR
    A[Toronto Open Data<br>and Environment Canada] --> B[download_data.py]
    B --> C[audit.py<br>quality report]
    C --> D[clean.py<br>star schema + log]
    D --> E[MySQL<br>15 queries]
    D --> F[Notebooks<br>charts + tests]
    D --> G[Dashboard]
```

| Step | Where to look |
|---|---|
| Data quality audit | [reports/data_quality_audit.md](reports/data_quality_audit.md) |
| Cleaning: 2,138 station spellings reduced to 75 stations, every change logged | [reports/cleaning_log.md](reports/cleaning_log.md), [src/clean.py](src/clean.py) |
| SQL: CTEs, window functions, percentiles | [sql/02_analysis.sql](sql/02_analysis.sql), [results](reports/sql_results.md) |
| Exploration | [notebooks/01_exploratory_analysis.ipynb](notebooks/01_exploratory_analysis.ipynb) |
| Statistics: Mann-Whitney U, negative binomial regression, trend test | [notebooks/02_statistical_tests.ipynb](notebooks/02_statistical_tests.ipynb) |
| Power BI measures, theme and build guide (not yet run in Power BI) | [dashboard/powerbi](dashboard/powerbi/BUILD_GUIDE.md) |

## Reproduce it

Needs Python 3.12 or newer. MySQL 8 or newer is only needed for the SQL step.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/download_data.py
python src/audit.py
python src/clean.py
python -m pytest -q
python src/build_dashboard.py
jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
```

For MySQL, copy `.env.example` to `.env`, add your login, then run `python src/load_mysql.py`. It
only creates or replaces five tables in a database named `ttc_delays`.

The 2025+ file is updated monthly, so a new download will give newer numbers.
[reports/data_manifest.csv](reports/data_manifest.csv) records the exact files used here.

## Limitations

- There is no ridership data, so this measures delay minutes, not riders affected.
- Staff assign the cause codes. Changes in recording may explain part of the 2022 rise.
- These are associations, not proof of cause. [More in the findings](reports/findings.md#limitations).

## Data sources

- [TTC Subway Delay Data](https://open.toronto.ca/dataset/ttc-subway-delay-data/), City of Toronto.
  Contains information licensed under the Open Government Licence – Toronto.
- [Daily climate data](https://api.weather.gc.ca/collections/climate-daily), Environment and Climate
  Change Canada. Toronto Pearson, with gaps filled from Toronto City.

# Why Is the TTC Late?

**A Toronto subway delay analysis, 2018 to present**

> Status: in progress. Findings will be added once the analysis is complete.

## Business problem

This project is framed as work for the TTC's Service Planning team (a hypothetical
client; it is not affiliated with the TTC). It asks:

1. Where and when do subway delays happen?
2. Which causes cost the most delay time?
3. Are delays getting worse?
4. Does bad weather make them worse?

The goal is to help prioritize maintenance and staffing.

**A note on the metric.** The client cares about rider-minutes, but the delay data
has no ridership. This project measures *delay minutes* and does not present them
as rider-minutes.

## Data sources

| Source | Used for | Link |
|---|---|---|
| TTC Subway Delay Data, City of Toronto Open Data | Delay incidents and delay-code descriptions | [Dataset page](https://open.toronto.ca/dataset/ttc-subway-delay-data/) |
| Historical daily climate data, Environment and Climate Change Canada | Temperature, precipitation, snow on ground | [Climate data](https://climate.weather.gc.ca/) |

Contains information licensed under the Open Government Licence – Toronto.

## Tools

Python (pandas, matplotlib, seaborn, SciPy, statsmodels), PostgreSQL, Power BI, Git

## Project structure

```
data/raw/         Original downloads, never edited (not in Git)
data/processed/   Cleaned star-schema tables (not in Git)
notebooks/        Exploratory and statistical analysis
src/              Reusable scripts: download, audit, clean, load
sql/              Schema and analytical queries
dashboard/        Power BI file
reports/          Data-quality audit, cleaning log, executive summary
images/           Charts and screenshots
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/check_setup.py
```

## Key findings

_To be added._

## Limitations

_To be added._

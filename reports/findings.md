# Findings and recommendations

For TTC Service Planning (a hypothetical client). Data: January 2018 to October 2026,
190,864 incidents, 72,049 of which delayed service, for 541,083 delay minutes.

## Key findings

1. **Lost time stepped up around the start of 2022 and stayed up.** 2025 averaged 194 delay
   minutes a day against 125 in 2019: **+55%** (95% CI +40% to +76%). After allowing for a step in
   2022 (+44%), there is no clear further trend (+0.7% a year, 95% CI -1.7% to +3.2%).
2. **Security is the largest cause and grew the most.** Security and disorder is **21%** of all
   delay minutes. It rose from 6,838 minutes in 2019 to 14,351 in 2025, which equals 30% of the
   net increase.
3. **A few long delays do much of the damage.** Delays of 20+ minutes are **4.7%** of delays but
   **29%** of lost time. A quarter of that time involves a person at track level.
4. **Rush hour has more delays, not longer ones.** Weekday rush hours see **46% more delays per
   hour** (1.49 against 1.02), but the average one is shorter (6.6 against 7.6 minutes).
5. **The busiest stations are not the only problem.** Bloor-Yonge and Kennedy lose the most time
   (about 23,600 minutes each). Sheppard West ranks 16th for incidents but **9th for lost time**,
   because 54% of its incidents hold up trains, against 32% at Bloor-Yonge.
6. **Snow matters, and storms matter most.** With season, year and weekday held constant, a day with
   5+ cm of snow loses **69% more time** (95% CI 28% to 124%), or 33% more without the three worst
   storm days. January 25-26, 2026 alone cost 5,584 minutes, 9% of that year's total so far.
7. **One newer issue stands out: train door monitoring.** Code PUOPO cost 74 minutes in 2019 and
   3,398 in 2025. It is now the fifth-costliest of the 200+ codes (2023 onward).

## Recommendations

These use 2023 onward, because older patterns can mislead. For example, Vaughan Metropolitan
Centre's staffing delays were heavy in 2020-21 (over 2,100 minutes a year) but fell to 145 in 2025.

| # | Recommendation | Evidence | How to measure it |
|---|---|---|---|
| 1 | Pilot faster security response at Bloor-Yonge, Kennedy, St George, Kipling and Spadina, weighted to afternoons and evenings | These five have 21% of the security delay time recorded at stations; 57% of it falls between 15:00 and 23:59 | Median and 90th percentile length of security delays, pilot stations against similar ones |
| 2 | Find the root cause of door-monitoring faults (PUOPO), mostly on Line 1 | 14,298 minutes since 2023 | PUOPO minutes a month |
| 3 | Trigger a storm plan from the forecast, at about 5 cm of snow | +69% lost time on those days; three storms dominate the worst-days list | Delay minutes on 5+ cm days, before and after |
| 4 | Review every delay of 20+ minutes, starting with track-level incidents | 30% of lost time since 2023 from 5% of delays | Number of 20+ minute delays and their typical length |

## Limitations

- **No ridership.** Ten minutes at Bloor-Yonge in rush hour affects far more people than ten minutes
  late at night. This project reports delay minutes, not rider-minutes.
- **No train counts.** More delays in rush hour partly reflects more trains running.
- **Codes are assigned by staff,** and practice can change. Part of the rise since 2022 could be
  better recording. The number of 5+ minute delays also rose (3,205 in 2019 to 4,923 in 2025),
  which suggests it is not only small incidents being logged more often.
- **SUO has two meanings.** It is "Passenger Other" in the older lookup and "Security Other" in the
  newer one, which we followed. Without SUO, security's 2019-2025 rise is 5,296 minutes, slightly
  less than track and power's 5,469, so "grew the most" depends on that choice.
- **Delays overlap.** Adding minutes can exceed the hours in a day, especially in storms.
- **The 2022 step was chosen after seeing the data,** so its p-value is optimistic.
- **Weather is one airport station,** and the thresholds are our own choice.
- **Association, not cause.** Nothing here proves why a change happened.

**Data that would help:** hourly ridership by station, trains scheduled and run, security staffing
by shift, and maintenance records.

-- 15 business questions, from basic to advanced (MySQL 8+).
-- "Incidents" = every row. "Delays" = rows with at least 1 minute of delay.
-- src/load_mysql.py runs these and saves the answers to reports/sql_results.md.

-- Q1. How big is the problem each year? (2026 covers January to October only)
SELECT d.year, COUNT(*) AS incidents, SUM(f.has_delay) AS delays,
       SUM(f.delay_min) AS delay_minutes,
       ROUND(AVG(NULLIF(f.delay_min, 0)), 1) AS avg_minutes_per_delay
FROM fact_delays f JOIN dim_date d USING (date_key)
GROUP BY d.year ORDER BY d.year;

-- Q2. How do the lines compare? (Line 3, SRT, stopped running in July 2023)
SELECT line, COUNT(*) AS incidents, SUM(has_delay) AS delays, SUM(delay_min) AS delay_minutes,
       ROUND(100 * SUM(delay_min) / SUM(SUM(delay_min)) OVER (), 1) AS pct_of_minutes
FROM fact_delays GROUP BY line ORDER BY delay_minutes DESC;

-- Q3. Which causes cost the most time, and how few make up 80%? (Pareto)
WITH by_category AS (
    SELECT c.category, COUNT(*) AS incidents, SUM(f.delay_min) AS delay_minutes
    FROM fact_delays f JOIN dim_code c USING (code_key) GROUP BY c.category)
SELECT category, incidents, delay_minutes,
       ROUND(100 * delay_minutes / SUM(delay_minutes) OVER (), 1) AS pct,
       ROUND(100 * SUM(delay_minutes) OVER (ORDER BY delay_minutes DESC)
             / SUM(delay_minutes) OVER (), 1) AS cumulative_pct
FROM by_category ORDER BY delay_minutes DESC;

-- Q4. Which single codes cost the most time?
SELECT c.code, c.description, c.category, SUM(f.has_delay) AS delays,
       SUM(f.delay_min) AS delay_minutes
FROM fact_delays f JOIN dim_code c USING (code_key)
GROUP BY c.code_key ORDER BY delay_minutes DESC LIMIT 10;

-- Q5. Do the busiest stations for incidents also lose the most time?
WITH s AS (
    SELECT st.station_name, COUNT(*) AS incidents, SUM(f.delay_min) AS delay_minutes
    FROM fact_delays f JOIN dim_station st USING (station_key)
    WHERE st.location_type = 'Station' GROUP BY st.station_key)
SELECT station_name, incidents, delay_minutes,
       RANK() OVER (ORDER BY incidents DESC) AS incident_rank,
       RANK() OVER (ORDER BY delay_minutes DESC) AS minutes_rank
FROM s ORDER BY minutes_rank LIMIT 15;

-- Q6. What are the three worst stations on each line?
WITH ranked AS (
    SELECT f.line, st.station_name, SUM(f.delay_min) AS delay_minutes,
           RANK() OVER (PARTITION BY f.line ORDER BY SUM(f.delay_min) DESC) AS line_rank
    FROM fact_delays f JOIN dim_station st USING (station_key)
    WHERE st.location_type = 'Station' AND f.line IN ('YU', 'BD', 'SHP', 'SRT')
    GROUP BY f.line, st.station_key)
SELECT * FROM ranked WHERE line_rank <= 3 ORDER BY line, line_rank;

-- Q7. Which ten hours of the week lose the most time?
SELECT d.weekday, f.hour, SUM(f.has_delay) AS delays, SUM(f.delay_min) AS delay_minutes
FROM fact_delays f JOIN dim_date d USING (date_key)
GROUP BY d.weekday_num, d.weekday, f.hour ORDER BY delay_minutes DESC LIMIT 10;

-- Q8. Is rush hour worse per hour of service? (Weekdays; overnight hours left out)
WITH hours AS (
    SELECT f.is_rush_hour, SUM(f.has_delay) AS delays, SUM(f.delay_min) AS delay_minutes,
           COUNT(DISTINCT f.hour) * (SELECT COUNT(*) FROM dim_date WHERE is_weekend = 0) AS hours_n
    FROM fact_delays f JOIN dim_date d USING (date_key)
    WHERE d.is_weekend = 0 AND f.hour BETWEEN 6 AND 23 GROUP BY f.is_rush_hour)
SELECT IF(is_rush_hour, 'Rush hour', 'Other hours 6:00-23:59') AS period,
       ROUND(delays / hours_n, 2) AS delays_per_hour,
       ROUND(delay_minutes / hours_n, 2) AS delay_minutes_per_hour,
       ROUND(delay_minutes / delays, 2) AS minutes_per_delay
FROM hours;

-- Q9. Is it getting worse? Year over year, January to October only, so 2026 is comparable.
WITH y AS (
    SELECT d.year, SUM(f.has_delay) AS delays, SUM(f.delay_min) AS delay_minutes
    FROM fact_delays f JOIN dim_date d USING (date_key)
    WHERE d.month <= 10 GROUP BY d.year)
SELECT year, delays, ROUND(100 * (delays / LAG(delays) OVER w - 1), 1) AS delays_yoy_pct,
       delay_minutes,
       ROUND(100 * (delay_minutes / LAG(delay_minutes) OVER w - 1), 1) AS minutes_yoy_pct
FROM y WINDOW w AS (ORDER BY year) ORDER BY year;

-- Q10. When was each year's worst 30-day stretch? (rolling average, full windows only)
WITH daily AS (
    SELECT d.date, d.year, COALESCE(SUM(f.delay_min), 0) AS delay_minutes
    FROM dim_date d LEFT JOIN fact_delays f USING (date_key) GROUP BY d.date, d.year),
rolling AS (
    SELECT date, year, AVG(delay_minutes) OVER w AS avg_30d, COUNT(*) OVER w AS days
    FROM daily WINDOW w AS (ORDER BY date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)),
ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY year ORDER BY avg_30d DESC) AS rn
    FROM rolling WHERE days = 30)
SELECT year, date AS window_ends, ROUND(avg_30d, 1) AS avg_delay_minutes_per_day
FROM ranked WHERE rn = 1 ORDER BY year;

-- Q11. Are lost minutes driven by many small delays or a few long ones?
WITH b AS (
    SELECT delay_min, CASE WHEN delay_min <= 4 THEN '1) 1-4 min'
                           WHEN delay_min <= 9 THEN '2) 5-9 min'
                           WHEN delay_min <= 19 THEN '3) 10-19 min'
                           WHEN delay_min <= 59 THEN '4) 20-59 min'
                           ELSE '5) 60+ min' END AS bucket
    FROM fact_delays WHERE has_delay = 1)
SELECT bucket, COUNT(*) AS delays, SUM(delay_min) AS delay_minutes,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_delays,
       ROUND(100 * SUM(delay_min) / SUM(SUM(delay_min)) OVER (), 1) AS pct_of_minutes
FROM b GROUP BY bucket ORDER BY bucket;

-- Q12. How long is a typical and a bad delay for each cause?
-- MySQL has no PERCENTILE_CONT, so take the first value at or past each percentile.
WITH p AS (
    SELECT c.category, f.delay_min,
           CUME_DIST() OVER (PARTITION BY c.category ORDER BY f.delay_min) AS cd
    FROM fact_delays f JOIN dim_code c USING (code_key) WHERE f.has_delay = 1)
SELECT category, COUNT(*) AS delays, MIN(IF(cd >= 0.50, delay_min, NULL)) AS median_min,
       MIN(IF(cd >= 0.90, delay_min, NULL)) AS p90_min,
       MIN(IF(cd >= 0.99, delay_min, NULL)) AS p99_min
FROM p GROUP BY category ORDER BY p90_min DESC, median_min DESC;

-- Q13. Is the subway worse in bad weather? (per day, because weather types differ in length)
WITH daily AS (
    SELECT w.weather_type, d.date_key, SUM(f.has_delay) AS delays, SUM(f.delay_min) AS minutes
    FROM dim_date d JOIN dim_weather w USING (date_key) JOIN fact_delays f USING (date_key)
    GROUP BY w.weather_type, d.date_key)
SELECT weather_type, COUNT(*) AS days, ROUND(AVG(delays), 1) AS delays_per_day,
       ROUND(AVG(minutes), 1) AS minutes_per_day
FROM daily GROUP BY weather_type ORDER BY minutes_per_day DESC;

-- Q14. What is the main cause of lost time at each of the ten worst stations?
WITH sc AS (
    SELECT st.station_name, c.category, SUM(f.delay_min) AS minutes,
           SUM(SUM(f.delay_min)) OVER (PARTITION BY st.station_key) AS station_minutes,
           ROW_NUMBER() OVER (PARTITION BY st.station_key ORDER BY SUM(f.delay_min) DESC) AS rn
    FROM fact_delays f JOIN dim_station st USING (station_key) JOIN dim_code c USING (code_key)
    WHERE st.location_type = 'Station' GROUP BY st.station_key, c.category)
SELECT station_name, station_minutes, category AS top_cause,
       ROUND(100 * minutes / station_minutes, 1) AS top_cause_pct
FROM sc WHERE rn = 1 ORDER BY station_minutes DESC LIMIT 10;

-- Q15. Which days were worst, and what caused them?
WITH dc AS (
    SELECT d.date, c.category, SUM(f.delay_min) AS minutes,
           SUM(SUM(f.delay_min)) OVER (PARTITION BY d.date) AS day_minutes,
           ROW_NUMBER() OVER (PARTITION BY d.date ORDER BY SUM(f.delay_min) DESC) AS rn
    FROM fact_delays f JOIN dim_date d USING (date_key) JOIN dim_code c USING (code_key)
    GROUP BY d.date, c.category)
SELECT date, day_minutes, category AS top_cause, ROUND(100 * minutes / day_minutes) AS top_cause_pct
FROM dc WHERE rn = 1 ORDER BY day_minutes DESC LIMIT 10;

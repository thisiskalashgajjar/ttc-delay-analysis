-- Star schema for MySQL 8+. Rebuilds only these five tables in ttc_delays.
CREATE DATABASE IF NOT EXISTS ttc_delays CHARACTER SET utf8mb4;
USE ttc_delays;

DROP TABLE IF EXISTS fact_delays;
DROP TABLE IF EXISTS dim_weather;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_code;
DROP TABLE IF EXISTS dim_station;

CREATE TABLE dim_station (
    station_key    SMALLINT    PRIMARY KEY,
    station_name   VARCHAR(40) NOT NULL UNIQUE,
    location_type  VARCHAR(20) NOT NULL,   -- Station, Line-wide, Between stations...
    lines_served   VARCHAR(10),            -- e.g. YU/BD for an interchange
    is_interchange TINYINT     NOT NULL
);

CREATE TABLE dim_code (
    code_key    SMALLINT     PRIMARY KEY,
    code        VARCHAR(10)  NOT NULL UNIQUE,
    description VARCHAR(120) NOT NULL,
    category    VARCHAR(40)  NOT NULL
);

CREATE TABLE dim_date (
    date_key    INT         PRIMARY KEY,   -- 20180101
    date        DATE        NOT NULL UNIQUE,
    year        SMALLINT    NOT NULL,
    quarter     TINYINT     NOT NULL,
    month       TINYINT     NOT NULL,
    month_name  CHAR(3)     NOT NULL,
    `year_month` CHAR(7)    NOT NULL,      -- quoted: YEAR_MONTH is a reserved word
    weekday_num TINYINT     NOT NULL,      -- 1 = Monday
    weekday     VARCHAR(9)  NOT NULL,
    is_weekend  TINYINT     NOT NULL,
    season      VARCHAR(6)  NOT NULL
);

-- One row per day, so it shares its key with dim_date.
CREATE TABLE dim_weather (
    date_key          INT PRIMARY KEY,
    max_temp_c        DECIMAL(4,1),
    min_temp_c        DECIMAL(4,1),
    precip_mm         DECIMAL(5,1),
    rain_mm           DECIMAL(5,1),
    snow_cm           DECIMAL(5,1),
    snow_on_ground_cm DECIMAL(5,1),
    filled_from_city  TINYINT     NOT NULL,
    weather_type      VARCHAR(40) NOT NULL,
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE TABLE fact_delays (
    delay_id         INT         PRIMARY KEY,
    date_key         INT         NOT NULL,
    station_key      SMALLINT    NOT NULL,
    code_key         SMALLINT    NOT NULL,
    occurred_at      DATETIME    NOT NULL,
    hour             TINYINT     NOT NULL,
    line             VARCHAR(8)  NOT NULL,
    line_inferred    TINYINT     NOT NULL,
    bound            VARCHAR(8)  NOT NULL,
    vehicle          INT         NOT NULL,
    delay_min        SMALLINT    NOT NULL,
    delay_min_capped SMALLINT    NOT NULL,
    gap_min          SMALLINT    NOT NULL,
    has_delay        TINYINT     NOT NULL,
    is_outlier       TINYINT     NOT NULL,
    is_rush_hour     TINYINT     NOT NULL,
    FOREIGN KEY (date_key)    REFERENCES dim_date (date_key),
    FOREIGN KEY (station_key) REFERENCES dim_station (station_key),
    FOREIGN KEY (code_key)    REFERENCES dim_code (code_key),
    INDEX (line),
    CHECK (delay_min >= 0),
    CHECK (hour BETWEEN 0 AND 23)
);

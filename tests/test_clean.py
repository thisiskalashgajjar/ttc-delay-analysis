"""Tricky real values from the raw data. Run: python -m pytest -q"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from clean import categorize, classify_line, classify_station


@pytest.mark.parametrize("raw, station, kind", [
    ("BLOOR STATION", "Bloor-Yonge", "Station"),
    ("YONGE BD STATION", "Bloor-Yonge", "Station"),
    ("SHEPPARD-YONGE STATION", "Sheppard-Yonge", "Station"),
    ("SHEPPARD WEST STATION", "Sheppard West", "Station"),
    ("DUNDAS STATION", "TMU (Dundas)", "Station"),
    ("TMU STATION", "TMU (Dundas)", "Station"),
    ("DUNDAS WEST STATION", "Dundas West", "Station"),
    ("QUEEN'S PARK STATION", "Queen's Park", "Station"),
    ("BAYVIEW STATION", "Bayview", "Station"),
    ("UNION STATION (TO KING", "Union", "Station"),
    ("WELLSLEY STATION", "Wellesley", "Station"),
    ("UNION STATION TO KING", None, "Between stations"),
    ("HIGH PARK AND LANSDOWN", None, "Between stations"),
    ("SCARBOROUGH RT", None, "Line-wide"),
    ("YONGE-UNIVERSITY AND B", None, "Line-wide"),
    ("YORK UNIVERSITY STATIO", "York University", "Station"),
    ("GREENWOOD YARD", None, "Yard or facility"),
    ("QUEEN'S QUAY STATION", None, "Unknown"),
])
def test_station(raw, station, kind):
    assert classify_station(raw)[:2] == (station, kind)


@pytest.mark.parametrize("raw, line", [
    ("YU", "YU"), ("YUS", "YU"), ("BD", "BD"), ("B/D", "BD"), ("SHEP", "SHP"), ("RT", "SRT"),
    ("YU/BD", "MULTI"), ("YUS/DB", "MULTI"), ("BLOOR DANFORTH & YONGE", "MULTI"),
    ("LINE1/2", "MULTI"), ("29 DUFFERIN", "OTHER"), ("999", "UNKNOWN"), (float("nan"), "UNKNOWN"),
])
def test_line(raw, line):
    assert classify_line(raw) == line


@pytest.mark.parametrize("code, category", [
    ("SUDP", "Security & Disorder"), ("SUUT", "Person at Track Level"),
    ("MUIS", "Injury & Illness"), ("MUIE", "Staff & Operations"), ("PUTIS", "Weather"),
    ("PUTR", "Track, Power & Facilities"), ("PUSI", "Signals & Communications"),
    ("EUDO", "Vehicle & Equipment"), ("MUPLB", "Fire & Smoke"), ("MUO", "Other / Unclassified"),
])
def test_category(code, category):
    assert categorize(code) == category

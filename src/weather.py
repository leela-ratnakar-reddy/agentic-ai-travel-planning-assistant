"""Open-Meteo weather integration with coordinate fallback and estimate mode."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import requests

from src.data_loader import normalize_city

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT_SEC = 8

CITY_COORDS: dict[str, tuple[float, float]] = {
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Goa": (15.2993, 74.1240),
    "Jaipur": (26.9124, 75.7873),
    "Kochi": (9.9312, 76.2673),
    "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567),
    "Ahmedabad": (23.0225, 72.5714),
    "Lucknow": (26.8467, 80.9462),
    "Indore": (22.7196, 75.8577),
    "Varanasi": (25.3176, 82.9739),
    "Udaipur": (24.5854, 73.7125),
    "Thiruvananthapuram": (8.5241, 76.9366),
}

WMO_CODE_MAP: dict[int, str] = {
    0: "Sunny",
    1: "Mostly Sunny",
    2: "Partly Cloudy",
    3: "Cloudy",
    45: "Foggy",
    48: "Foggy",
    51: "Light Drizzle",
    53: "Drizzle",
    55: "Dense Drizzle",
    61: "Light Rain",
    63: "Rain",
    65: "Heavy Rain",
    80: "Rain Showers",
    81: "Rain Showers",
    82: "Heavy Showers",
    95: "Thunderstorm",
    96: "Thunderstorm",
    99: "Thunderstorm",
}


def _weather_tip(condition: str, temp_max: float, rain_prob: int) -> str:
    lower = condition.lower()
    if "rain" in lower or "thunder" in lower or rain_prob >= 50:
        return "Carry an umbrella or raincoat; prefer indoor museums, cafes, or heritage halls."
    if temp_max >= 33:
        return "Warm afternoon expected; schedule outdoor sightseeing in morning or evening and stay hydrated."
    return "Pleasant conditions for outdoor sightseeing, beaches, and walking tours."


def _resolve_coordinates(city: str) -> tuple[float, float] | None:
    norm_city = normalize_city(city)
    try:
        resp = requests.get(
            GEOCODING_URL,
            params={"name": norm_city, "count": 1, "language": "en", "format": "json"},
            timeout=REQUEST_TIMEOUT_SEC,
        )
        resp.raise_for_status()
        results = resp.json().get("results") or []
        if results:
            return float(results[0]["latitude"]), float(results[0]["longitude"])
    except Exception:
        pass
    return CITY_COORDS.get(norm_city)


def _build_estimated_weather(city: str, start: date, days: int, reason: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for offset in range(days):
        day_date = (start + timedelta(days=offset)).isoformat()
        condition = "Partly Cloudy" if offset % 2 else "Sunny"
        temp_max = 30.0 if normalize_city(city) in {"Goa", "Mumbai", "Chennai", "Kochi"} else 28.0
        temp_min = temp_max - 8.0
        entries.append({
            "date": day_date,
            "condition": condition,
            "temp_max_c": temp_max,
            "temp_min_c": temp_min,
            "rain_probability_pct": 15,
            "wind_speed_kmh": 12.0,
            "tip": _weather_tip(condition, temp_max, 15),
            "source": f"Estimate (live forecast unavailable: {reason})",
        })
    return entries


def get_weather_forecast(city: str, start_date: str, days: int) -> list[dict[str, Any]]:
    """Fetch daily weather from Open-Meteo or return a clearly labelled estimate."""
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
    except ValueError:
        start = date.today() + timedelta(days=1)

    days = max(1, min(int(days), 7))
    end = start + timedelta(days=days - 1)
    coords = _resolve_coordinates(city)
    if coords is None:
        return _build_estimated_weather(city, start, days, "coordinates not found")

    lat, lon = coords
    try:
        resp = requests.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code,wind_speed_10m_max",
                "timezone": "auto",
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
            },
            timeout=REQUEST_TIMEOUT_SEC,
        )
        resp.raise_for_status()
        daily = resp.json().get("daily") or {}
        dates = daily.get("time") or []
        if len(dates) < days:
            return _build_estimated_weather(city, start, days, "dates beyond forecast range")

        results: list[dict[str, Any]] = []
        for idx in range(days):
            code = int((daily.get("weather_code") or [0])[idx] or 0)
            condition = WMO_CODE_MAP.get(code, "Partly Cloudy")
            t_max = float((daily.get("temperature_2m_max") or [30.0])[idx] or 30.0)
            t_min = float((daily.get("temperature_2m_min") or [22.0])[idx] or 22.0)
            rain = int((daily.get("precipitation_probability_max") or [10])[idx] or 0)
            wind = float((daily.get("wind_speed_10m_max") or [10.0])[idx] or 10.0)
            results.append({
                "date": dates[idx],
                "condition": condition,
                "temp_max_c": round(t_max, 1),
                "temp_min_c": round(t_min, 1),
                "rain_probability_pct": rain,
                "wind_speed_kmh": round(wind, 1),
                "tip": _weather_tip(condition, t_max, rain),
                "source": "Open-Meteo live forecast",
            })
        return results
    except Exception as exc:
        return _build_estimated_weather(city, start, days, type(exc).__name__)

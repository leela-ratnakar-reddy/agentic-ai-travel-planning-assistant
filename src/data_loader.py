"""Data loading, caching, and field/city normalisation for travel datasets."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

CITY_ALIASES: dict[str, str] = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "blr": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "bom": "Mumbai",
    "new delhi": "Delhi",
    "delhi": "Delhi",
    "del": "Delhi",
    "madras": "Chennai",
    "chennai": "Chennai",
    "maa": "Chennai",
    "calcutta": "Kolkata",
    "kolkata": "Kolkata",
    "ccu": "Kolkata",
    "cochin": "Kochi",
    "kochi": "Kochi",
    "cok": "Kochi",
    "poona": "Pune",
    "pune": "Pune",
    "pnq": "Pune",
    "goa": "Goa",
    "goi": "Goa",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
    "jaipur": "Jaipur",
    "jai": "Jaipur",
}


class DataLoadError(Exception):
    """Raised when a required dataset file is missing or malformed."""


def normalize_city(city: str | None) -> str:
    """Normalise city names case-insensitively and resolve common aliases."""
    if not city or not isinstance(city, str):
        return ""
    cleaned = " ".join(city.strip().split())
    if not cleaned:
        return ""
    return CITY_ALIASES.get(cleaned.lower(), cleaned.title())


def _first_present(record: dict[str, Any], keys: tuple[str, ...], default: Any = None) -> Any:
    """Return the first non-None value from a list of candidate keys."""
    for key in keys:
        if key in record and record[key] is not None:
            return record[key]
    return default


def _normalize_flight(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(raw.get("id", "")),
        "airline": str(raw.get("airline", "Unknown Airline")),
        "flight_number": str(raw.get("flight_number", "")),
        "source": normalize_city(str(_first_present(raw, ("source", "origin", "from"), ""))),
        "destination": normalize_city(str(_first_present(raw, ("destination", "to", "city"), ""))),
        "departure_time": str(raw.get("departure_time", "")),
        "arrival_time": str(raw.get("arrival_time", "")),
        "duration_hours": float(_first_present(raw, ("duration_hours", "duration"), 0.0)),
        "price_inr": int(_first_present(raw, ("price_inr", "price", "fare"), 0)),
        "stops": int(raw.get("stops", 0)),
        "baggage": str(raw.get("baggage", "15 kg check-in")),
        "rating": float(raw.get("rating", 4.0)),
    }


def _normalize_hotel(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(raw.get("id", "")),
        "name": str(raw.get("name", "Unknown Hotel")),
        "city": normalize_city(str(_first_present(raw, ("city", "destination", "location"), ""))),
        "area": str(raw.get("area", "")),
        "price_per_night_inr": int(
            _first_present(raw, ("price_per_night_inr", "price_per_night", "price"), 0)
        ),
        "rating": float(raw.get("rating", 4.0)),
        "stars": int(raw.get("stars", 3)),
        "amenities": list(raw.get("amenities", [])),
        "distance_from_center_km": float(raw.get("distance_from_center_km", 2.0)),
        "room_type": str(raw.get("room_type", "Standard Room")),
    }


def _normalize_place(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": str(raw.get("id", "")),
        "name": str(raw.get("name", "Unknown Place")),
        "city": normalize_city(str(_first_present(raw, ("city", "destination", "location"), ""))),
        "category": str(_first_present(raw, ("category", "type"), "Sightseeing")),
        "rating": float(raw.get("rating", 4.0)),
        "entry_fee_inr": int(_first_present(raw, ("entry_fee_inr", "entry_fee", "price"), 0)),
        "duration_hours": float(_first_present(raw, ("duration_hours", "duration"), 2.0)),
        "best_time": str(raw.get("best_time", "Morning")),
        "description": str(raw.get("description", "")),
    }


def _read_json_list(filename: str) -> list[dict[str, Any]]:
    path = DATA_DIR / filename
    if not path.exists():
        raise DataLoadError(f"Dataset file not found: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DataLoadError(f"Invalid JSON in {filename}: {exc}") from exc
    if not isinstance(data, list):
        raise DataLoadError(f"Expected a JSON list in {filename}.")
    return data


@lru_cache(maxsize=1)
def load_flights() -> list[dict[str, Any]]:
    """Load and cache normalised flight records."""
    return [_normalize_flight(item) for item in _read_json_list("flights.json")]


@lru_cache(maxsize=1)
def load_hotels() -> list[dict[str, Any]]:
    """Load and cache normalised hotel records."""
    return [_normalize_hotel(item) for item in _read_json_list("hotels.json")]


@lru_cache(maxsize=1)
def load_places() -> list[dict[str, Any]]:
    """Load and cache normalised place records."""
    return [_normalize_place(item) for item in _read_json_list("places.json")]


def get_available_cities() -> dict[str, list[str]]:
    """Return sorted lists of available source and destination cities."""
    flights = load_flights()
    hotels = load_hotels()
    places = load_places()
    sources = sorted({f["source"] for f in flights if f["source"]})
    destinations = sorted(
        {f["destination"] for f in flights if f["destination"]}
        | {h["city"] for h in hotels if h["city"]}
        | {p["city"] for p in places if p["city"]}
    )
    return {"sources": sources, "destinations": destinations}

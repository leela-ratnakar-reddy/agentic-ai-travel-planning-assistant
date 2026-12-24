"""Five LangChain tools and their underlying pure-Python implementations."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from src.budget import calculate_budget
from src.data_loader import load_flights, load_hotels, load_places, normalize_city
from src.weather import get_weather_forecast

_TOOL_TRACE: list[dict[str, Any]] = []


def clear_tool_trace() -> None:
    """Reset the recorded tool trace before a new planning run."""
    _TOOL_TRACE.clear()


def get_tool_trace() -> list[dict[str, Any]]:
    """Return a copy of the recorded tool calls."""
    return list(_TOOL_TRACE)


def _record_trace(tool_name: str, inputs: dict[str, Any], summary: str) -> None:
    _TOOL_TRACE.append({"tool": tool_name, "inputs": inputs, "summary": summary})


def search_flights_fn(
    source: str,
    destination: str,
    preference: str = "best_value",
) -> dict[str, Any]:
    """Filter and rank flights from source to destination."""
    src = normalize_city(source)
    dst = normalize_city(destination)
    pref = (preference or "best_value").strip().lower()
    flights = load_flights()

    matches = [f for f in flights if f["source"] == src and f["destination"] == dst]
    if not matches:
        alternatives = sorted(
            [f for f in flights if f["source"] == src],
            key=lambda x: x["price_inr"],
        )[:3]
        result = {
            "route_found": False,
            "source": src,
            "destination": dst,
            "flights": [],
            "closest_alternatives": alternatives,
            "message": f"No direct flights found from {src} to {dst} in the dataset.",
        }
        _record_trace("search_flights", {"source": src, "destination": dst, "preference": pref}, result["message"])
        return result

    def score_best_value(f: dict[str, Any]) -> float:
        return (f["price_inr"] / 1000.0) + (f["duration_hours"] * 1.5) + (f["stops"] * 3.0) - (f["rating"] * 1.2)

    if pref == "cheapest":
        ranked = sorted(matches, key=lambda x: (x["price_inr"], x["duration_hours"]))
        reason_tpl = "Lowest fare at Rs. {price:,} ({stops} stops, {dur}h)."
    elif pref == "fastest":
        ranked = sorted(matches, key=lambda x: (x["duration_hours"], x["stops"], x["price_inr"]))
        reason_tpl = "Fastest travel time at {dur}h ({stops} stops, Rs. {price:,})."
    else:
        ranked = sorted(matches, key=score_best_value)
        reason_tpl = "Best balance of fare (Rs. {price:,}), duration ({dur}h), and rating ({rating}/5)."

    top_flights = []
    for f in ranked[:3]:
        item = dict(f)
        item["ranking_reason"] = reason_tpl.format(
            price=f["price_inr"], dur=f["duration_hours"], stops=f["stops"], rating=f["rating"]
        )
        top_flights.append(item)

    result = {
        "route_found": True,
        "source": src,
        "destination": dst,
        "preference": pref,
        "flights": top_flights,
    }
    _record_trace(
        "search_flights",
        {"source": src, "destination": dst, "preference": pref},
        f"Found {len(matches)} flights; top pick {top_flights[0]['airline']} {top_flights[0]['flight_number']} at Rs. {top_flights[0]['price_inr']:,}.",
    )
    return result


def recommend_hotels_fn(
    city: str,
    max_price_per_night: int = 10000,
    min_rating: float = 3.5,
    preference: str = "best_value",
) -> dict[str, Any]:
    """Filter and rank hotels in a city, relaxing filters step-by-step if needed."""
    norm_city = normalize_city(city)
    pref = (preference or "best_value").strip().lower()
    city_hotels = [h for h in load_hotels() if h["city"] == norm_city]

    if not city_hotels:
        result = {
            "found": False,
            "city": norm_city,
            "hotels": [],
            "relaxed_filters": [],
            "message": f"No hotels found for {norm_city} in the dataset.",
        }
        _record_trace("recommend_hotels", {"city": norm_city}, result["message"])
        return result

    relaxed: list[str] = []
    filtered = [
        h for h in city_hotels
        if h["price_per_night_inr"] <= max_price_per_night and h["rating"] >= min_rating
    ]

    if not filtered:
        relaxed.append(f"max_price_per_night (relaxed from Rs. {max_price_per_night:,})")
        filtered = [h for h in city_hotels if h["rating"] >= min_rating]

    if not filtered:
        relaxed.append(f"min_rating (relaxed from {min_rating})")
        filtered = list(city_hotels)

    def score_best_value(h: dict[str, Any]) -> float:
        return (h["price_per_night_inr"] / 1000.0) - (h["rating"] * 2.0) + (h["distance_from_center_km"] * 0.3)

    if pref == "cheapest":
        ranked = sorted(filtered, key=lambda x: (x["price_per_night_inr"], -x["rating"]))
        reason_tpl = "Most affordable at Rs. {price:,}/night with {rating}/5 rating."
    elif pref == "highest_rated":
        ranked = sorted(filtered, key=lambda x: (-x["rating"], -x["stars"], x["price_per_night_inr"]))
        reason_tpl = "Highest rated at {rating}/5 ({stars}-star) at Rs. {price:,}/night."
    else:
        ranked = sorted(filtered, key=score_best_value)
        reason_tpl = "Best value combining {rating}/5 rating, {stars}-star comfort, and Rs. {price:,}/night."

    top_hotels = []
    for h in ranked[:3]:
        item = dict(h)
        item["ranking_reason"] = reason_tpl.format(
            price=h["price_per_night_inr"], rating=h["rating"], stars=h["stars"]
        )
        top_hotels.append(item)

    result = {
        "found": True,
        "city": norm_city,
        "preference": pref,
        "hotels": top_hotels,
        "relaxed_filters": relaxed,
    }
    _record_trace(
        "recommend_hotels",
        {"city": norm_city, "max_price_per_night": max_price_per_night, "min_rating": min_rating, "preference": pref},
        f"Top hotel: {top_hotels[0]['name']} at Rs. {top_hotels[0]['price_per_night_inr']:,}/night"
        + (f" (relaxed: {', '.join(relaxed)})" if relaxed else "."),
    )
    return result


def discover_places_fn(
    city: str,
    interests: list[str] | None = None,
    days: int = 3,
) -> dict[str, Any]:
    """Discover unique places in a city, boosted by user interests."""
    norm_city = normalize_city(city)
    days = max(1, min(int(days), 7))
    interest_set = {i.strip().lower() for i in (interests or []) if i and i.strip()}

    city_places = [p for p in load_places() if p["city"] == norm_city]
    seen_names: set[str] = set()
    unique_places: list[dict[str, Any]] = []
    for p in city_places:
        if p["name"] not in seen_names:
            seen_names.add(p["name"])
            unique_places.append(dict(p))

    def rank_key(p: dict[str, Any]) -> tuple[int, float]:
        boost = 1 if p["category"].lower() in interest_set else 0
        return (boost, p["rating"])

    ranked = sorted(unique_places, key=rank_key, reverse=True)
    target_count = min(len(ranked), max(days * 2, min(days * 3, len(ranked))))
    selected = ranked[:target_count]

    result = {
        "city": norm_city,
        "days": days,
        "interests": sorted(interest_set),
        "places": selected,
    }
    _record_trace(
        "discover_places",
        {"city": norm_city, "interests": sorted(interest_set), "days": days},
        f"Selected {len(selected)} unique places in {norm_city}.",
    )
    return result


def get_weather_fn(city: str, start_date: str, days: int = 3) -> dict[str, Any]:
    """Get daily weather forecast or labelled estimate for a city."""
    norm_city = normalize_city(city)
    forecast = get_weather_forecast(norm_city, start_date, days)
    source = forecast[0]["source"] if forecast else "Unavailable"
    result = {"city": norm_city, "start_date": start_date, "days": len(forecast), "forecast": forecast}
    _record_trace(
        "get_weather",
        {"city": norm_city, "start_date": start_date, "days": days},
        f"Retrieved {len(forecast)} day(s) of weather ({source}).",
    )
    return result


def estimate_budget_fn(
    flight_price_inr: int,
    hotel_price_per_night_inr: int,
    days: int,
    travellers: int = 1,
    places_entry_fees_inr: int = 0,
    food_travel_per_person_per_day: int = 1200,
    total_budget_inr: int | None = None,
) -> dict[str, Any]:
    """Calculate total trip budget in INR."""
    breakdown = calculate_budget(
        flight_price_inr=flight_price_inr,
        hotel_price_per_night_inr=hotel_price_per_night_inr,
        days=days,
        travellers=travellers,
        places_entry_fees_inr=places_entry_fees_inr,
        food_travel_per_person_per_day=food_travel_per_person_per_day,
        total_budget_inr=total_budget_inr,
    )
    _record_trace(
        "estimate_budget",
        {"flight_price_inr": flight_price_inr, "hotel_price_per_night_inr": hotel_price_per_night_inr, "days": days, "travellers": travellers},
        f"Estimated total: Rs. {breakdown['total_inr']:,}.",
    )
    return breakdown


@tool
def search_flights(source: str, destination: str, preference: str = "best_value") -> dict[str, Any]:
    """Search and rank flights between source and destination. preference: 'cheapest', 'fastest', or 'best_value'."""
    return search_flights_fn(source=source, destination=destination, preference=preference)


@tool
def recommend_hotels(
    city: str,
    max_price_per_night: int = 10000,
    min_rating: float = 3.5,
    preference: str = "best_value",
) -> dict[str, Any]:
    """Recommend top 3 hotels in a city. preference: 'cheapest', 'highest_rated', or 'best_value'."""
    return recommend_hotels_fn(
        city=city, max_price_per_night=max_price_per_night, min_rating=min_rating, preference=preference
    )


@tool
def discover_places(city: str, interests: list[str] | None = None, days: int = 3) -> dict[str, Any]:
    """Discover top unique tourist places in a city tailored to user interests and trip days."""
    return discover_places_fn(city=city, interests=interests, days=days)


@tool
def get_weather(city: str, start_date: str, days: int = 3) -> dict[str, Any]:
    """Get daily weather forecast (or labelled estimate) for a city starting on YYYY-MM-DD."""
    return get_weather_fn(city=city, start_date=start_date, days=days)


@tool
def estimate_budget(
    flight_price_inr: int,
    hotel_price_per_night_inr: int,
    days: int,
    travellers: int = 1,
    places_entry_fees_inr: int = 0,
) -> dict[str, Any]:
    """Calculate total trip budget in INR from flight, hotel, food/local travel, and place entry fees."""
    return estimate_budget_fn(
        flight_price_inr=flight_price_inr,
        hotel_price_per_night_inr=hotel_price_per_night_inr,
        days=days,
        travellers=travellers,
        places_entry_fees_inr=places_entry_fees_inr,
    )


ALL_TOOLS = [search_flights, recommend_hotels, discover_places, get_weather, estimate_budget]

"""Deterministic fallback planner and structured itinerary builder."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from src.budget import calculate_budget
from src.data_loader import normalize_city
from src.tools import (
    clear_tool_trace,
    discover_places_fn,
    estimate_budget_fn,
    get_tool_trace,
    get_weather_fn,
    recommend_hotels_fn,
    search_flights_fn,
)

OUTDOOR_CATEGORIES = {"beach", "nature", "adventure"}
INDOOR_FRIENDLY_CATEGORIES = {"museum", "heritage", "food", "shopping", "religious"}


def _validate_start_date(start_date: str | None) -> tuple[str, str | None]:
    """Validate start_date (YYYY-MM-DD) and return (valid_date_str, warning_msg)."""
    today = date.today()
    if not start_date:
        return (today + timedelta(days=1)).isoformat(), None
    try:
        parsed = datetime.strptime(start_date, "%Y-%m-%d").date()
    except ValueError:
        return (today + timedelta(days=1)).isoformat(), "Invalid start date format; defaulted to tomorrow."
    if parsed < today:
        return (today + timedelta(days=1)).isoformat(), "Start date was in the past; adjusted to tomorrow."
    return parsed.isoformat(), None


def _distribute_places(
    places: list[dict[str, Any]],
    weather: list[dict[str, Any]],
    days: int,
) -> list[dict[str, Any]]:
    """Distribute unique places across days, matching outdoor spots to clearer days."""
    remaining = list(places)
    day_plans: list[dict[str, Any]] = []

    for day_idx in range(days):
        day_weather = weather[day_idx] if day_idx < len(weather) else {}
        rain_prob = int(day_weather.get("rain_probability_pct", 0))
        condition = str(day_weather.get("condition", "")).lower()
        is_rainy = rain_prob >= 50 or "rain" in condition or "thunder" in condition

        target_for_day = 2 if len(remaining) <= (days - day_idx) * 2 else 3
        chosen: list[dict[str, Any]] = []

        preferred_pool = INDOOR_FRIENDLY_CATEGORIES if is_rainy else OUTDOOR_CATEGORIES
        for p in list(remaining):
            if len(chosen) >= target_for_day:
                break
            if p["category"].lower() in preferred_pool:
                chosen.append(p)
                remaining.remove(p)

        while len(chosen) < target_for_day and remaining:
            chosen.append(remaining.pop(0))

        # Sort within day by Morning -> Afternoon -> Evening
        time_order = {"morning": 0, "afternoon": 1, "evening": 2}
        chosen.sort(key=lambda x: time_order.get(str(x.get("best_time", "")).lower(), 1))

        day_plans.append({
            "day": day_idx + 1,
            "date": day_weather.get("date", ""),
            "weather_summary": f"{day_weather.get('condition', 'Pleasant')} ({day_weather.get('temp_min_c', 22)}°C - {day_weather.get('temp_max_c', 30)}°C, Rain: {rain_prob}%)",
            "places": [
                {
                    "name": p["name"],
                    "category": p["category"],
                    "time_of_day": p["best_time"],
                    "rating": p["rating"],
                    "entry_fee_inr": p["entry_fee_inr"],
                    "duration_hours": p["duration_hours"],
                    "description": p["description"],
                }
                for p in chosen
            ],
        })

    return day_plans


def build_itinerary(
    source: str,
    destination: str,
    start_date: str | None = None,
    days: int = 3,
    travellers: int = 1,
    total_budget_inr: int | None = 20000,
    flight_preference: str = "best_value",
    hotel_preference: str = "best_value",
    max_hotel_price: int = 10000,
    min_hotel_rating: float = 3.5,
    interests: list[str] | None = None,
    food_travel_per_person_per_day: int = 1200,
    mode_label: str = "Demo Planner Mode (no API key - same tools, rule-based orchestration)",
    reasoning_override: str | None = None,
    reset_trace: bool = True,
) -> dict[str, Any]:
    """Orchestrate the five tools deterministically and return the single-source-of-truth itinerary."""
    src = normalize_city(source)
    dst = normalize_city(destination)
    if not src or not dst:
        raise ValueError("Both source and destination cities are required.")
    if src == dst:
        raise ValueError(f"Source and destination cannot be the same city ({src}). Please select two different cities.")

    if reset_trace:
        clear_tool_trace()

    warnings: list[str] = []
    clamped_days = max(1, min(int(days), 7))
    if clamped_days != int(days):
        warnings.append(f"Trip duration adjusted to {clamped_days} day(s) (supported range: 1 to 7 days).")
    clamped_travellers = max(1, min(int(travellers), 10))

    valid_start_date, date_warning = _validate_start_date(start_date)
    if date_warning:
        warnings.append(date_warning)

    flight_res = search_flights_fn(src, dst, flight_preference)
    flights = flight_res.get("flights", [])
    selected_flight = flights[0] if flights else None
    flight_alternatives = flights[1:] if len(flights) > 1 else flight_res.get("closest_alternatives", [])
    if not selected_flight:
        warnings.append(flight_res.get("message", f"No direct flights found from {src} to {dst}."))

    hotel_res = recommend_hotels_fn(dst, max_hotel_price, min_hotel_rating, hotel_preference)
    hotels = hotel_res.get("hotels", [])
    selected_hotel = hotels[0] if hotels else None
    hotel_alternatives = hotels[1:] if len(hotels) > 1 else []
    if hotel_res.get("relaxed_filters"):
        warnings.append("Hotel filters relaxed: " + "; ".join(hotel_res["relaxed_filters"]))

    places_res = discover_places_fn(dst, interests, clamped_days)
    places = places_res.get("places", [])

    weather_res = get_weather_fn(dst, valid_start_date, clamped_days)
    weather = weather_res.get("forecast", [])

    flight_price = selected_flight["price_inr"] if selected_flight else 0
    hotel_price = selected_hotel["price_per_night_inr"] if selected_hotel else 0
    places_fees = sum(int(p.get("entry_fee_inr", 0)) for p in places)

    # Call tool wrapper for trace consistency, then compute comparison with cheaper alternatives
    estimate_budget_fn(
        flight_price_inr=flight_price,
        hotel_price_per_night_inr=hotel_price,
        days=clamped_days,
        travellers=clamped_travellers,
        places_entry_fees_inr=places_fees,
        food_travel_per_person_per_day=food_travel_per_person_per_day,
        total_budget_inr=total_budget_inr,
    )
    cheaper_flight = min(flights, key=lambda x: x["price_inr"]) if flights else None
    cheaper_hotel = min(hotels, key=lambda x: x["price_per_night_inr"]) if hotels else None
    budget_breakdown = calculate_budget(
        flight_price_inr=flight_price,
        hotel_price_per_night_inr=hotel_price,
        days=clamped_days,
        travellers=clamped_travellers,
        places_entry_fees_inr=places_fees,
        food_travel_per_person_per_day=food_travel_per_person_per_day,
        total_budget_inr=total_budget_inr,
        cheaper_flight=cheaper_flight,
        cheaper_hotel=cheaper_hotel,
    )

    day_wise = _distribute_places(places, weather, clamped_days)
    end_date = (datetime.strptime(valid_start_date, "%Y-%m-%d").date() + timedelta(days=clamped_days - 1)).isoformat()

    reasons: list[str] = []
    if selected_flight:
        reasons.append(
            f"Flight: Selected {selected_flight['airline']} {selected_flight['flight_number']} "
            f"(Rs. {selected_flight['price_inr']:,}) - {selected_flight.get('ranking_reason', 'ranked top for your preference.')}"
        )
    if selected_hotel:
        reasons.append(
            f"Hotel: Selected {selected_hotel['name']} in {selected_hotel['area']} "
            f"(Rs. {selected_hotel['price_per_night_inr']:,}/night) - {selected_hotel.get('ranking_reason', 'ranked top for your preference.')}"
        )
    if places:
        reasons.append(
            f"Places: Curated {len(places)} unique attractions in {dst} prioritising your interests "
            f"({', '.join(interests) if interests else 'top-rated sights'}) and grouping outdoor spots on clearer days."
        )
    if reasoning_override:
        reasons.append(f"Agent Notes: {reasoning_override}")

    return {
        "trip_summary": {
            "title": f"Your {clamped_days}-Day Trip to {dst}",
            "source": src,
            "destination": dst,
            "start_date": valid_start_date,
            "end_date": end_date,
            "days": clamped_days,
            "travellers": clamped_travellers,
            "total_estimated_cost_inr": budget_breakdown["total_inr"],
            "warnings": warnings,
        },
        "flight_selected": selected_flight,
        "flight_alternatives": flight_alternatives,
        "hotel_recommended": selected_hotel,
        "hotel_alternatives": hotel_alternatives,
        "weather": weather,
        "day_wise_itinerary": day_wise,
        "budget_breakdown": budget_breakdown,
        "why_we_selected_this": reasons,
        "mode": mode_label,
        "tool_trace": get_tool_trace(),
    }

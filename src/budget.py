"""Deterministic Python budget calculation and comparison."""

from __future__ import annotations

from typing import Any


def calculate_budget(
    flight_price_inr: int,
    hotel_price_per_night_inr: int,
    days: int,
    travellers: int = 1,
    places_entry_fees_inr: int = 0,
    food_travel_per_person_per_day: int = 1200,
    total_budget_inr: int | None = None,
    cheaper_flight: dict[str, Any] | None = None,
    cheaper_hotel: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Calculate trip budget in Python and compare with user's target budget."""
    days = max(1, int(days))
    travellers = max(1, int(travellers))
    nights = max(days - 1, 1)

    flights_total = int(flight_price_inr) * travellers
    hotel_total = int(hotel_price_per_night_inr) * nights
    food_travel_total = int(food_travel_per_person_per_day) * travellers * days
    activities_total = int(places_entry_fees_inr) * travellers
    grand_total = flights_total + hotel_total + food_travel_total + activities_total

    status = "not_specified"
    difference = 0
    suggestion = ""

    if total_budget_inr is not None and total_budget_inr > 0:
        difference = int(total_budget_inr) - grand_total
        if difference > 0:
            status = "under"
        elif difference < 0:
            status = "over"
            if cheaper_hotel and cheaper_hotel.get("price_per_night_inr", hotel_price_per_night_inr) < hotel_price_per_night_inr:
                saving = (hotel_price_per_night_inr - cheaper_hotel["price_per_night_inr"]) * nights
                suggestion = (
                    f"Switch to {cheaper_hotel['name']} (Rs. {cheaper_hotel['price_per_night_inr']:,}/night) "
                    f"to save Rs. {saving:,} on accommodation."
                )
            elif cheaper_flight and cheaper_flight.get("price_inr", flight_price_inr) < flight_price_inr:
                saving = (flight_price_inr - cheaper_flight["price_inr"]) * travellers
                suggestion = (
                    f"Switch to {cheaper_flight['airline']} {cheaper_flight['flight_number']} "
                    f"(Rs. {cheaper_flight['price_inr']:,}) to save Rs. {saving:,} on flights."
                )
            else:
                suggestion = "Consider reducing trip duration by 1 day or lowering daily food/local travel allowance."
        else:
            status = "exact"

    return {
        "flights_inr": flights_total,
        "hotel_inr": hotel_total,
        "food_and_local_travel_inr": food_travel_total,
        "activities_inr": activities_total,
        "total_inr": grand_total,
        "nights": nights,
        "days": days,
        "travellers": travellers,
        "food_travel_per_person_per_day_inr": int(food_travel_per_person_per_day),
        "user_budget_inr": int(total_budget_inr) if total_budget_inr else None,
        "budget_status": status,
        "difference_inr": difference,
        "cost_saving_suggestion": suggestion,
        "assumptions": (
            f"Hotel calculated for {nights} night(s) = max(days - 1, 1); "
            f"food & local travel at Rs. {food_travel_per_person_per_day:,} per person per day."
        ),
    }

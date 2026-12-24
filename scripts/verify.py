"""Smoke verification script for the Delhi -> Goa 3-day example."""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.planner import build_itinerary  # noqa: E402

REQUIRED_KEYS = {
    "trip_summary",
    "flight_selected",
    "flight_alternatives",
    "hotel_recommended",
    "hotel_alternatives",
    "weather",
    "day_wise_itinerary",
    "budget_breakdown",
    "why_we_selected_this",
    "mode",
    "tool_trace",
}


def main() -> int:
    """Run the Delhi -> Goa 3-day smoke test and write sample_output.json."""
    start = (date.today() + timedelta(days=1)).isoformat()
    itinerary = build_itinerary(
        source="Delhi",
        destination="Goa",
        start_date=start,
        days=3,
        travellers=1,
        total_budget_inr=20000,
        flight_preference="best_value",
        hotel_preference="best_value",
        max_hotel_price=6000,
        min_hotel_rating=4.0,
        interests=["Beach", "Heritage"],
    )

    missing = REQUIRED_KEYS - set(itinerary.keys())
    if missing:
        print(f"ERROR: Missing top-level keys: {missing}")
        return 1

    if len(itinerary["day_wise_itinerary"]) != 3:
        print(f"ERROR: Expected 3 days, got {len(itinerary['day_wise_itinerary'])}")
        return 1

    sample_path = PROJECT_ROOT / "sample_output.json"
    sample_path.write_text(json.dumps(itinerary, indent=2), encoding="utf-8")

    summary = itinerary["trip_summary"]
    flight = itinerary["flight_selected"]
    hotel = itinerary["hotel_recommended"]
    budget = itinerary["budget_breakdown"]

    print(f"Trip: {summary['title']} ({summary['start_date']} to {summary['end_date']})")
    print(f"Flight: {flight['airline']} {flight['flight_number']} - Rs. {flight['price_inr']:,}")
    print(f"Hotel: {hotel['name']} ({hotel['area']}) - Rs. {hotel['price_per_night_inr']:,}/night")
    for day in itinerary["day_wise_itinerary"]:
        names = ", ".join(p["name"] for p in day["places"])
        print(f"Day {day['day']} ({day['date']}): {names}")
    print(f"Budget Total: Rs. {budget['total_inr']:,}")
    print(f"Wrote {sample_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

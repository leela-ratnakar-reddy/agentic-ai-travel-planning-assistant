"""Unit tests for the five LangChain tools and deterministic planner."""

from __future__ import annotations

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.budget import calculate_budget  # noqa: E402
from src.planner import build_itinerary  # noqa: E402
from src.tools import (  # noqa: E402
    discover_places_fn,
    get_weather_fn,
    recommend_hotels_fn,
    search_flights_fn,
)


class TestTravelTools(unittest.TestCase):
    """Test suite for flight, hotel, places, weather, budget, and planner."""

    def test_search_flights_cheapest_and_fastest(self) -> None:
        cheapest = search_flights_fn("Delhi", "Goa", "cheapest")
        self.assertTrue(cheapest["route_found"])
        flights = cheapest["flights"]
        self.assertTrue(all(f["source"] == "Delhi" and f["destination"] == "Goa" for f in flights))
        prices = [f["price_inr"] for f in flights]
        self.assertEqual(prices, sorted(prices))

        fastest = search_flights_fn("Delhi", "Goa", "fastest")
        durations = [f["duration_hours"] for f in fastest["flights"]]
        self.assertEqual(durations, sorted(durations))

    def test_recommend_hotels_relaxes_filters(self) -> None:
        res = recommend_hotels_fn("Goa", max_price_per_night=100, min_rating=4.9, preference="cheapest")
        self.assertTrue(res["found"])
        self.assertGreater(len(res["hotels"]), 0)
        self.assertGreater(len(res["relaxed_filters"]), 0)

    def test_discover_places_unique_and_interest_boosted(self) -> None:
        res = discover_places_fn("Goa", interests=["Beach", "Heritage"], days=3)
        places = res["places"]
        names = [p["name"] for p in places]
        self.assertEqual(len(names), len(set(names)))
        self.assertTrue(all(p["city"] == "Goa" for p in places))
        self.assertIn(places[0]["category"], {"Beach", "Heritage"})

    def test_budget_calculation(self) -> None:
        b = calculate_budget(
            flight_price_inr=4800,
            hotel_price_per_night_inr=3200,
            days=3,
            travellers=2,
            places_entry_fees_inr=500,
            food_travel_per_person_per_day=1200,
            total_budget_inr=25000,
        )
        self.assertEqual(b["nights"], 2)
        self.assertEqual(b["flights_inr"], 9600)
        self.assertEqual(b["hotel_inr"], 6400)
        self.assertEqual(b["food_and_local_travel_inr"], 7200)
        self.assertEqual(b["activities_inr"], 1000)
        self.assertEqual(b["total_inr"], 24200)
        self.assertEqual(b["budget_status"], "under")
        self.assertEqual(b["difference_inr"], 800)

    @patch("src.weather.requests.get", side_effect=ConnectionError("offline"))
    def test_weather_fallback_on_api_failure(self, _mock_get: object) -> None:
        start = (date.today() + timedelta(days=1)).isoformat()
        res = get_weather_fn("Goa", start, days=3)
        forecast = res["forecast"]
        self.assertEqual(len(forecast), 3)
        self.assertTrue(all("Estimate" in day["source"] for day in forecast))

    @patch("src.weather.requests.get", side_effect=ConnectionError("offline"))
    def test_build_itinerary_delhi_to_goa(self, _mock_get: object) -> None:
        start = (date.today() + timedelta(days=1)).isoformat()
        itinerary = build_itinerary("Delhi", "Goa", start_date=start, days=3, travellers=1)
        expected_keys = {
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
        self.assertTrue(expected_keys.issubset(itinerary.keys()))
        self.assertEqual(len(itinerary["day_wise_itinerary"]), 3)
        all_places = [p["name"] for d in itinerary["day_wise_itinerary"] for p in d["places"]]
        self.assertEqual(len(all_places), len(set(all_places)))
        b = itinerary["budget_breakdown"]
        self.assertEqual(
            b["total_inr"],
            b["flights_inr"] + b["hotel_inr"] + b["food_and_local_travel_inr"] + b["activities_inr"],
        )


if __name__ == "__main__":
    unittest.main()

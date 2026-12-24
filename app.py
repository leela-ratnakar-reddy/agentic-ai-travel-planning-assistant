"""Streamlit UI for the Agentic AI-Based Travel Planning Assistant."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

import pandas as pd
import streamlit as st

from src.agent import detect_llm_provider, run_travel_agent
from src.data_loader import DataLoadError, get_available_cities

st.set_page_config(
    page_title="Agentic AI Travel Planning Assistant",
    page_icon="✈️",
    layout="wide",
)

INTEREST_OPTIONS = [
    "Beach",
    "Heritage",
    "Nature",
    "Food",
    "Shopping",
    "Adventure",
    "Museum",
    "Religious",
]


@st.cache_data
def cached_cities() -> dict[str, list[str]]:
    """Load and cache available source and destination cities."""
    return get_available_cities()


def format_inr(amount: int | float) -> str:
    """Format an amount in Indian style with Rs. prefix."""
    return f"Rs. {int(round(amount)):,}"


def itinerary_to_markdown(data: dict[str, Any]) -> str:
    """Convert the structured itinerary dictionary to a clean Markdown document."""
    summary = data["trip_summary"]
    flight = data.get("flight_selected")
    hotel = data.get("hotel_recommended")
    budget = data["budget_breakdown"]

    lines = [
        f"# {summary['title']}",
        f"- **Route:** {summary['source']} -> {summary['destination']}",
        f"- **Dates:** {summary['start_date']} to {summary['end_date']} ({summary['days']} days)",
        f"- **Travellers:** {summary['travellers']}",
        f"- **Mode:** {data['mode']}",
        f"- **Total Estimated Cost:** {format_inr(budget['total_inr'])}",
        "",
        "## Flight Selected",
    ]
    if flight:
        lines.append(
            f"- **{flight['airline']} ({flight['flight_number']})**: "
            f"Departs {flight['departure_time']}, Arrives {flight['arrival_time']} "
            f"({flight['duration_hours']}h, {flight['stops']} stops) - {format_inr(flight['price_inr'])}"
        )
    else:
        lines.append("- No direct flight available in dataset for this route.")

    lines.append("\n## Hotel Recommended")
    if hotel:
        lines.append(
            f"- **{hotel['name']}** ({hotel['area']}, {hotel['stars']}-star, {hotel['rating']}/5) - "
            f"{format_inr(hotel['price_per_night_inr'])}/night"
        )
    else:
        lines.append("- No hotel available.")

    lines.append("\n## Weather Forecast")
    for w in data.get("weather", []):
        lines.append(
            f"- **{w['date']}**: {w['condition']}, {w['temp_min_c']}°C - {w['temp_max_c']}°C, "
            f"Rain {w['rain_probability_pct']}% ({w['source']})"
        )

    lines.append("\n## Day-wise Itinerary")
    for day in data.get("day_wise_itinerary", []):
        lines.append(f"### Day {day['day']} ({day['date']}) - {day['weather_summary']}")
        for p in day.get("places", []):
            lines.append(
                f"- **{p['time_of_day']}**: {p['name']} ({p['category']}, {p['rating']}/5, "
                f"Entry: {format_inr(p['entry_fee_inr'])}, {p['duration_hours']}h) - {p['description']}"
            )

    lines.append("\n## Budget Breakdown")
    lines.append(f"- Flights: {format_inr(budget['flights_inr'])}")
    lines.append(f"- Hotel ({budget['nights']} nights): {format_inr(budget['hotel_inr'])}")
    lines.append(f"- Food & Local Travel: {format_inr(budget['food_and_local_travel_inr'])}")
    lines.append(f"- Activities: {format_inr(budget['activities_inr'])}")
    lines.append(f"- **Total:** {format_inr(budget['total_inr'])}")
    lines.append(f"- *Assumptions:* {budget['assumptions']}")

    lines.append("\n## Why We Selected This")
    for r in data.get("why_we_selected_this", []):
        lines.append(f"- {r}")

    return "\n".join(lines)


def main() -> None:
    """Render the Streamlit application."""
    st.title("Agentic AI Travel Planning Assistant")
    st.caption(
        "LangChain-powered trip planner - flights, hotels, places, live weather, and budget in one itinerary"
    )

    provider, _ = detect_llm_provider()
    if provider:
        st.success(f"Mode: LangChain Agent Mode ({provider})")
    else:
        st.info("Mode: Demo Planner Mode (no API key - same tools, rule-based orchestration)")

    try:
        cities = cached_cities()
    except DataLoadError as exc:
        st.error(f"Unable to load travel datasets: {exc}")
        return

    sources = cities["sources"]
    destinations = cities["destinations"]
    default_src_idx = sources.index("Delhi") if "Delhi" in sources else 0
    default_dst_idx = destinations.index("Goa") if "Goa" in destinations else 0

    with st.sidebar:
        st.header("Trip Preferences")
        source = st.selectbox("Source City", options=sources, index=default_src_idx)
        destination = st.selectbox("Destination City", options=destinations, index=default_dst_idx)
        start_date = st.date_input(
            "Start Date",
            value=date.today() + timedelta(days=1),
            min_value=date.today(),
        )
        days = st.slider("Number of Days", min_value=1, max_value=7, value=3)
        travellers = st.number_input("Number of Travellers", min_value=1, max_value=10, value=1, step=1)
        total_budget = st.number_input("Total Budget (INR)", min_value=1000, max_value=500000, value=20000, step=500)

        flight_pref_label = st.selectbox("Flight Preference", ["Best Value", "Cheapest", "Fastest"])
        hotel_pref_label = st.selectbox("Hotel Preference", ["Best Value", "Cheapest", "Highest Rated"])
        max_hotel_price = st.slider("Max Hotel Price / Night (INR)", min_value=1000, max_value=20000, value=6000, step=500)
        min_hotel_rating = st.slider("Min Hotel Rating", min_value=3.0, max_value=5.0, value=4.0, step=0.1)
        interests = st.multiselect("Interests", options=INTEREST_OPTIONS, default=["Beach", "Heritage"])
        food_allowance = st.number_input(
            "Food & Local Travel / Person / Day (INR)",
            min_value=300,
            max_value=10000,
            value=1200,
            step=100,
        )
        user_query = st.text_area(
            "Or describe your trip (optional)",
            placeholder="Plan a 3-day trip from Delhi to Goa under Rs. 20,000. I like beaches and heritage places.",
            height=80,
        )
        generate_clicked = st.button("Generate My Itinerary", type="primary", use_container_width=True)

    if "itinerary" not in st.session_state or generate_clicked:
        try:
            with st.spinner("Planning your itinerary..."):
                st.session_state["itinerary"] = run_travel_agent(
                    source=source,
                    destination=destination,
                    start_date=start_date.isoformat(),
                    days=days,
                    travellers=int(travellers),
                    total_budget_inr=int(total_budget),
                    flight_preference=flight_pref_label.lower().replace(" ", "_"),
                    hotel_preference=hotel_pref_label.lower().replace(" ", "_"),
                    max_hotel_price=int(max_hotel_price),
                    min_hotel_rating=float(min_hotel_rating),
                    interests=interests,
                    food_travel_per_person_per_day=int(food_allowance),
                    user_query=user_query,
                )
        except ValueError as exc:
            st.warning(str(exc))
            return
        except Exception as exc:
            st.error(f"Could not generate itinerary: {exc}")
            return

    data = st.session_state.get("itinerary")
    if not data:
        return

    summary = data["trip_summary"]
    for warn in summary.get("warnings", []):
        st.warning(warn)

    # 1. Trip Summary
    st.subheader(f"1. {summary['title']}")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Route", f"{summary['source']} -> {summary['destination']}")
    c2.metric("Dates", f"{summary['start_date']} ({summary['days']}d)")
    c3.metric("Travellers", str(summary["travellers"]))
    c4.metric("Total Estimated Cost", format_inr(summary["total_estimated_cost_inr"]))

    # 2. Flight Selected
    st.subheader("2. Flight Selected")
    flight = data.get("flight_selected")
    if flight:
        st.markdown(
            f"**{flight['airline']} ({flight['flight_number']})** | "
            f"{flight['departure_time']} -> {flight['arrival_time']} ({flight['duration_hours']}h, "
            f"{flight['stops']} stops) | Baggage: {flight['baggage']} | "
            f"Rating: {flight['rating']}/5 | **{format_inr(flight['price_inr'])}**"
        )
        if data.get("flight_alternatives"):
            with st.expander("Other Flight Alternatives"):
                st.dataframe(pd.DataFrame(data["flight_alternatives"])[
                    ["airline", "flight_number", "departure_time", "arrival_time", "duration_hours", "stops", "price_inr", "rating"]
                ], use_container_width=True)
    else:
        st.info("No direct flight found for this route in the dataset.")

    # 3. Hotel Recommended
    st.subheader("3. Hotel Recommended")
    hotel = data.get("hotel_recommended")
    if hotel:
        st.markdown(
            f"**{hotel['name']}** ({hotel['area']}, {hotel['stars']}-star, {hotel['rating']}/5) | "
            f"**{format_inr(hotel['price_per_night_inr'])}/night** | "
            f"{hotel['distance_from_center_km']} km from centre | "
            f"Amenities: {', '.join(hotel.get('amenities', []))}"
        )
        if data.get("hotel_alternatives"):
            with st.expander("Other Hotel Alternatives"):
                st.dataframe(pd.DataFrame(data["hotel_alternatives"])[
                    ["name", "area", "stars", "rating", "price_per_night_inr", "distance_from_center_km"]
                ], use_container_width=True)

    # 4. Weather for Each Day
    st.subheader("4. Weather for Each Day")
    weather_cols = st.columns(min(len(data.get("weather", [])) or 1, 4))
    for idx, w in enumerate(data.get("weather", [])):
        with weather_cols[idx % len(weather_cols)]:
            st.markdown(
                f"**{w['date']}**\n\n"
                f"{w['condition']} | {w['temp_min_c']}°C - {w['temp_max_c']}°C\n\n"
                f"Rain: {w['rain_probability_pct']}% | Wind: {w['wind_speed_kmh']} km/h\n\n"
                f"*{w['source']}*\n\n"
                f"Tip: {w['tip']}"
            )

    # 5. Day-wise Itinerary
    st.subheader("5. Day-wise Itinerary")
    day_tabs = st.tabs([f"Day {d['day']} ({d['date']})" for d in data.get("day_wise_itinerary", [])])
    for tab, day in zip(day_tabs, data.get("day_wise_itinerary", [])):
        with tab:
            st.caption(f"Weather: {day['weather_summary']}")
            for p in day.get("places", []):
                st.markdown(
                    f"- **{p['time_of_day']}** — **{p['name']}** "
                    f"({p['category']} | {p['rating']}/5 | Entry: {format_inr(p['entry_fee_inr'])} | {p['duration_hours']}h)\n"
                    f"  {p['description']}"
                )

    # 6. Budget Breakdown
    st.subheader("6. Budget Breakdown")
    budget = data["budget_breakdown"]
    budget_df = pd.DataFrame([
        {"Category": "Flights", "Amount (INR)": budget["flights_inr"]},
        {"Category": f"Hotel ({budget['nights']} nights)", "Amount (INR)": budget["hotel_inr"]},
        {"Category": "Food & Local Travel", "Amount (INR)": budget["food_and_local_travel_inr"]},
        {"Category": "Activities", "Amount (INR)": budget["activities_inr"]},
    ])
    b1, b2 = st.columns([1, 1])
    with b1:
        st.dataframe(budget_df, use_container_width=True, hide_index=True)
        st.caption(budget["assumptions"])
        if budget["budget_status"] == "under":
            st.success(f"Under your budget of {format_inr(budget['user_budget_inr'])} by {format_inr(budget['difference_inr'])}.")
        elif budget["budget_status"] == "over":
            st.warning(
                f"Over your budget of {format_inr(budget['user_budget_inr'])} by {format_inr(abs(budget['difference_inr']))}. "
                f"{budget['cost_saving_suggestion']}"
            )
    with b2:
        st.bar_chart(budget_df.set_index("Category"))

    # 7. Why We Selected This
    st.subheader("7. Why We Selected This")
    for reason in data.get("why_we_selected_this", []):
        st.markdown(f"- {reason}")

    # 8. Agent Reasoning and Tool Calls
    trace_label = (
        "8. Agent Reasoning and Tool Calls"
        if "LangChain Agent Mode" in data["mode"]
        else "8. Planner Tool Sequence (Demo Mode)"
    )
    with st.expander(trace_label):
        for step in data.get("tool_trace", []):
            st.markdown(f"- **`{step['tool']}`** `{step['inputs']}` -> {step['summary']}")

    # 9. Downloads
    st.subheader("9. Downloads")
    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "Download Itinerary (JSON)",
            data=json.dumps(data, indent=2),
            file_name=f"itinerary_{summary['source'].lower()}_{summary['destination'].lower()}.json",
            mime="application/json",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "Download Itinerary (Markdown)",
            data=itinerary_to_markdown(data),
            file_name=f"itinerary_{summary['source'].lower()}_{summary['destination'].lower()}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    # 10. Raw structured JSON
    with st.expander("10. Raw Structured JSON"):
        st.json(data)


if __name__ == "__main__":
    main()

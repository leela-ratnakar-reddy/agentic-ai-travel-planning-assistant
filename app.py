"""Streamlit dashboard UI for the Agentic AI-Based Travel Planning Assistant."""

from __future__ import annotations

import html
import json
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd
import streamlit as st

from src.agent import detect_llm_provider, run_travel_agent
from src.data_loader import DataLoadError, get_available_cities

st.set_page_config(
    page_title="Agentic AI Travel Planning Assistant",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="collapsed",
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

FLIGHT_PREF_MAP = {
    "Best Value": "best_value",
    "Cheapest": "cheapest",
    "Fastest": "fastest",
}

HOTEL_PREF_MAP = {
    "Best Value": "best_value",
    "Cheapest": "cheapest",
    "Highest Rated": "highest_rated",
}

PRESETS = [
    {"label": "🏖️ Goa · Beach · 3 days", "dest": "Goa", "interests": ["Beach", "Heritage"], "days": 3},
    {"label": "🏛️ Jaipur · Heritage · 3 days", "dest": "Jaipur", "interests": ["Heritage", "Museum"], "days": 3},
    {"label": "🌿 Kochi · Nature · 3 days", "dest": "Kochi", "interests": ["Nature", "Beach"], "days": 3},
    {"label": "🍽️ Hyderabad · Food · 2 days", "dest": "Hyderabad", "interests": ["Food", "Heritage"], "days": 2},
]


@st.cache_data
def cached_cities() -> dict[str, list[str]]:
    """Load and cache available source and destination cities."""
    return get_available_cities()


def format_inr(amount: int | float) -> str:
    """Format an amount in Indian style with ₹ prefix."""
    return f"₹{int(round(amount)):,}"


def format_short_date(iso_str: str) -> str:
    """Format YYYY-MM-DD as '25 Dec 2026'."""
    try:
        return datetime.strptime(iso_str, "%Y-%m-%d").strftime("%d %b %Y").lstrip("0")
    except Exception:
        return iso_str


def format_date_range(start_iso: str, end_iso: str, days: int) -> str:
    """Format a compact date range like '25–27 Dec · 3 days'."""
    try:
        s = datetime.strptime(start_iso, "%Y-%m-%d")
        e = datetime.strptime(end_iso, "%Y-%m-%d")
        if s.month == e.month and s.year == e.year:
            return f"{s.day}–{e.day} {s.strftime('%b')} · {days}d"
        return f"{s.strftime('%d %b')}–{e.strftime('%d %b')} · {days}d"
    except Exception:
        return f"{start_iso} · {days}d"


def weather_icon(condition: str) -> str:
    """Map weather condition text to an icon."""
    c = (condition or "").lower()
    if "thunder" in c:
        return "⛈️"
    if "rain" in c or "drizzle" in c or "shower" in c:
        return "🌧️"
    if "partly" in c:
        return "⛅"
    if "cloud" in c:
        return "☁️"
    if "fog" in c or "mist" in c:
        return "🌫️"
    if "snow" in c:
        return "❄️"
    if "sun" in c or "clear" in c:
        return "☀️"
    return "🌡️"


def category_icon(category: str) -> str:
    """Map place category to an icon."""
    mapping = {
        "beach": "🏖️",
        "heritage": "🏛️",
        "nature": "🌿",
        "food": "🍽️",
        "shopping": "🛍️",
        "adventure": "🎢",
        "museum": "🖼️",
        "religious": "🛕",
    }
    return mapping.get((category or "").strip().lower(), "📍")


def time_badge(time_of_day: str) -> str:
    """Map time of day to a badge with icon."""
    t = (time_of_day or "").strip().lower()
    icons = {"morning": "🌅", "afternoon": "☀️", "evening": "🌇", "night": "🌙"}
    return f"{icons.get(t, '🕒')} {time_of_day or 'Daytime'}"


def truncate_line(text: str, max_len: int = 95) -> str:
    """Truncate text cleanly to a single short line."""
    clean = " ".join((text or "").split())
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip() + "…"


def inject_css() -> None:
    """Inject defensive custom CSS for the travel dashboard theme."""
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"], [data-testid="collapsedControl"] {
            display: none !important;
        }
        .stApp {
            background-color: #F6F9FB;
            color: #102A3C;
        }
        .block-container {
            max-width: 1180px;
            padding-top: 1.25rem;
            padding-bottom: 2.5rem;
        }
        .hero-banner {
            position: relative;
            overflow: hidden;
            background: linear-gradient(135deg, #0B3556 0%, #0E7C7B 100%);
            color: #FFFFFF;
            border-radius: 20px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1rem;
            box-shadow: 0 10px 28px rgba(11, 53, 86, 0.14);
        }
        .hero-glow {
            position: absolute;
            right: -40px;
            top: -40px;
            width: 200px;
            height: 200px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(255,122,89,0.35) 0%, rgba(244,183,64,0.12) 55%, transparent 72%);
            pointer-events: none;
        }
        .hero-flex {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 1rem;
            position: relative;
            z-index: 1;
        }
        .hero-eyebrow {
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.12em;
            text-transform: uppercase;
            color: #F4B740;
            margin-bottom: 0.25rem;
        }
        .hero-title {
            font-size: 1.85rem;
            font-weight: 800;
            line-height: 1.15;
            margin: 0 0 0.35rem 0;
            color: #FFFFFF;
        }
        .hero-sub {
            font-size: 0.95rem;
            color: rgba(255, 255, 255, 0.88);
            margin: 0;
        }
        .hero-badges {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            align-items: center;
        }
        .hero-chip {
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.25);
            color: #FFFFFF;
            padding: 0.4rem 0.85rem;
            border-radius: 999px;
            font-size: 0.84rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .mode-pill {
            background: rgba(16, 42, 60, 0.55);
            border: 1px solid rgba(255, 255, 255, 0.22);
            color: #FFFFFF;
            padding: 0.4rem 0.85rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .travel-card {
            background: #FFFFFF;
            border: 1px solid #E2EDF2;
            border-radius: 18px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 4px 16px rgba(16, 42, 60, 0.04);
            margin-bottom: 0.85rem;
        }
        .card-header-row {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: flex-start;
            gap: 0.75rem;
            margin-bottom: 0.6rem;
        }
        .card-title {
            font-size: 1.08rem;
            font-weight: 700;
            color: #102A3C;
            margin: 0;
        }
        .card-muted {
            font-size: 0.85rem;
            color: #5B7183;
            margin: 0.15rem 0 0 0;
        }
        .price-big {
            font-size: 1.35rem;
            font-weight: 800;
            color: #0E7C7B;
            white-space: nowrap;
        }
        .price-sub {
            font-size: 0.75rem;
            color: #5B7183;
            text-align: right;
        }
        .chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.4rem;
            margin-top: 0.5rem;
        }
        .chip {
            display: inline-block;
            background: #F0F6F8;
            color: #102A3C;
            border: 1px solid #DCE8EE;
            border-radius: 999px;
            padding: 0.22rem 0.65rem;
            font-size: 0.78rem;
            font-weight: 600;
        }
        .chip-teal {
            background: #E6F4F4;
            color: #0E7C7B;
            border-color: #BFE3E2;
        }
        .chip-coral {
            background: #FFF0EC;
            color: #D95338;
            border-color: #FFD3C7;
        }
        .flight-timeline {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.6rem;
            background: #F6F9FB;
            border-radius: 12px;
            padding: 0.65rem 0.9rem;
            margin: 0.5rem 0;
            font-size: 0.9rem;
            font-weight: 600;
            color: #102A3C;
        }
        .flight-line {
            flex: 1;
            min-width: 110px;
            text-align: center;
            color: #5B7183;
            font-size: 0.8rem;
            border-bottom: 2px dashed #C7D9E2;
            padding-bottom: 0.2rem;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2EDF2;
            border-radius: 16px;
            padding: 0.85rem 1rem;
            box-shadow: 0 3px 12px rgba(16, 42, 60, 0.04);
            height: 100%;
        }
        .kpi-label {
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #5B7183;
            margin-bottom: 0.2rem;
        }
        .kpi-value {
            font-size: 1.25rem;
            font-weight: 800;
            color: #102A3C;
            line-height: 1.2;
        }
        .budget-bar-wrap {
            background: #E2EDF2;
            border-radius: 999px;
            height: 10px;
            overflow: hidden;
            margin: 0.45rem 0 0.25rem 0;
        }
        .budget-bar-fill {
            height: 100%;
            border-radius: 999px;
            transition: width 0.3s ease;
        }
        .weather-card {
            background: #FFFFFF;
            border: 1px solid #E2EDF2;
            border-radius: 16px;
            padding: 0.85rem 0.9rem;
            text-align: center;
            box-shadow: 0 3px 10px rgba(16, 42, 60, 0.03);
            height: 100%;
        }
        .timeline-item {
            position: relative;
            padding-left: 1.25rem;
            border-left: 2px solid #BFE3E2;
            margin-left: 0.4rem;
            padding-bottom: 0.85rem;
        }
        .timeline-dot {
            position: absolute;
            left: -7px;
            top: 0.35rem;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: #0E7C7B;
            border: 2px solid #FFFFFF;
            box-shadow: 0 0 0 2px #BFE3E2;
        }
        .step-flow {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 0.45rem;
            margin: 0.5rem 0 1rem 0;
        }
        .step-pill {
            background: #FFFFFF;
            border: 1px solid #DCE8EE;
            border-radius: 999px;
            padding: 0.35rem 0.75rem;
            font-size: 0.82rem;
            font-weight: 600;
            color: #102A3C;
        }
        .hint-chip {
            display: inline-block;
            background: #FFF8E6;
            color: #9A6700;
            border: 1px solid #F4B740;
            border-radius: 999px;
            padding: 0.25rem 0.75rem;
            font-size: 0.8rem;
            font-weight: 600;
            margin-top: 0.35rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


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


def _init_builder_state(sources: list[str], destinations: list[str]) -> None:
    """Initialise session_state defaults for the trip builder."""
    defaults = {
        "tb_source": "Delhi" if "Delhi" in sources else sources[0],
        "tb_destination": "Goa" if "Goa" in destinations else destinations[0],
        "tb_start_date": date.today() + timedelta(days=1),
        "tb_days": 3,
        "tb_travellers": 1,
        "tb_budget": 20000,
        "tb_interests": ["Beach", "Heritage"],
        "tb_flight_pref": "Best Value",
        "tb_hotel_pref": "Best Value",
        "tb_max_hotel_price": 6000,
        "tb_min_hotel_rating": 4.0,
        "tb_food_allowance": 1200,
        "tb_user_query": "",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _current_input_signature() -> tuple[Any, ...]:
    """Return a hashable tuple of current builder inputs."""
    return (
        st.session_state["tb_source"],
        st.session_state["tb_destination"],
        str(st.session_state["tb_start_date"]),
        int(st.session_state["tb_days"]),
        int(st.session_state["tb_travellers"]),
        int(st.session_state["tb_budget"]),
        tuple(st.session_state["tb_interests"] or []),
        st.session_state["tb_flight_pref"],
        st.session_state["tb_hotel_pref"],
        int(st.session_state["tb_max_hotel_price"]),
        float(st.session_state["tb_min_hotel_rating"]),
        int(st.session_state["tb_food_allowance"]),
        st.session_state["tb_user_query"].strip(),
    )


def render_hero(source: str, destination: str, days: int, provider: str | None) -> None:
    """Render the top gradient hero banner."""
    mode_text = f"● LangChain Agent · {provider}" if provider else "● Demo Planner"
    route_text = f"{html.escape(source)} ✈ {html.escape(destination)} · {days} days"
    st.markdown(
        f"""
        <div class="hero-banner">
            <div class="hero-glow"></div>
            <div class="hero-flex">
                <div>
                    <div class="hero-eyebrow">AGENTIC AI TRAVEL PLANNER</div>
                    <h1 class="hero-title">Plan smarter. Travel lighter.</h1>
                    <p class="hero-sub">Flights, stays, places, weather and budget — one smart itinerary.</p>
                </div>
                <div class="hero-badges">
                    <span class="hero-chip">{route_text}</span>
                    <span class="mode-pill">{html.escape(mode_text)}</span>
                    <span class="mode-pill">Sample flights &amp; stays · Live weather</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_trip_builder(sources: list[str], destinations: list[str]) -> bool:
    """Render the compact trip builder card and return True if generation is triggered."""
    triggered = False

    with st.container(border=True):
        st.markdown("#### ✈️ Build your trip")

        r1c1, r1c2, r1c3, r1c4 = st.columns([3, 0.7, 3, 2.3])
        with r1c1:
            st.selectbox("From", options=sources, key="tb_source")
        with r1c2:
            st.markdown("<div style='height:1.7rem'></div>", unsafe_allow_html=True)
            if st.button("⇄", key="swap_cities_btn", help="Swap source and destination", use_container_width=True):
                old_src = st.session_state["tb_source"]
                old_dst = st.session_state["tb_destination"]
                if old_dst in sources and old_src in destinations:
                    st.session_state["tb_source"] = old_dst
                    st.session_state["tb_destination"] = old_src
                    st.rerun()
        with r1c3:
            st.selectbox("To", options=destinations, key="tb_destination")
        with r1c4:
            st.date_input("Start date", min_value=date.today(), key="tb_start_date")

        r2c1, r2c2, r2c3 = st.columns([2, 1.2, 1.5])
        with r2c1:
            st.slider(f"Days ({st.session_state['tb_days']})", min_value=1, max_value=7, key="tb_days")
        with r2c2:
            st.number_input("Travellers", min_value=1, max_value=10, step=1, key="tb_travellers")
        with r2c3:
            st.number_input("Budget (₹)", min_value=1000, max_value=500000, step=500, key="tb_budget")

        if hasattr(st, "pills"):
            st.pills("Interests", options=INTEREST_OPTIONS, selection_mode="multi", key="tb_interests")
        else:
            st.multiselect("Interests", options=INTEREST_OPTIONS, key="tb_interests")

        r4c1, r4c2 = st.columns(2)
        with r4c1:
            if hasattr(st, "segmented_control"):
                st.segmented_control("Flight preference", options=list(FLIGHT_PREF_MAP.keys()), key="tb_flight_pref")
            else:
                st.radio("Flight preference", options=list(FLIGHT_PREF_MAP.keys()), horizontal=True, key="tb_flight_pref")
        with r4c2:
            if hasattr(st, "segmented_control"):
                st.segmented_control("Hotel preference", options=list(HOTEL_PREF_MAP.keys()), key="tb_hotel_pref")
            else:
                st.radio("Hotel preference", options=list(HOTEL_PREF_MAP.keys()), horizontal=True, key="tb_hotel_pref")

        with st.expander("Advanced"):
            ac1, ac2, ac3 = st.columns(3)
            with ac1:
                st.slider("Max hotel price / night (₹)", min_value=1000, max_value=20000, step=500, key="tb_max_hotel_price")
            with ac2:
                st.slider("Min hotel rating", min_value=3.0, max_value=5.0, step=0.1, key="tb_min_hotel_rating")
            with ac3:
                st.number_input("Food & local travel / person / day (₹)", min_value=300, max_value=10000, step=100, key="tb_food_allowance")
            st.text_area(
                "Describe your trip (optional)",
                placeholder="Plan a 3-day trip from Delhi to Goa under ₹20,000. I like beaches and heritage places.",
                height=70,
                key="tb_user_query",
            )

        btn_col, hint_col = st.columns([2, 3])
        with btn_col:
            if st.button("✨ Generate My Itinerary", type="primary", use_container_width=True):
                triggered = True
        with hint_col:
            last_sig = st.session_state.get("last_generated_sig")
            if last_sig is not None and last_sig != _current_input_signature() and not triggered:
                st.markdown('<span class="hint-chip">Inputs changed — generate again to update.</span>', unsafe_allow_html=True)

    p_cols = st.columns(len(PRESETS))
    for col, preset in zip(p_cols, PRESETS):
        with col:
            if st.button(preset["label"], key=f"preset_{preset['dest']}", use_container_width=True):
                st.session_state["tb_destination"] = preset["dest"]
                st.session_state["tb_source"] = "Mumbai" if preset["dest"] == "Delhi" else "Delhi"
                st.session_state["tb_interests"] = preset["interests"]
                st.session_state["tb_days"] = preset["days"]
                triggered = True

    return triggered


def render_kpi_strip(data: dict[str, Any]) -> None:
    """Render the four KPI cards and slim budget progress bar."""
    summary = data["trip_summary"]
    budget = data["budget_breakdown"]
    total = budget["total_inr"]
    user_budget = budget.get("user_budget_inr") or 0

    if budget["budget_status"] == "under":
        status_text = f"Under by {format_inr(budget['difference_inr'])}"
        status_color = "#0E7C7B"
    elif budget["budget_status"] == "over":
        status_text = f"Over by {format_inr(abs(budget['difference_inr']))}"
        status_color = "#D95338"
    else:
        status_text = "On budget"
        status_color = "#0E7C7B"

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Total Cost</div>'
            f'<div class="kpi-value" style="color:#0E7C7B">{format_inr(total)}</div></div>',
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Route</div>'
            f'<div class="kpi-value">{html.escape(summary["source"])} → {html.escape(summary["destination"])}</div></div>',
            unsafe_allow_html=True,
        )
    with k3:
        date_str = format_date_range(summary["start_date"], summary["end_date"], summary["days"])
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Dates</div>'
            f'<div class="kpi-value">{html.escape(date_str)}</div></div>',
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f'<div class="kpi-card"><div class="kpi-label">Budget Status</div>'
            f'<div class="kpi-value" style="color:{status_color}">{html.escape(status_text)}</div></div>',
            unsafe_allow_html=True,
        )

    if user_budget > 0:
        pct = int(round((total / user_budget) * 100))
        fill_pct = min(pct, 100)
        bar_color = "#FF7A59" if pct > 100 else "#0E7C7B"
        st.markdown(
            f"""
            <div class="budget-bar-wrap">
                <div class="budget-bar-fill" style="width:{fill_pct}%; background:{bar_color};"></div>
            </div>
            <div style="font-size:0.78rem; color:#5B7183; margin-bottom:0.65rem;">
                {pct}% of {format_inr(user_budget)} budget
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_overview(data: dict[str, Any]) -> None:
    """Render Tab 1: Flight card, Hotel card, Weather strip, and Alternatives."""
    flight = data.get("flight_selected")
    if flight:
        stops_label = "Non-stop" if flight["stops"] == 0 else ("1 stop" if flight["stops"] == 1 else f"{flight['stops']} stops")
        dur_h = int(flight["duration_hours"])
        dur_m = int(round((flight["duration_hours"] - dur_h) * 60))
        dur_str = f"{dur_h}h {dur_m:02d}m" if dur_m else f"{dur_h}h"
        st.markdown(
            f"""
            <div class="travel-card">
                <div class="card-header-row">
                    <div>
                        <div class="card-title">✈️ {html.escape(flight['airline'])} · {html.escape(flight['flight_number'])}</div>
                    </div>
                    <div>
                        <div class="price-big">{format_inr(flight['price_inr'])}</div>
                        <div class="price-sub">per traveller</div>
                    </div>
                </div>
                <div class="flight-timeline">
                    <span>{html.escape(flight['departure_time'])} {html.escape(flight['source'])}</span>
                    <span class="flight-line">✈ {dur_str} · {stops_label}</span>
                    <span>{html.escape(flight['arrival_time'])} {html.escape(flight['destination'])}</span>
                </div>
                <div class="chip-row">
                    <span class="chip">🧳 {html.escape(flight['baggage'])}</span>
                    <span class="chip">⭐ {flight['rating']}/5</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="travel-card"><div class="card-title">✈️ No direct flight found</div>'
            '<p class="card-muted">No direct flight exists for this route in the dataset.</p></div>',
            unsafe_allow_html=True,
        )

    if data.get("flight_alternatives"):
        with st.expander("Other flights"):
            alt_df = pd.DataFrame(data["flight_alternatives"])[
                ["airline", "flight_number", "departure_time", "arrival_time", "duration_hours", "stops", "price_inr", "rating"]
            ].rename(columns={
                "airline": "Airline",
                "flight_number": "Flight",
                "departure_time": "Departs",
                "arrival_time": "Arrives",
                "duration_hours": "Duration (h)",
                "stops": "Stops",
                "price_inr": "Price (₹)",
                "rating": "Rating",
            })
            st.dataframe(alt_df, use_container_width=True, hide_index=True)

    hotel = data.get("hotel_recommended")
    if hotel:
        stars_str = "★" * int(hotel["stars"])
        amenities_html = "".join(f'<span class="chip">{html.escape(a)}</span>' for a in hotel.get("amenities", []))
        st.markdown(
            f"""
            <div class="travel-card">
                <div class="card-header-row">
                    <div>
                        <div class="card-title">🏨 {html.escape(hotel['name'])}</div>
                        <div class="card-muted">{html.escape(hotel['area'])} · <span style="color:#F4B740">{stars_str}</span> · ⭐ {hotel['rating']}/5</div>
                    </div>
                    <div>
                        <div class="price-big">{format_inr(hotel['price_per_night_inr'])}</div>
                        <div class="price-sub">per night</div>
                    </div>
                </div>
                <div class="chip-row">
                    <span class="chip chip-teal">📍 {hotel['distance_from_center_km']} km from centre</span>
                    {amenities_html}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="travel-card"><div class="card-title">🏨 No hotel matched</div>'
            '<p class="card-muted">No hotels were found for this destination.</p></div>',
            unsafe_allow_html=True,
        )

    if data.get("hotel_alternatives"):
        with st.expander("Other hotels"):
            h_df = pd.DataFrame(data["hotel_alternatives"])[
                ["name", "area", "stars", "rating", "price_per_night_inr", "distance_from_center_km"]
            ].rename(columns={
                "name": "Hotel",
                "area": "Area",
                "stars": "Stars",
                "rating": "Rating",
                "price_per_night_inr": "Price / Night (₹)",
                "distance_from_center_km": "Centre (km)",
            })
            st.dataframe(h_df, use_container_width=True, hide_index=True)

    weather = data.get("weather", [])
    if weather:
        w_cols = st.columns(min(len(weather), 4))
        for idx, w in enumerate(weather):
            icon = weather_icon(w["condition"])
            src_short = "Live forecast" if "live" in w["source"].lower() else "Estimate"
            with w_cols[idx % len(w_cols)]:
                st.markdown(
                    f"""
                    <div class="weather-card">
                        <div style="font-size:0.78rem; font-weight:700; color:#5B7183;">{html.escape(format_short_date(w['date']))}</div>
                        <div style="font-size:1.75rem; margin:0.2rem 0;">{icon}</div>
                        <div style="font-size:0.88rem; font-weight:700; color:#102A3C;">{html.escape(w['condition'])}</div>
                        <div style="font-size:0.84rem; color:#102A3C; margin-top:0.2rem;">{w['temp_min_c']}° – {w['temp_max_c']}°C</div>
                        <div style="font-size:0.78rem; color:#0E7C7B; margin-top:0.15rem;">💧 {w['rain_probability_pct']}%</div>
                        <div style="font-size:0.7rem; color:#5B7183; margin-top:0.25rem;">{src_short}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_itinerary(data: dict[str, Any]) -> None:
    """Render Tab 2: Day selector and vertical timeline of place cards."""
    days = data.get("day_wise_itinerary", [])
    weather_list = data.get("weather", [])
    if not days:
        st.info("No places scheduled.")
        return

    day_labels = [f"Day {d['day']} · {format_short_date(d['date'])}" for d in days]
    day_tabs = st.tabs(day_labels)

    for idx, (tab, day) in enumerate(zip(day_tabs, days)):
        with tab:
            w = weather_list[idx] if idx < len(weather_list) else {}
            if w:
                icon = weather_icon(w.get("condition", ""))
                st.markdown(
                    f'<div class="chip-row" style="margin-bottom:0.75rem;">'
                    f'<span class="chip chip-teal">{icon} {html.escape(w.get("condition", ""))} · {w.get("temp_min_c", "")}°–{w.get("temp_max_c", "")}°C</span>'
                    f'<span class="chip">💡 {html.escape(w.get("tip", ""))}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            for p in day.get("places", []):
                fee_str = "Free entry" if int(p["entry_fee_inr"]) == 0 else format_inr(p["entry_fee_inr"])
                c_icon = category_icon(p["category"])
                t_badge = time_badge(p["time_of_day"])
                short_desc = truncate_line(p.get("description", ""))
                st.markdown(
                    f"""
                    <div class="timeline-item">
                        <div class="timeline-dot"></div>
                        <div class="travel-card" style="margin-bottom:0;">
                            <div class="card-header-row" style="margin-bottom:0.3rem;">
                                <div>
                                    <span class="chip" style="margin-bottom:0.35rem;">{html.escape(t_badge)}</span>
                                    <div class="card-title">{html.escape(p['name'])}</div>
                                </div>
                            </div>
                            <div class="chip-row" style="margin-top:0.25rem;">
                                <span class="chip chip-teal">{c_icon} {html.escape(p['category'])}</span>
                                <span class="chip">⭐ {p['rating']}/5</span>
                                <span class="chip">🎟️ {html.escape(fee_str)}</span>
                                <span class="chip">⏱ {p['duration_hours']}h</span>
                            </div>
                            <p class="card-muted" style="margin-top:0.45rem;">{html.escape(short_desc)}</p>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_budget(data: dict[str, Any]) -> None:
    """Render Tab 3: Category breakdown cards, themed bar chart, and status."""
    budget = data["budget_breakdown"]
    total = max(budget["total_inr"], 1)

    rows = [
        ("✈️ Flights", budget["flights_inr"]),
        (f"🏨 Hotel ({budget['nights']} nights)", budget["hotel_inr"]),
        ("🍽️ Food & local travel", budget["food_and_local_travel_inr"]),
        ("🎟️ Activities", budget["activities_inr"]),
    ]

    left, right = st.columns([1.15, 1])
    with left:
        for label, amt in rows:
            pct = int(round((amt / total) * 100))
            st.markdown(
                f"""
                <div class="travel-card" style="padding:0.75rem 1rem; margin-bottom:0.55rem;">
                    <div class="card-header-row" style="margin-bottom:0; align-items:center;">
                        <div style="font-weight:700; color:#102A3C;">{html.escape(label)}</div>
                        <div style="text-align:right;">
                            <span style="font-weight:800; color:#0E7C7B; font-size:1.05rem;">{format_inr(amt)}</span>
                            <span class="chip" style="margin-left:0.4rem;">{pct}%</span>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            f"""
            <div class="travel-card" style="padding:0.85rem 1rem; background:#F0F6F8;">
                <div class="card-header-row" style="margin-bottom:0; align-items:center;">
                    <div style="font-weight:800; font-size:1.05rem; color:#102A3C;">💰 Total Estimated Cost</div>
                    <div style="font-weight:800; font-size:1.3rem; color:#0B3556;">{format_inr(budget['total_inr'])}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if budget["budget_status"] == "under":
            st.markdown(
                f'<div class="travel-card" style="border-color:#BFE3E2; background:#E6F4F4; padding:0.75rem 1rem;">'
                f'<strong>✅ Under budget by {format_inr(budget["difference_inr"])}</strong></div>',
                unsafe_allow_html=True,
            )
        elif budget["budget_status"] == "over":
            st.markdown(
                f'<div class="travel-card" style="border-color:#FFD3C7; background:#FFF0EC; padding:0.75rem 1rem;">'
                f'<strong>⚠️ Over budget by {format_inr(abs(budget["difference_inr"]))}</strong>'
                f'<div class="card-muted" style="color:#102A3C; margin-top:0.25rem;">{html.escape(budget.get("cost_saving_suggestion", ""))}</div></div>',
                unsafe_allow_html=True,
            )

    with right:
        chart_df = pd.DataFrame({"Category": [r[0] for r in rows], "INR": [r[1] for r in rows]}).set_index("Category")
        st.bar_chart(chart_df, color="#0E7C7B")

    st.caption(budget["assumptions"])


def render_why(data: dict[str, Any]) -> None:
    """Render Tab 4: Three icon cards (+ Overall if needed) from why_we_selected_this."""
    reasons = data.get("why_we_selected_this", [])
    buckets: dict[str, list[str]] = {
        "✈️ Flight choice": [],
        "🏨 Hotel choice": [],
        "📍 Places & weather": [],
        "💡 Overall": [],
    }
    for r in reasons:
        first_sentence = r.split(". ")[0].strip()
        if not first_sentence.endswith("."):
            first_sentence += "."
        low = r.lower()
        if "flight" in low or "airline" in low:
            buckets["✈️ Flight choice"].append(first_sentence)
        elif "hotel" in low or "stay" in low:
            buckets["🏨 Hotel choice"].append(first_sentence)
        elif "place" in low or "weather" in low or "attraction" in low:
            buckets["📍 Places & weather"].append(first_sentence)
        else:
            buckets["💡 Overall"].append(first_sentence)

    active_cards = [(title, items) for title, items in buckets.items() if items]
    if not active_cards:
        st.info("No reasoning details available.")
        return

    cols = st.columns(min(len(active_cards), 3))
    for idx, (title, items) in enumerate(active_cards):
        items_html = "".join(f'<p class="card-muted" style="color:#102A3C; margin-top:0.35rem;">{html.escape(it)}</p>' for it in items)
        with cols[idx % len(cols)]:
            st.markdown(
                f'<div class="travel-card"><div class="card-title">{html.escape(title)}</div>{items_html}</div>',
                unsafe_allow_html=True,
            )


def render_details(data: dict[str, Any]) -> None:
    """Render Tab 5: Tool trace flow, downloads, mode note, and raw JSON."""
    trace = data.get("tool_trace", [])
    circled = ["①", "②", "③", "④", "⑤", "⑥"]
    if trace:
        pills = []
        for idx, step in enumerate(trace):
            num = circled[idx] if idx < len(circled) else f"{idx + 1}."
            pills.append(f'<span class="step-pill">{num} {html.escape(step["tool"])}</span>')
        st.markdown(f'<div class="step-flow">{" → ".join(pills)}</div>', unsafe_allow_html=True)

        with st.expander("Tool calls and inputs"):
            for step in trace:
                st.markdown(f"- **`{step['tool']}`** `{step['inputs']}` → {step['summary']}")

    summary = data["trip_summary"]
    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "⬇️ Download JSON",
            data=json.dumps(data, indent=2),
            file_name=f"itinerary_{summary['source'].lower()}_{summary['destination'].lower()}.json",
            mime="application/json",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "⬇️ Download Markdown",
            data=itinerary_to_markdown(data),
            file_name=f"itinerary_{summary['source'].lower()}_{summary['destination'].lower()}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.caption(f"Execution mode: {data['mode']}")

    with st.expander("Raw structured JSON"):
        st.json(data)


def main() -> None:
    """Render the Streamlit travel dashboard."""
    inject_css()

    try:
        cities = cached_cities()
    except DataLoadError as exc:
        st.error(f"Unable to load travel datasets: {exc}")
        return

    sources = cities["sources"]
    destinations = cities["destinations"]
    _init_builder_state(sources, destinations)

    provider, _ = detect_llm_provider()
    render_hero(
        st.session_state["tb_source"],
        st.session_state["tb_destination"],
        int(st.session_state["tb_days"]),
        provider,
    )

    generate_clicked = render_trip_builder(sources, destinations)

    if "itinerary" not in st.session_state or generate_clicked:
        try:
            with st.spinner("✨ Planning your trip..."):
                flight_pref_val = FLIGHT_PREF_MAP.get(st.session_state["tb_flight_pref"], "best_value")
                hotel_pref_val = HOTEL_PREF_MAP.get(st.session_state["tb_hotel_pref"], "best_value")
                st.session_state["itinerary"] = run_travel_agent(
                    source=st.session_state["tb_source"],
                    destination=st.session_state["tb_destination"],
                    start_date=st.session_state["tb_start_date"].isoformat(),
                    days=int(st.session_state["tb_days"]),
                    travellers=int(st.session_state["tb_travellers"]),
                    total_budget_inr=int(st.session_state["tb_budget"]),
                    flight_preference=flight_pref_val,
                    hotel_preference=hotel_pref_val,
                    max_hotel_price=int(st.session_state["tb_max_hotel_price"]),
                    min_hotel_rating=float(st.session_state["tb_min_hotel_rating"]),
                    interests=list(st.session_state["tb_interests"] or []),
                    food_travel_per_person_per_day=int(st.session_state["tb_food_allowance"]),
                    user_query=st.session_state["tb_user_query"],
                )
                st.session_state["last_generated_sig"] = _current_input_signature()
        except ValueError as exc:
            st.warning(f"⚠️ {exc}")
            return
        except Exception as exc:
            st.error(f"⚠️ Could not generate itinerary: {exc}")
            return

    data = st.session_state.get("itinerary")
    if not data:
        return

    for warn in data["trip_summary"].get("warnings", []):
        st.warning(f"⚠️ {warn}")

    render_kpi_strip(data)

    t1, t2, t3, t4, t5 = st.tabs(["🏠 Overview", "🗓️ Itinerary", "💰 Budget", "💡 Why this plan", "🛠️ Details"])
    with t1:
        render_overview(data)
    with t2:
        render_itinerary(data)
    with t3:
        render_budget(data)
    with t4:
        render_why(data)
    with t5:
        render_details(data)


if __name__ == "__main__":
    main()

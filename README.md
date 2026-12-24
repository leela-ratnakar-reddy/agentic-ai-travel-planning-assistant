# Agentic AI-Based Travel Planning Assistant Using LangChain

## Problem Statement
Planning a trip requires choosing flights, hotels, and attractions while balancing time, budget, weather, distance, and personal preferences. Travellers often switch between multiple websites, compare inconsistent information, and manually build itineraries that may be inefficient or incomplete. This project builds an intelligent, automated travel-planning assistant using LangChain that integrates real-time weather data, reasons like a travel expert, calls specialised tools in multiple steps, and produces a structured, day-wise itinerary.

## Business Use Cases
Travel agencies, hotel platforms, airline aggregators, and tourism companies are adopting AI-driven self-service travel planning to:
- Reduce customer-support workload
- Provide personalised recommendations
- Automate itinerary design
- Improve customer satisfaction
- Save users time and money

Industry examples adopting conversational/agentic AI include **MakeMyTrip**, **Booking.com**, **ClearTrip**, and **Ixigo** (referenced solely as industry examples; no affiliation or scraping).

## Objectives & Code Mapping

| Objective / Evaluation Criterion | Implementation Location |
|---|---|
| Load, cache, and normalise JSON datasets | `src/data_loader.py` (`load_flights`, `load_hotels`, `load_places`, `normalize_city`) |
| Flight search & ranking tool | `src/tools.py` (`search_flights`, `search_flights_fn`) |
| Hotel recommendation & filter relaxation | `src/tools.py` (`recommend_hotels`, `recommend_hotels_fn`) |
| Places discovery & interest boosting | `src/tools.py` (`discover_places`, `discover_places_fn`) |
| Real-time weather via Open-Meteo API | `src/weather.py` & `src/tools.py` (`get_weather`, `get_weather_forecast`) |
| Deterministic Python budget calculation | `src/budget.py` & `src/tools.py` (`estimate_budget`, `calculate_budget`) |
| LangChain tool-calling agent | `src/agent.py` (`run_travel_agent`, `detect_llm_provider`) |
| No-API-key deterministic fallback planner | `src/planner.py` (`build_itinerary`) |
| Interactive Streamlit UI + JSON/MD export | `app.py` (`main`, `itinerary_to_markdown`) |

## System Architecture

```mermaid
flowchart LR
    U[User] --> UI[Streamlit UI - app.py]
    UI --> ORCH{API Key Available?}
    ORCH -- Yes --> AGENT[LangChain Agent - src/agent.py]
    ORCH -- No / Error --> PLANNER[Fallback Planner - src/planner.py]
    AGENT --> TOOLS[Five LangChain Tools - src/tools.py]
    PLANNER --> TOOLS
    TOOLS --> DATA[(JSON Datasets: flights, hotels, places)]
    TOOLS --> WEATHER[Open-Meteo API]
    TOOLS --> OUT[Structured Itinerary: UI + JSON + Markdown]
```

## How the Agent Reasons
1. **Tool Selection & Multi-Step Workflow**: The agent (or fallback planner) sequentially queries `search_flights`, `recommend_hotels`, `discover_places`, `get_weather`, and `estimate_budget`.
2. **Ranking & Optimisation**: Flights and hotels are ranked by `cheapest`, `fastest` / `highest_rated`, or `best_value` using deterministic scoring. Places are boosted by user interests and grouped across days considering weather conditions.
3. **No-API-Key Fallback**: If `GEMINI_API_KEY`, `GROQ_API_KEY`, and `OPENAI_API_KEY` are absent (or if an LLM call fails), the system automatically switches to **Demo Planner Mode**, executing the exact same five tools deterministically.

## Dataset Description
- **Source**: Expanded sample JSON dataset generated deterministically via `scripts/generate_sample_data.py` (fixed seed `42`) with indicative INR prices. **Weather is the only live API** (Open-Meteo); flights, hotels, and places are static sample data, and live booking APIs are future scope.
- **Files**:
  - `data/flights.json` (504 flights covering all 240 directed routes)
  - `data/hotels.json` (144 hotels, 9 per city across budget, mid-range, and premium bands)
  - `data/places.json` (240 places, 15 attractions per city)
- **Cities Covered (16)**: Delhi, Mumbai, Hyderabad, Bengaluru, Chennai, Goa, Jaipur, Kochi, Kolkata, Pune, Ahmedabad, Lucknow, Indore, Varanasi, Udaipur, and Thiruvananthapuram.

## Setup Instructions
```bash
cd agentic-travel-assistant
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # Optional: add GEMINI_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY
streamlit run app.py
```
> **Note**: The app runs completely in **Demo Planner Mode** even without any API key, and Open-Meteo weather requires no API key.

## Sample Query & Output
- **Query**: Delhi to Goa, 3 days, 1 traveller, budget Rs. 20,000, interests: Beach, Heritage.
- **Output**: See `sample_output.json` for the full structured itinerary.

## Limitations & Future Scope
- Uses static sample JSON datasets for flights and hotels rather than live GDS/booking APIs.
- No real ticket booking or payment gateway integration.
- Open-Meteo live forecast is limited to near-term dates; distant dates use a clearly labelled estimate.
- Future scope: live airline/hotel APIs, interactive map routing, and multi-city/return-trip optimisation.

## Project Structure
```text
agentic-travel-assistant/
|-- app.py
|-- README.md
|-- PROJECT_REPORT.md
|-- requirements.txt
|-- .env.example
|-- .gitignore
|-- sample_output.json
|-- data/
|   |-- flights.json
|   |-- hotels.json
|   |-- places.json
|-- src/
|   |-- __init__.py
|   |-- data_loader.py
|   |-- tools.py
|   |-- weather.py
|   |-- budget.py
|   |-- planner.py
|   `-- agent.py
|-- scripts/
|   `-- verify.py
`-- tests/
    `-- test_tools.py
```

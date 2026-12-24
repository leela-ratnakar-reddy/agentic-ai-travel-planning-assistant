# Project Report: Agentic AI-Based Travel Planning Assistant Using LangChain

- **Student Name:** [Your Name]
- **College / Organisation:** [College/Organisation]
- **Guide Name:** [Guide Name]
- **Date:** [Date]

## 1. Abstract
This project implements an Agentic AI-Based Travel Planning Assistant using Python, LangChain, Open-Meteo Weather API, and Streamlit. The system automates multi-step trip planning by combining flight search, hotel recommendation, attraction discovery, weather-aware day-wise scheduling, and deterministic budget estimation into a single structured itinerary.

## 2. Problem Statement
Travellers spend significant time switching between flight aggregators, hotel platforms, and attraction guides while manually reconciling budgets and weather forecasts. This project solves that fragmentation by orchestrating specialised tools through a LangChain agent (with a deterministic fallback planner when no LLM API key is configured).

## 3. Business Use Cases
Travel agencies, hotel booking platforms, airline aggregators, and tourism portals can deploy agentic travel assistants to reduce customer-support load, automate itinerary creation, deliver personalised recommendations, and improve customer satisfaction. Industry leaders such as MakeMyTrip, Booking.com, ClearTrip, and Ixigo are adopting conversational and agentic AI for similar self-service workflows.

## 4. Objectives
1. Build an agentic AI system using LangChain that creates structured day-wise itineraries.
2. Integrate five specialised tools: flights, hotels, places, live weather (Open-Meteo), and budget estimation.
3. Support multi-step reasoning, ranking, and justification ("Why we selected this").
4. Provide a responsive Streamlit UI with JSON and Markdown downloads.

## 5. Tools and Technologies
- **Language:** Python 3.11
- **Agent Framework:** LangChain (`langchain`, `langchain-core`, `langchain-google-genai`, `langchain-groq`, `langchain-openai`)
- **Frontend:** Streamlit, Pandas
- **External API:** Open-Meteo Geocoding & Forecast API (free, no key required)
- **Configuration:** `python-dotenv`

## 6. System Architecture
The Streamlit UI (`app.py`) collects user preferences and invokes `run_travel_agent` (`src/agent.py`). If an LLM API key is present (`GEMINI_API_KEY`, `GROQ_API_KEY`, or `OPENAI_API_KEY`), the LangChain tool-calling agent executes the five tools (`src/tools.py`). If no key is available or an error occurs, `build_itinerary` (`src/planner.py`) runs the same five tools deterministically.

## 7. Dataset Description
An expanded sample JSON dataset in `data/` (generated deterministically via `scripts/generate_sample_data.py` with seed `42` and indicative INR prices) covers 16 Indian cities (Delhi, Mumbai, Hyderabad, Bengaluru, Chennai, Goa, Jaipur, Kochi, Kolkata, Pune, Ahmedabad, Lucknow, Indore, Varanasi, Udaipur, Thiruvananthapuram) with:
- `flights.json`: 504 flight records (all 240 directed city pairs covered)
- `hotels.json`: 144 hotel records (9 per city across budget, mid-range, and premium tiers)
- `places.json`: 240 attraction records (15 per city)

> **Note**: Flights, hotels, and places are sample datasets with indicative prices. Live weather is fetched from the Open-Meteo API; live flight/hotel booking APIs are future scope.

## 8. LangChain Tools
1. `search_flights`: Filters by route and ranks by `cheapest`, `fastest`, or `best_value`.
2. `recommend_hotels`: Filters by city, max price, and min rating, relaxing filters step-by-step if needed.
3. `discover_places`: Returns unique attractions boosted by user interests.
4. `get_weather`: Calls Open-Meteo API with coordinate fallback and labelled estimate mode.
5. `estimate_budget`: Computes flights, hotel (`nights = max(days - 1, 1)`), food/local travel, and activities in Python.

## 9. Ranking and Budget Logic
All monetary totals are computed in Python (`src/budget.py`)—never by the LLM—ensuring zero hallucinated numbers. When over budget, the system provides a concrete cost-saving suggestion using cheaper alternatives from tool results.

## 10. Streamlit Interface
The UI presents: Trip Summary, Flight Selected, Hotel Recommended, Weather for Each Day, Day-wise Itinerary, Budget Breakdown (with bar chart), Why We Selected This, Agent Reasoning / Tool Trace, JSON/Markdown Downloads, and Raw JSON.

## 11. Testing Performed
- Unit tests (`tests/test_tools.py`) using Python `unittest`
- Smoke verification (`scripts/verify.py`) generating `sample_output.json`
- Headless Streamlit startup verification

## 12. Limitations & Future Scope
- Static sample datasets are used instead of live airline/hotel booking APIs.
- Future enhancements include live GDS integration, interactive maps, and multi-city routing.

## 13. Conclusion
The project demonstrates a reliable, explainable, and submission-ready Agentic AI Travel Planning Assistant that works both with LangChain LLM agents and in zero-key Demo Planner Mode.

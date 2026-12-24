"""LangChain tool-calling agent with automatic fallback to deterministic planner."""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

from src.planner import build_itinerary
from src.tools import ALL_TOOLS, clear_tool_trace

SYSTEM_PROMPT = """You are an expert AI Travel Planning Assistant.
Your job is to plan an optimised, realistic, day-wise trip in India using ONLY the provided tools:
1. search_flights(source, destination, preference)
2. recommend_hotels(city, max_price_per_night, min_rating, preference)
3. discover_places(city, interests, days)
4. get_weather(city, start_date, days)
5. estimate_budget(flight_price_inr, hotel_price_per_night_inr, days, travellers, places_entry_fees_inr)

Rules:
- Always call the tools to retrieve real data. Never invent flights, hotels, places, prices, or weather.
- Consider the weather when recommending which places suit which day.
- Provide a concise justification ("Why we selected this") covering flight, hotel, and places.
"""


def detect_llm_provider() -> tuple[str | None, Any]:
    """Detect available LLM provider in priority order: Gemini -> Groq -> OpenAI."""
    load_dotenv(override=False)

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = os.getenv("GEMINI_MODEL", "").strip() or "gemini-2.5-flash"
        return "Gemini", ChatGoogleGenerativeAI(model=model, google_api_key=gemini_key, temperature=0.2)

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        from langchain_groq import ChatGroq

        model = os.getenv("GROQ_MODEL", "").strip() or "llama-3.3-70b-versatile"
        return "Groq", ChatGroq(model=model, groq_api_key=groq_key, temperature=0.2)

    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    if openai_key:
        from langchain_openai import ChatOpenAI

        model = os.getenv("OPENAI_MODEL", "").strip() or "gpt-4o-mini"
        return "OpenAI", ChatOpenAI(model=model, api_key=openai_key, temperature=0.2)

    return None, None


def _create_langchain_agent(llm: Any) -> Any:
    """Create a LangChain tool-calling agent compatible with the installed LangChain version."""
    try:
        from langchain.agents import create_agent

        return create_agent(model=llm, tools=ALL_TOOLS, system_prompt=SYSTEM_PROMPT)
    except ImportError:
        from langgraph.prebuilt import create_react_agent

        return create_react_agent(model=llm, tools=ALL_TOOLS, prompt=SYSTEM_PROMPT)


def run_travel_agent(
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
    user_query: str | None = None,
) -> dict[str, Any]:
    """Run the LangChain agent if an API key is configured, otherwise fall back cleanly."""
    provider, llm = detect_llm_provider()
    if provider is None or llm is None:
        return build_itinerary(
            source=source,
            destination=destination,
            start_date=start_date,
            days=days,
            travellers=travellers,
            total_budget_inr=total_budget_inr,
            flight_preference=flight_preference,
            hotel_preference=hotel_preference,
            max_hotel_price=max_hotel_price,
            min_hotel_rating=min_hotel_rating,
            interests=interests,
            food_travel_per_person_per_day=food_travel_per_person_per_day,
            mode_label="Demo Planner Mode (no API key - same tools, rule-based orchestration)",
        )

    clear_tool_trace()
    prompt_text = (
        f"Plan a {days}-day trip from {source} to {destination} starting {start_date} "
        f"for {travellers} traveller(s) with a budget of Rs. {total_budget_inr}. "
        f"Flight preference: {flight_preference}. Hotel preference: {hotel_preference} "
        f"(max Rs. {max_hotel_price}/night, min rating {min_hotel_rating}). "
        f"Interests: {', '.join(interests) if interests else 'general sightseeing'}."
    )
    if user_query and user_query.strip():
        prompt_text += f"\nAdditional user request: {user_query.strip()}"

    try:
        agent = _create_langchain_agent(llm)
        response = agent.invoke({"messages": [("user", prompt_text)]})
        messages = response.get("messages", []) if isinstance(response, dict) else []
        agent_reasoning = ""
        if messages:
            last_msg = messages[-1]
            agent_reasoning = getattr(last_msg, "content", str(last_msg))
            if isinstance(agent_reasoning, list):
                agent_reasoning = " ".join(str(part) for part in agent_reasoning)

        return build_itinerary(
            source=source,
            destination=destination,
            start_date=start_date,
            days=days,
            travellers=travellers,
            total_budget_inr=total_budget_inr,
            flight_preference=flight_preference,
            hotel_preference=hotel_preference,
            max_hotel_price=max_hotel_price,
            min_hotel_rating=min_hotel_rating,
            interests=interests,
            food_travel_per_person_per_day=food_travel_per_person_per_day,
            mode_label=f"LangChain Agent Mode ({provider})",
            reasoning_override=agent_reasoning[:600] if agent_reasoning else None,
            reset_trace=False,
        )
    except Exception as exc:
        return build_itinerary(
            source=source,
            destination=destination,
            start_date=start_date,
            days=days,
            travellers=travellers,
            total_budget_inr=total_budget_inr,
            flight_preference=flight_preference,
            hotel_preference=hotel_preference,
            max_hotel_price=max_hotel_price,
            min_hotel_rating=min_hotel_rating,
            interests=interests,
            food_travel_per_person_per_day=food_travel_per_person_per_day,
            mode_label=f"Demo Planner Mode (fallback after {provider} {type(exc).__name__} - same tools, rule-based orchestration)",
            reset_trace=True,
        )

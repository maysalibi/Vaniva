
from __future__ import annotations
import httpx
from app.core.config import settings

# Uses Open-Meteo (no key) for basic forecast; optional geocoding via Open-Meteo geocoding.
# This is a real network integration when available. If offline, returns a clear error.

async def geocode(name: str) -> dict | None:
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": name, "count": 1, "language": "en", "format": "json"}
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    results = data.get("results") or []
    return results[0] if results else None

async def get_weather(location: str) -> dict:
    loc = (location or settings.default_location or "Tunis").strip()
    geo = await geocode(loc)
    if not geo:
        return {"ok": False, "message": f"Location not found: {loc}"}
    lat, lon = geo["latitude"], geo["longitude"]
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code",
        "timezone": "auto",
        "forecast_days": 2,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
    return {
        "ok": True,
        "location": {
            "name": geo.get("name"),
            "country": geo.get("country"),
            "latitude": lat,
            "longitude": lon,
            "timezone": data.get("timezone"),
        },
        "current": data.get("current"),
        "daily": data.get("daily"),
        "source": "open-meteo",
    }

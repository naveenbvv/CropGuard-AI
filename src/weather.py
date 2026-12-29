"""Live Farm Weather & Spray-Timing Advisory (OpenWeatherMap API key + Open-Meteo fallback)."""

from __future__ import annotations

import time
from typing import Any, Dict, Tuple
import requests

from src.database import get_system_weather_api_key
from src.karnataka_data import KARNATAKA_DISTRICT_COORDS

# 10-minute in-memory weather cache so page loads stay under ~20ms
_WEATHER_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_WEATHER_TTL_SECONDS = 600


GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OWM_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def _evaluate_spray_and_spread(
    temp_c: float,
    humidity: float,
    wind_kmh: float,
    rain_now: float,
    max_rain_prob_24h: int,
    total_rain_24h: float,
) -> Tuple[str, str, str, str, str]:
    if rain_now > 0.1 or max_rain_prob_24h >= 50 or total_rain_24h >= 2.0:
        spray_status = "WAIT — Rain Expected / Active"
        spray_level = "danger"
        spray_reason = (
            f"Rain likelihood is {max_rain_prob_24h}% in the next 24h ({total_rain_24h} mm). "
            "Spraying now risks washing medicine off leaves."
        )
    elif wind_kmh >= 18.0:
        spray_status = "CAUTION — High Wind"
        spray_level = "warn"
        spray_reason = f"Wind is {wind_kmh:.1f} km/h. Wait for calmer morning or evening air."
    elif temp_c >= 35.0:
        spray_status = "WAIT FOR EVENING — High Heat"
        spray_level = "warn"
        spray_reason = f"Temperature is {temp_c:.1f}°C. Spray after 4:30 PM to prevent leaf scorch."
    else:
        spray_status = "SAFE WINDOW — Good to Spray"
        spray_level = "ok"
        spray_reason = "Low rain risk and calm wind. Best applied early morning or late afternoon."

    if humidity >= 78 and 14.0 <= temp_c <= 30.0:
        spread_risk = "High Fungal Spread Risk"
        spread_note = f"Humidity is {humidity:.0f}% — blights and molds spread rapidly. Inspect lower leaves daily."
    elif humidity >= 65:
        spread_risk = "Moderate Spread Risk"
        spread_note = f"Humidity is {humidity:.0f}% — maintain good plant spacing and airflow."
    else:
        spread_risk = "Low Moisture Stress Risk"
        spread_note = f"Humidity is {humidity:.0f}% — monitor for spider mites in warm dry weather."

    return spray_status, spray_level, spray_reason, spread_risk, spread_note


def _weather_code_summary(wmo_code: int, rain_now: float) -> Tuple[str, str, bool]:
    if rain_now > 0.1 or wmo_code in (51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99):
        if wmo_code >= 95:
            return "Thunderstorm & Rain", "⛈️", True
        return "Raining", "🌧️", True
    if wmo_code in (3, 45, 48):
        return "Cloudy / Overcast", "☁️", False
    if wmo_code in (1, 2):
        return "Partly Cloudy", "⛅", False
    return "Clear Sky", "☀️", False


def _fetch_openweather(clean_loc: str, api_key: str) -> Dict[str, Any] | None:
    query = clean_loc if "," in clean_loc else f"{clean_loc},IN"
    r_curr = requests.get(
        OWM_CURRENT_URL,
        params={"q": query, "appid": api_key, "units": "metric"},
        timeout=5,
    )
    if r_curr.status_code != 200:
        return None
    curr = r_curr.json()
    main = curr.get("main", {})
    wind = curr.get("wind", {})
    clouds = curr.get("clouds", {})
    rain_dict = curr.get("rain", {})
    weather_list = curr.get("weather") or [{}]
    w_main = str(weather_list[0].get("main", "Clear"))
    w_desc = str(weather_list[0].get("description", "clear sky")).title()

    temp_c = float(main.get("temp", 0.0))
    feels_like = float(main.get("feels_like", temp_c))
    humidity = float(main.get("humidity", 0.0))
    pressure_hpa = int(main.get("pressure", 1013))
    cloud_cover = int(clouds.get("all", 0))
    wind_kmh = round(float(wind.get("speed", 0.0)) * 3.6, 1)
    rain_now = float(rain_dict.get("1h", rain_dict.get("3h", 0.0)))
    is_raining = rain_now > 0.05 or "rain" in w_main.lower() or "drizzle" in w_main.lower() or "thunderstorm" in w_main.lower()

    if "thunder" in w_main.lower():
        icon = "⛈️"
    elif is_raining:
        icon = "🌧️"
    elif cloud_cover >= 65:
        icon = "☁️"
    elif cloud_cover >= 25:
        icon = "⛅"
    else:
        icon = "☀️"

    max_rain_prob_24h = 80 if is_raining else 0
    total_rain_24h = round(rain_now, 1)
    try:
        r_fc = requests.get(
            OWM_FORECAST_URL,
            params={"q": query, "appid": api_key, "units": "metric", "cnt": 8},
            timeout=5,
        )
        if r_fc.status_code == 200:
            items = r_fc.json().get("list", [])
            probs = [int(round(float(it.get("pop", 0.0)) * 100)) for it in items]
            rains = [float((it.get("rain") or {}).get("3h", 0.0)) for it in items]
            if probs:
                max_rain_prob_24h = max(probs)
            if rains:
                total_rain_24h = round(sum(rains), 1)
    except Exception:
        pass

    spray_status, spray_level, spray_reason, spread_risk, spread_note = _evaluate_spray_and_spread(
        temp_c, humidity, wind_kmh, rain_now, max_rain_prob_24h, total_rain_24h
    )

    loc_label = ", ".join(p for p in [curr.get("name"), (curr.get("sys") or {}).get("country")] if p)
    return {
        "available": True,
        "source": "OpenWeatherMap API",
        "location": loc_label or clean_loc,
        "condition": w_desc,
        "icon": icon,
        "is_raining": is_raining,
        "rain_status_text": f"Raining Now ({rain_now:.1f} mm/h)" if is_raining else "No Rain Currently",
        "temp_c": round(temp_c, 1),
        "feels_like_c": round(feels_like, 1),
        "humidity": round(humidity),
        "cloud_cover": cloud_cover,
        "wind_kmh": wind_kmh,
        "pressure_hpa": pressure_hpa,
        "max_rain_prob_24h": max_rain_prob_24h,
        "total_rain_24h": total_rain_24h,
        "spray_status": spray_status,
        "spray_level": spray_level,
        "spray_reason": spray_reason,
        "spread_risk": spread_risk,
        "spread_note": spread_note,
    }


def get_spray_weather_advisory(location_name: str, api_key_override: str = "") -> Dict[str, Any]:
    """
    Fetch rich live farm weather (rain/no-rain, clouds, humidity, wind, pressure, 24h rain forecast)
    using OpenWeatherMap API key when configured, or Open-Meteo live weather automatically.
    Uses a 10-minute cache per location so dashboard pages load instantaneously.
    """
    clean_loc = (location_name or "").strip() or "Bengaluru, Karnataka, India"
    cache_key = f"{clean_loc.lower()}|{(api_key_override or '').strip()}"
    now_ts = time.time()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (now_ts - cached[0]) < _WEATHER_TTL_SECONDS:
        return cached[1]

    owm_key = (api_key_override or "").strip() or get_system_weather_api_key()
    if owm_key:
        try:
            owm_res = _fetch_openweather(clean_loc, owm_key)
            if owm_res is not None:
                _WEATHER_CACHE[cache_key] = (now_ts, owm_res)
                return owm_res
        except Exception:
            pass

    queries = [clean_loc.split(",", 1)[0].strip(), clean_loc] if "," in clean_loc else [clean_loc]
    try:
        place = None
        first_token = clean_loc.split(",", 1)[0].strip().lower()
        if first_token in KARNATAKA_DISTRICT_COORDS:
            lat_val, lon_val = KARNATAKA_DISTRICT_COORDS[first_token]
            place = {
                "latitude": lat_val,
                "longitude": lon_val,
                "name": clean_loc.split(",", 1)[0].strip().title(),
                "admin1": "Karnataka",
                "country": "India",
            }
        else:
            for q in queries:
                geo = requests.get(
                    GEOCODE_URL,
                    params={"name": q, "count": 1, "language": "en", "format": "json"},
                    timeout=3,
                )
                geo.raise_for_status()
                results = geo.json().get("results") or []
                if results:
                    place = results[0]
                    break

        if not place:
            return {
                "available": False,
                "reason": f"Could not resolve weather for '{clean_loc}'. Choose a district name.",
            }

        fc = requests.get(
            FORECAST_URL,
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,cloud_cover,surface_pressure,wind_speed_10m,precipitation,weather_code",
                "hourly": "precipitation_probability,precipitation",
                "forecast_days": 1,
                "timezone": "auto",
            },
            timeout=3,
        )
        fc.raise_for_status()
        data = fc.json()

        curr = data.get("current", {})
        temp_c = float(curr.get("temperature_2m", 0.0))
        feels_like = float(curr.get("apparent_temperature", temp_c))
        humidity = float(curr.get("relative_humidity_2m", 0.0))
        cloud_cover = int(curr.get("cloud_cover", 0))
        pressure_hpa = int(round(float(curr.get("surface_pressure", 1013))))
        wind_kmh = round(float(curr.get("wind_speed_10m", 0.0)), 1)
        rain_now = float(curr.get("precipitation", 0.0))
        wmo_code = int(curr.get("weather_code", 0))

        condition, icon, is_raining = _weather_code_summary(wmo_code, rain_now)

        hourly = data.get("hourly", {})
        probs = hourly.get("precipitation_probability") or [0]
        rains = hourly.get("precipitation") or [0.0]
        max_rain_prob_24h = int(max(probs[:24])) if probs else 0
        total_rain_24h = round(float(sum(rains[:24])), 1) if rains else 0.0

        spray_status, spray_level, spray_reason, spread_risk, spread_note = _evaluate_spray_and_spread(
            temp_c, humidity, wind_kmh, rain_now, max_rain_prob_24h, total_rain_24h
        )
        resolved_name = ", ".join(p for p in [place.get("name"), place.get("admin1"), place.get("country")] if p)

        res = {
            "available": True,
            "source": "Live Weather (Open-Meteo)",
            "location": resolved_name or clean_loc,
            "condition": condition,
            "icon": icon,
            "is_raining": is_raining,
            "rain_status_text": f"Raining Now ({rain_now:.1f} mm/h)" if is_raining else "No Rain Currently",
            "temp_c": round(temp_c, 1),
            "feels_like_c": round(feels_like, 1),
            "humidity": round(humidity),
            "cloud_cover": cloud_cover,
            "wind_kmh": wind_kmh,
            "pressure_hpa": pressure_hpa,
            "max_rain_prob_24h": max_rain_prob_24h,
            "total_rain_24h": total_rain_24h,
            "spray_status": spray_status,
            "spray_level": spray_level,
            "spray_reason": spray_reason,
            "spread_risk": spread_risk,
            "spread_note": spread_note,
        }
        _WEATHER_CACHE[cache_key] = (now_ts, res)
        return res
    except Exception as exc:
        return {
            "available": False,
            "reason": f"Live weather unavailable offline ({type(exc).__name__}).",
        }

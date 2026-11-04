"""Location helpers: searching OpenStreetMap's Nominatim and validating coordinates."""

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "Coordinate-Trip-Planner/1.0 (CS307 class project)"}


def search_locations(query: str, limit: int = 5) -> list[dict]:
    """
    Return up to `limit` places matching the query as
    {display_name, latitude, longitude}. Returns [] on no match or any error.
    """
    if not query or not query.strip():
        return []
    try:
        res = requests.get(
            NOMINATIM_URL,
            params={"q": query.strip(), "format": "json", "limit": limit},
            headers=HEADERS,
            timeout=5,
        )
        res.raise_for_status()
        results = res.json()
    except requests.RequestException:
        return []
    except ValueError:
        return []
    return [
        {
            "display_name": r["display_name"],
            "latitude": float(r["lat"]),
            "longitude": float(r["lon"]),
        }
        for r in results
    ]


def geocode(location: str) -> tuple[float, float] | None:
    """Return (latitude, longitude) of the best match for a location, or None."""
    results = search_locations(location, limit=1)
    if not results:
        return None
    return results[0]["latitude"], results[0]["longitude"]


def parse_coordinates(data: dict) -> tuple[float, float] | tuple[None, None]:
    """
    Validate latitude/longitude sent by a client.
    Return (lat, lng) or (None, None). Both must be given together and be in range.
    """
    lat, lng = data.get("latitude"), data.get("longitude")
    if lat is None and lng is None:
        return None, None
    if lat is None or lng is None:
        raise ValueError("latitude and longitude must be provided together")
    if not all(
        isinstance(v, (int, float)) and not isinstance(v, bool) for v in (lat, lng)
    ):
        raise ValueError("latitude and longitude must be numbers")
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise ValueError("latitude or longitude out of range")
    return float(lat), float(lng)

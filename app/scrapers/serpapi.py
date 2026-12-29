import httpx
import requests
import redis.asyncio as aioredis
import redis
import json
from app.config import settings

MOCK_FLIGHTS = [
    {"price_usd": 460, "airline": "LASER Airlines", "departure_date": "2027-02-10T06:00", "stops": 0, "origin_airport": "Simon Bolivar (CCS)", "destination_airport": "Adolfo Suarez (MAD)"},
    {"price_usd": 676.4, "airline": "Iberia", "departure_date": "2027-02-10T10:30", "stops": 1, "origin_airport": "Simon Bolivar (CCS)", "destination_airport": "Adolfo Suarez (MAD)"},
    {"price_usd": 1153.82, "airline": "Air Europa", "departure_date": "2027-02-10T14:00", "stops": 0, "origin_airport": "Simon Bolivar (CCS)", "destination_airport": "Adolfo Suarez (MAD)"},
    {"price_usd": 1219, "airline": "COPA", "departure_date": "2027-02-10T13:37", "stops": 1, "origin_airport": "Simon Bolivar (CCS)", "destination_airport": "Tocumen (PTY)"},
]

class SerpApiParser:
    @staticmethod
    def parse(raw):
        flights = []
        for f in raw.get("best_flights", []) + raw.get("other_flights", []):
            legs = f.get("flights", [])
            if not legs:
                continue
            stops = len(legs) - 1
            leg = legs[0]
            flights.append({
                "price_usd": f.get("price", 0),
                "airline": leg.get("airline", "Unknown"),
                "departure_date": leg.get("departure_airport", {}).get("time", ""),
                "stops": stops,
                "origin_airport": leg.get("departure_airport", {}).get("name", ""),
                "destination_airport": leg.get("arrival_airport", {}).get("name", ""),
            })
        return flights

class FlightCache:
    def __init__(self):
        self.sync_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.async_client = None
        self.ttl_flights = 15 * 60

    async def get_async_client(self):
        if self.async_client is None:
            self.async_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        return self.async_client

    def _key(self, origin, destination, date, adults):
        return f"fh:flights:{origin}:{destination}:{date}:{adults}"

    def get_sync(self, origin, destination, date, adults=1):
        data = self.sync_client.get(self._key(origin, destination, date, adults))
        return json.loads(data) if data else None

    def set_sync(self, flights, origin, destination, date, adults=1):
        self.sync_client.setex(
            self._key(origin, destination, date, adults),
            self.ttl_flights,
            json.dumps(flights)
        )

    async def get_async(self, origin, destination, date, adults=1):
        client = await self.get_async_client()
        data = await client.get(self._key(origin, destination, date, adults))
        return json.loads(data) if data else None

    async def set_async(self, flights, origin, destination, date, adults=1):
        client = await self.get_async_client()
        await client.setex(
            self._key(origin, destination, date, adults),
            self.ttl_flights,
            json.dumps(flights)
        )

cache = FlightCache()

class SerpApiSync:
    def search_flights(self, origin, destination, date, adults=1):
        if settings.DEMO_MODE:
            return MOCK_FLIGHTS
        cached = cache.get_sync(origin, destination, date, adults)
        if cached is not None:
            return cached
        params = {
            "engine": "google_flights",
            "departure_id": origin,
            "arrival_id": destination,
            "outbound_date": date,
            "type": "2",
            "currency": "USD",
            "hl": "en",
            "api_key": settings.SERPAPI_KEY,
        }
        if adults > 1:
            params["adults"] = adults
        r = requests.get("https://serpapi.com/search", params=params, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"SerpApi {r.status_code}: {r.text[:300]}")
        flights = SerpApiParser.parse(r.json())
        cache.set_sync(flights, origin, destination, date, adults)
        return flights

class SerpApiAsync:
    async def search_flights(self, origin, destination, date, adults=1):
        if settings.DEMO_MODE:
            return MOCK_FLIGHTS
        cached = await cache.get_async(origin, destination, date, adults)
        if cached is not None:
            return cached
        params = {
            "engine": "google_flights",
            "departure_id": origin,
            "arrival_id": destination,
            "outbound_date": date,
            "type": "2",
            "currency": "USD",
            "hl": "en",
            "api_key": settings.SERPAPI_KEY,
        }
        if adults > 1:
            params["adults"] = adults
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://serpapi.com/search", params=params)
            if resp.status_code != 200:
                raise RuntimeError(f"SerpApi {resp.status_code}: {resp.text[:300]}")
            flights = SerpApiParser.parse(resp.json())
        await cache.set_async(flights, origin, destination, date, adults)
        return flights

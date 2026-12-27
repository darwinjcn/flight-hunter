import httpx
import requests
import redis.asyncio as aioredis
import redis
import json
from app.config import settings

class SerpApiParser:
    @staticmethod
    def parse(raw):
        flights = []
        # SerpApi devuelve best_flights y other_flights (no other_results)
        for f in raw.get("best_flights", []) + raw.get("other_flights", []):
            legs = f.get("flights", [])
            if not legs:
                continue
            leg = legs[0]
            flights.append({
                "price_usd": f.get("price", 0),
                "airline": leg.get("airline", "Unknown"),
                "departure_date": leg.get("departure_airport", {}).get("time", ""),
                "stops": f.get("stops", 0),
                "origin_airport": leg.get("departure_airport", {}).get("name", ""),
                "destination_airport": leg.get("arrival_airport", {}).get("name", ""),
            })
        return flights

class SerpApiCache:
    def __init__(self):
        self.sync_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.async_client = None
        self.ttl_flights = 15 * 60

    async def get_async_client(self):
        if self.async_client is None:
            self.async_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        return self.async_client

    def _key(self, origin, destination, date):
        return f"fh:flights:{origin}:{destination}:{date}"

    def get_sync(self, origin, destination, date):
        data = self.sync_client.get(self._key(origin, destination, date))
        return json.loads(data) if data else None

    def set_sync(self, flights, origin, destination, date):
        self.sync_client.setex(
            self._key(origin, destination, date),
            self.ttl_flights,
            json.dumps(flights)
        )

    async def get_async(self, origin, destination, date):
        client = await self.get_async_client()
        data = await client.get(self._key(origin, destination, date))
        return json.loads(data) if data else None

    async def set_async(self, flights, origin, destination, date):
        client = await self.get_async_client()
        await client.setex(
            self._key(origin, destination, date),
            self.ttl_flights,
            json.dumps(flights)
        )

cache = SerpApiCache()

class SerpApiSync:
    def search_flights(self, origin, destination, date):
        cached = cache.get_sync(origin, destination, date)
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
        r = requests.get("https://serpapi.com/search", params=params, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"SerpApi {r.status_code}: {r.text[:300]}")
        flights = SerpApiParser.parse(r.json())
        cache.set_sync(flights, origin, destination, date)
        return flights

class SerpApiAsync:
    async def search_flights(self, origin, destination, date):
        cached = await cache.get_async(origin, destination, date)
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
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get("https://serpapi.com/search", params=params)
            if resp.status_code != 200:
                raise RuntimeError(f"SerpApi {resp.status_code}: {resp.text[:300]}")
            flights = SerpApiParser.parse(resp.json())
        await cache.set_async(flights, origin, destination, date)
        return flights

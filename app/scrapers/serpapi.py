import httpx
import requests
from app.config import settings
from app.scrapers.cache import cache

class SerpApiBase:
    URL = "https://serpapi.com/search"

    @staticmethod
    def parse(raw):
        flights = []
        for f in raw.get("best_flights", []) + raw.get("other_results", []):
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

    def _params(self, origin, destination, date):
        return {
            "engine": "google_flights",
            "departure_id": origin,
            "arrival_id": destination,
            "outbound_date": date,
            "type": "2",
            "currency": "USD",
            "hl": "en",
            "api_key": settings.SERPAPI_KEY,
        }

    def _demo_data(self):
        return [
            {"price_usd": 460, "airline": "LASER Airlines", "departure_date": "2027-02-10T06:00", "stops": 0, "origin_airport": "Caracas", "destination_airport": "Madrid"},
            {"price_usd": 676.4, "airline": "Iberia", "departure_date": "2027-02-10T10:30", "stops": 1, "origin_airport": "Caracas", "destination_airport": "Madrid"},
            {"price_usd": 1153.82, "airline": "Air Europa", "departure_date": "2027-02-10T14:00", "stops": 0, "origin_airport": "Caracas", "destination_airport": "Madrid"},
        ]

    def _cache_key(self, origin, destination, date):
        return {"o": origin, "d": destination, "dt": date}


class SerpApiSync(SerpApiBase):
    def search_flights(self, origin, destination, date):
        key = self._cache_key(origin, destination, date)
        cached = cache.get("flights", **key)
        if cached is not None:
            return cached
        if settings.DEMO_MODE:
            flights = self._demo_data()
        else:
            r = requests.get(self.URL, params=self._params(origin, destination, date), timeout=30)
            if r.status_code != 200:
                raise RuntimeError(f"SerpApi {r.status_code}: {r.text[:300]}")
            flights = self.parse(r.json())
        cache.set_flights(flights, **key)
        return flights


class SerpApiAsync(SerpApiBase):
    async def search_flights(self, origin, destination, date):
        key = self._cache_key(origin, destination, date)
        cached = cache.get("flights", **key)
        if cached is not None:
            return cached
        if settings.DEMO_MODE:
            flights = self._demo_data()
        else:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(self.URL, params=self._params(origin, destination, date))
                if resp.status_code != 200:
                    raise RuntimeError(f"SerpApi {resp.status_code}: {resp.text[:300]}")
                flights = self.parse(resp.json())
        cache.set_flights(flights, **key)
        return flights

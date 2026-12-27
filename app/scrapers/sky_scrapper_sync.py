import requests
from app.config import settings

class SkyScrapperSync:
    BASE_URL = "https://sky-scrapper.p.rapidapi.com"
    HOST = "sky-scrapper.p.rapidapi.com"

    def __init__(self):
        self.headers = {
            "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
            "X-RapidAPI-Host": self.HOST
        }

    def _resolve(self, query: str) -> dict:
        r = requests.get(
            f"{self.BASE_URL}/api/v1/flights/searchAirport",
            headers=self.headers,
            params={"query": query, "locale": "en-US"},
            timeout=20
        )
        r.raise_for_status()
        data = r.json()
        if not data.get("data"):
            raise ValueError(f"No se encontro: {query}")
        nav = data["data"][0].get("navigation", {})
        fp = nav.get("relevantFlightParams")
        if not fp:
            raise ValueError(f"Estructura inesperada para: {query}")
        return {"skyId": fp["skyId"], "entityId": fp["entityId"]}

    def search_flights(self, origin: str, destination: str,
                       date: str, adults: int = 1) -> list:
        o = self._resolve(origin)
        d = self._resolve(destination)
        params = {
            "originSkyId": o["skyId"],
            "destinationSkyId": d["skyId"],
            "originEntityId": o["entityId"],
            "destinationEntityId": d["entityId"],
            "date": date,
            "adults": adults,
            "currency": "USD",
            "countryCode": "US",
            "market": "en-US"
        }
        r = requests.get(
            f"{self.BASE_URL}/api/v1/flights/searchFlights",
            headers=self.headers,
            params=params,
            timeout=30
        )
        r.raise_for_status()
        data = r.json()

        flights = []
        for it in data.get("data", {}).get("itineraries", []):
            legs = it.get("legs", [])
            if not legs:
                continue
            leg = legs[0]
            carriers = leg.get("carriers", {}).get("marketing", [])
            flights.append({
                "price_usd": it.get("price", {}).get("raw", 0),
                "airline": carriers[0]["name"] if carriers else "Unknown",
                "departure_date": leg.get("departure"),
                "stops": leg.get("stopCount", 0),
                "origin_airport": leg.get("origin", {}).get("name", ""),
                "destination_airport": leg.get("destination", {}).get("name", ""),
            })
        return flights

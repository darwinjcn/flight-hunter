import httpx
from datetime import datetime
from app.config import settings
from app.database.session import async_session
from app.database.models import Price, Route
from sqlalchemy import select

class SkyScrapperScraper:
    BASE_URL = "https://sky-scrapper.p.rapidapi.com"
    HOST = "sky-scrapper.p.rapidapi.com"

    def __init__(self):
        self.headers = {
            "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
            "X-RapidAPI-Host": self.HOST
        }

    async def _resolve_airport(self, query: str) -> dict:
        """
        Resuelve ciudad o código IATA a skyId + entityId.
        Busca dentro de navigation.relevantFlightParams.
        """
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                f"{self.BASE_URL}/api/v1/flights/searchAirport",
                headers=self.headers,
                params={"query": query, "locale": "en-US"}
            )
            response.raise_for_status()
            data = response.json()

            if not data.get("data"):
                raise ValueError(f"No se encontró aeropuerto/ciudad para: {query}")

            item = data["data"][0]
            nav = item.get("navigation", {})

            # Ruta correcta según diagnóstico
            flight_params = nav.get("relevantFlightParams")
            if flight_params:
                return {
                    "skyId": flight_params["skyId"],
                    "entityId": flight_params["entityId"],
                    "name": flight_params.get("localizedName", item.get("presentation", {}).get("title", query))
                }

            # Fallback: usar entityId de navigation directamente
            if nav.get("entityId"):
                return {
                    "skyId": nav.get("entityId"),  # Usamos entityId como skyId
                    "entityId": nav["entityId"],
                    "name": nav.get("localizedName", query)
                }

            raise ValueError(f"Estructura de respuesta inesperada para: {query}")

    async def search_flights(self, origin: str, destination: str,
                             date: str, adults: int = 1) -> list[dict]:
        """Busca vuelos entre dos ciudades/códigos IATA."""
        origin_data = await self._resolve_airport(origin)
        destination_data = await self._resolve_airport(destination)

        params = {
            "originSkyId": origin_data["skyId"],
            "destinationSkyId": destination_data["skyId"],
            "originEntityId": origin_data["entityId"],
            "destinationEntityId": destination_data["entityId"],
            "date": date,
            "adults": adults,
            "currency": "USD",
            "countryCode": "US",
            "market": "en-US"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.BASE_URL}/api/v1/flights/searchFlights",
                headers=self.headers,
                params=params
            )
            response.raise_for_status()
            data = response.json()

        if not data.get("data") or not data["data"].get("itineraries"):
            return []

        flights = []
        for itinerary in data["data"]["itineraries"]:
            price_info = itinerary.get("price", {})
            legs = itinerary.get("legs", [])
            if not legs:
                continue

            leg = legs[0]
            carriers = leg.get("carriers", {}).get("marketing", [])
            airline = carriers[0]["name"] if carriers else "Unknown"

            flights.append({
                "price_usd": price_info.get("raw", 0),
                "price_formatted": price_info.get("formatted", ""),
                "airline": airline,
                "departure_date": leg.get("departure"),
                "arrival_date": leg.get("arrival"),
                "duration_minutes": leg.get("durationInMinutes", 0),
                "stops": leg.get("stopCount", 0),
                "origin_airport": leg.get("origin", {}).get("name", ""),
                "destination_airport": leg.get("destination", {}).get("name", ""),
                "raw_data": itinerary
            })

        await self._save_prices(origin_data["skyId"], destination_data["skyId"], flights)
        return flights

    async def _save_prices(self, origin: str, destination: str, flights: list):
        async with async_session() as session:
            result = await session.execute(
                select(Route).where(
                    Route.origin == origin,
                    Route.destination == destination
                )
            )
            route = result.scalar_one_or_none()

            if not route:
                route = Route(origin=origin, destination=destination)
                session.add(route)
                await session.flush()

            for flight in flights:
                try:
                    dep_date = datetime.fromisoformat(flight["departure_date"])
                except Exception:
                    dep_date = datetime.utcnow()

                price = Price(
                    route_id=route.id,
                    source="sky_scrapper",
                    price_usd=flight["price_usd"],
                    currency="USD",
                    departure_date=dep_date,
                    airline=flight["airline"],
                    raw_data=flight["raw_data"]
                )
                session.add(price)

            await session.commit()

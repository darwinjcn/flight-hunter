from app.scrapers.serpapi import SerpApiSync, SerpApiAsync

class FlightService:
    @staticmethod
    def search_sync(origin, destination, date, adults=1):
        # Fix #3: propagar excepción en vez de tragar
        return SerpApiSync().search_flights(origin, destination, date, adults)

    @staticmethod
    async def search_async(origin, destination, date, adults=1):
        return await SerpApiAsync().search_flights(origin, destination, date, adults)

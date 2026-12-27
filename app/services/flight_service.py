from app.scrapers.serpapi import SerpApiSync, SerpApiAsync

class FlightService:
    @staticmethod
    def search_sync(origin, destination, date):
        try:
            return SerpApiSync().search_flights(origin, destination, date)
        except Exception as e:
            print(f"SerpApi sync failed: {e}")
            return []

    @staticmethod
    async def search_async(origin, destination, date):
        try:
            return await SerpApiAsync().search_flights(origin, destination, date)
        except Exception as e:
            print(f"SerpApi async failed: {e}")
            return []

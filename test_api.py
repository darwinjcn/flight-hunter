import asyncio
import json
import httpx
from app.config import settings

async def main():
    headers = {
        "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
        "X-RapidAPI-Host": "sky-scrapper.p.rapidapi.com"
    }
    url = "https://sky-scrapper.p.rapidapi.com/api/v1/flights/searchAirport"

    # Probamos con NOMBRE de ciudad (lo correcto) y con código IATA
    for query in ["Caracas", "Madrid", "CCS"]:
        print(f"\n{'='*60}")
        print(f"QUERY: {query}")
        print('='*60)
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.get(url, headers=headers,
                                 params={"query": query, "locale": "en-US"})
            print("STATUS:", r.status_code)
            try:
                data = r.json()
                # Imprimimos SOLO el primer elemento de data para ver su estructura
                if isinstance(data.get("data"), list) and data["data"]:
                    print("PRIMER ELEMENTO (keys):", list(data["data"][0].keys()))
                    print(json.dumps(data["data"][0], indent=2, ensure_ascii=False)[:1500])
                else:
                    print("RESPUESTA COMPLETA:", json.dumps(data, indent=2, ensure_ascii=False)[:1500])
            except Exception as e:
                print("No es JSON:", r.text[:500])

asyncio.run(main())

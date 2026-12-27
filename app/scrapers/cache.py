import json
import redis
from app.config import settings

class RapidCache:
    # Cache Redis para reducir consumo de RapidAPI

    def __init__(self):
        self.r = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.ttl_airport = 30 * 24 * 3600  # 30 dias (skyId/entityId no cambian)
        self.ttl_flights = 15 * 60         # 15 minutos (precios cambian rapido)

    def _key(self, prefix, **kw):
        raw = ":".join(f"{k}={kw[k]}" for k in sorted(kw))
        return f"fh:{prefix}:{raw}"

    def get(self, prefix, **kw):
        data = self.r.get(self._key(prefix, **kw))
        return json.loads(data) if data else None

    def set_airport(self, value, **kw):
        self.r.setex(self._key("airport", **kw), self.ttl_airport, json.dumps(value))

    def set_flights(self, value, **kw):
        self.r.setex(self._key("flights", **kw), self.ttl_flights, json.dumps(value))

cache = RapidCache()

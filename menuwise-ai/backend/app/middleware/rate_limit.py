import redis
from fastapi import Request, HTTPException, status
from app.config import settings
import time

redis_client = redis.from_url(settings.REDIS_URL)

class RateLimiter:
    def __init__(self, rate: str = "100/minute"):
        self.rate = rate
        self._parse_rate()
    
    def _parse_rate(self):
        parts = self.rate.split('/')
        self.limit = int(parts[0])
        unit = parts[1] if len(parts) > 1 else 'minute'
        self.seconds = {
            'second': 1,
            'minute': 60,
            'hour': 3600,
            'day': 86400
        }.get(unit, 60)
    
    async def is_allowed(self, key: str) -> bool:
        redis_key = f"ratelimit:{key}"
        
        script = """
            local current = redis.call('GET', KEYS[1]) or 0
            if tonumber(current) >= tonumber(ARGV[1]) then
                return 0
            end
            redis.call('INCR', KEYS[1])
            redis.call('EXPIRE', KEYS[1], ARGV[2])
            return 1
        """
        
        allowed = redis_client.eval(script, 1, redis_key, self.limit, self.seconds)
        return bool(allowed)

async def rate_limit_dependency(request: Request):
    user_id = getattr(request.state, 'user_id', 'anonymous')
    client_ip = request.client.host
    
    key = getattr(request.state, 'restaurant_id', None) or f"{client_ip}:{user_id}"
    
    limiter = RateLimiter(rate="200/minute")
    if not await limiter.is_allowed(key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please slow down."
        )
    return True
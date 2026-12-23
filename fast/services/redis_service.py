from typing import Optional

import redis

VISITS_KEY = "visits"

redis_client = redis.Redis(
    host="localhost", port=6379, protocol=2, decode_responses=True,
    socket_connect_timeout=1, socket_timeout=1,
)


def redis_available() -> bool:
    try:
        return bool(redis_client.ping())
    except redis.RedisError:
        return False


def add_visit() -> None:
    try:
        redis_client.incr(VISITS_KEY)
    except redis.RedisError:
        pass


def get_visits() -> Optional[int]:
    try:
        return int(redis_client.get(VISITS_KEY) or 0)
    except redis.RedisError:
        return None

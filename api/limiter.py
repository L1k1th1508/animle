import time
from collections import defaultdict
from fastapi import HTTPException, Request

# Max 20 requests per 10-second rolling window per session/IP
RATE_LIMIT_WINDOW_SECONDS = 10.0
RATE_LIMIT_MAX_REQUESTS = 20

_requests = defaultdict(list)

def check_rate_limit(request: Request, session_id: str = "") -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"{client_ip}:{session_id}"
    now = time.time()
    cutoff = now - RATE_LIMIT_WINDOW_SECONDS

    # Filter timestamps
    timestamps = [ts for ts in _requests[key] if ts > cutoff]
    if len(timestamps) >= RATE_LIMIT_MAX_REQUESTS:
        retry_after = int(RATE_LIMIT_WINDOW_SECONDS - (now - timestamps[0]))
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded. Please wait {max(1, retry_after)} seconds before guessing again.",
            headers={"Retry-After": str(max(1, retry_after))}
        )

    timestamps.append(now)
    _requests[key] = timestamps

def reset_limiter() -> None:
    """Useful for testing."""
    _requests.clear()

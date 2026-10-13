import secrets
import time

TOKEN_LIFETIME_SECONDS = 12 * 60 * 60

_entries: dict[str, dict] = {}


def _remove_expired() -> None:
    now = time.time()
    for session_id in [key for key, entry in _entries.items() if entry["expires_at"] <= now]:
        del _entries[session_id]


def save(access_token: str, instance_url: str) -> str:
    _remove_expired()
    session_id = secrets.token_urlsafe(32)
    _entries[session_id] = {
        "access_token": access_token,
        "instance_url": instance_url,
        "expires_at": time.time() + TOKEN_LIFETIME_SECONDS,
    }
    return session_id


def get(session_id: str | None) -> dict | None:
    entry = _entries.get(session_id)
    if entry is None or entry["expires_at"] <= time.time():
        return None
    return entry


def delete(session_id: str | None) -> None:
    _entries.pop(session_id, None)

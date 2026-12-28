import hashlib
import hmac


def create_fingerprint(content: bytes, key: str) -> str:
    if len(key) < 32:
        raise ValueError("The fingerprint key must contain at least 32 characters.")
    return hmac.new(key.encode("utf-8"), content, hashlib.sha256).hexdigest()

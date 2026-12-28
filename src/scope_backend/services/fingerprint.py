from __future__ import annotations

import hashlib
import hmac

_PERCEPTUAL_HASH_LENGTH = 16


def create_fingerprint(content: bytes, key: str) -> str:
    if len(key) < 32:
        raise ValueError("The fingerprint key must contain at least 32 characters.")
    return hmac.new(key.encode("utf-8"), content, hashlib.sha256).hexdigest()


def perceptual_distance(first: str, second: str) -> int:
    if len(first) != _PERCEPTUAL_HASH_LENGTH or len(second) != _PERCEPTUAL_HASH_LENGTH:
        raise ValueError("Perceptual hashes must contain exactly 16 hexadecimal characters.")
    try:
        difference = int(first, 16) ^ int(second, 16)
    except ValueError as exc:
        raise ValueError("Perceptual hashes must contain only hexadecimal characters.") from exc
    return difference.bit_count()

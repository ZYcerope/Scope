from __future__ import annotations

import hashlib
import hmac

_PERCEPTUAL_HASH_BITS = 64
_PERCEPTUAL_HASH_LENGTH = 16


def create_fingerprint(content: bytes, key: str) -> str:
    if len(key) < 32:
        raise ValueError("The fingerprint key must contain at least 32 characters.")
    return hmac.new(key.encode("utf-8"), content, hashlib.sha256).hexdigest()


def verify_fingerprint(content: bytes, key: str, expected: str) -> bool:
    return hmac.compare_digest(create_fingerprint(content, key), expected)


def create_perceptual_hash(luminance: bytes, width: int = 9, height: int = 8) -> str:
    if width < 2 or height < 1 or len(luminance) != width * height:
        raise ValueError("Perceptual hash input does not match the expected 9 by 8 grid.")
    value = 0
    for row in range(height):
        offset = row * width
        for column in range(width - 1):
            value = (value << 1) | int(luminance[offset + column] > luminance[offset + column + 1])
    return f"{value & ((1 << _PERCEPTUAL_HASH_BITS) - 1):0{_PERCEPTUAL_HASH_LENGTH}x}"


def perceptual_distance(first: str, second: str) -> int:
    if len(first) != _PERCEPTUAL_HASH_LENGTH or len(second) != _PERCEPTUAL_HASH_LENGTH:
        raise ValueError("Perceptual hashes must contain exactly 16 hexadecimal characters.")
    try:
        difference = int(first, 16) ^ int(second, 16)
    except ValueError as exc:
        raise ValueError("Perceptual hashes must contain only hexadecimal characters.") from exc
    return difference.bit_count()

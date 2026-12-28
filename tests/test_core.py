import pytest

from scope_backend.core.rate_limit import RateLimiter
from scope_backend.services.fingerprint import (
    create_fingerprint,
    create_perceptual_hash,
    perceptual_distance,
    verify_fingerprint,
)

_SECRET = "a" * 48


def test_fingerprint_is_keyed_and_verifiable() -> None:
    fingerprint = create_fingerprint(b"image-bytes", _SECRET)
    assert len(fingerprint) == 64
    assert verify_fingerprint(b"image-bytes", _SECRET, fingerprint)
    assert not verify_fingerprint(b"other-bytes", _SECRET, fingerprint)
    with pytest.raises(ValueError):
        create_fingerprint(b"image-bytes", "short")


def test_perceptual_hash_and_hamming_distance() -> None:
    dark = bytes([10] * 9 * 8)
    bright_gradient = bytes(value for row in range(8) for value in range(8, -1, -1))
    dark_hash = create_perceptual_hash(dark)
    gradient_hash = create_perceptual_hash(bright_gradient)
    assert len(dark_hash) == 16
    assert len(gradient_hash) == 16
    assert perceptual_distance(dark_hash, dark_hash) == 0
    assert perceptual_distance(dark_hash, gradient_hash) == 64
    with pytest.raises(ValueError):
        create_perceptual_hash(b"short")
    with pytest.raises(ValueError):
        perceptual_distance("xyz", dark_hash)


async def test_rate_limiter_allows_burst_then_refills() -> None:
    now = 0.0

    def clock() -> float:
        return now

    limiter = RateLimiter(limit=2, window_seconds=10.0, clock=clock)
    first = await limiter.check("subject")
    second = await limiter.check("subject")
    blocked = await limiter.check("subject")
    assert first.allowed and second.allowed
    assert not blocked.allowed
    assert blocked.retry_after_seconds == 5
    now = 5.0
    after_refill = await limiter.check("subject")
    assert after_refill.allowed
    assert after_refill.remaining == 0


async def test_rate_limiter_isolates_keys_and_bounds_memory() -> None:
    limiter = RateLimiter(limit=1, window_seconds=60.0, max_keys=2, clock=lambda: 0.0)
    assert (await limiter.check("first")).allowed
    assert (await limiter.check("second")).allowed
    assert (await limiter.check("third")).allowed
    assert not (await limiter.check("third")).allowed

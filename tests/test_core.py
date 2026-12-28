import pytest

from scope_backend.core.rate_limit import RateLimiter
from scope_backend.services.fingerprint import create_fingerprint, perceptual_distance

_SECRET = "a" * 48


def test_fingerprint_is_keyed_and_deterministic() -> None:
    fingerprint = create_fingerprint(b"image-bytes", _SECRET)
    assert len(fingerprint) == 64
    assert fingerprint == create_fingerprint(b"image-bytes", _SECRET)
    assert fingerprint != create_fingerprint(b"other-bytes", _SECRET)
    with pytest.raises(ValueError):
        create_fingerprint(b"image-bytes", "short")


def test_perceptual_distance_counts_changed_bits() -> None:
    assert perceptual_distance("0000000000000000", "0000000000000000") == 0
    assert perceptual_distance("0000000000000000", "ffffffffffffffff") == 64
    assert perceptual_distance("0000000000000000", "000000000000000f") == 4
    with pytest.raises(ValueError):
        perceptual_distance("xyz", "0000000000000000")
    with pytest.raises(ValueError):
        perceptual_distance("zzzzzzzzzzzzzzzz", "0000000000000000")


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

def luminance_statistics(pixels: bytes) -> tuple[float, float]: ...
def vision_metrics(
    pixels: bytes,
    width: int,
    height: int,
) -> tuple[
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
    float,
]: ...
def extended_metrics(
    pixels: bytes,
    width: int,
    height: int,
) -> tuple[list[float], str, str]: ...
def perceptual_hash(pixels: bytes, width: int, height: int) -> str: ...
def hamming_distance(first: str, second: str) -> int: ...

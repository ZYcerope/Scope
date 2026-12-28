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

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
def histogram_summary(
    pixels: bytes,
    width: int,
    height: int,
) -> tuple[float, float, float, float, float, float]: ...

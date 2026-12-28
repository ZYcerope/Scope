from enum import StrEnum

ANALYSIS_VERSION = "cv-2"


class NailSite(StrEnum):
    UNSPECIFIED = "unspecified"
    LEFT_THUMB = "left_thumb"
    LEFT_INDEX = "left_index"
    LEFT_MIDDLE = "left_middle"
    LEFT_RING = "left_ring"
    LEFT_LITTLE = "left_little"
    RIGHT_THUMB = "right_thumb"
    RIGHT_INDEX = "right_index"
    RIGHT_MIDDLE = "right_middle"
    RIGHT_RING = "right_ring"
    RIGHT_LITTLE = "right_little"
    LEFT_GREAT_TOE = "left_great_toe"
    LEFT_SECOND_TOE = "left_second_toe"
    LEFT_THIRD_TOE = "left_third_toe"
    LEFT_FOURTH_TOE = "left_fourth_toe"
    LEFT_LITTLE_TOE = "left_little_toe"
    RIGHT_GREAT_TOE = "right_great_toe"
    RIGHT_SECOND_TOE = "right_second_toe"
    RIGHT_THIRD_TOE = "right_third_toe"
    RIGHT_FOURTH_TOE = "right_fourth_toe"
    RIGHT_LITTLE_TOE = "right_little_toe"


class QualitySignal(StrEnum):
    LOW_RESOLUTION = "low_resolution"
    UNDEREXPOSED = "underexposed"
    OVEREXPOSED = "overexposed"
    LOW_CONTRAST = "low_contrast"
    BLURRY = "blurry"
    FLAT_TEXTURE = "flat_texture"
    SHADOW_CLIPPING = "shadow_clipping"
    HIGHLIGHT_CLIPPING = "highlight_clipping"
    UNEVEN_ILLUMINATION = "uneven_illumination"


class QualityGate(StrEnum):
    BASIC_CHECKS_PASSED = "basic_checks_passed"
    RECAPTURE_RECOMMENDED = "recapture_recommended"

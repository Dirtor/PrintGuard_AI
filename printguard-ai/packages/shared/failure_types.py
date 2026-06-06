from enum import Enum


class FailureType(str, Enum):
    FIRST_LAYER = "first_layer_failure"
    LAYER_SHIFT = "layer_shift"
    SUPPORT_COLLAPSE = "support_collapse"

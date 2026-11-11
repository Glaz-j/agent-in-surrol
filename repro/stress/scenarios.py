"""Predeclared stronger conditions; v1 calibration is never overwritten."""
import copy

CONDITIONS = ("clean", "position6", "attenuation_long", "attenuation_strong")


def specification(condition):
    if condition not in CONDITIONS:
        raise ValueError("unknown stress condition")
    spec = {"version": "efficiency-stress-v1", "condition": condition,
            "translation_m": [0.0, 0.0, 0.0], "attenuation": None}
    if condition == "position6":
        spec["translation_m"] = [0.006, 0.0, 0.0]
    elif condition.startswith("attenuation"):
        spec["attenuation"] = {"start_step": 6,
                               "stop_step_exclusive": 18 if condition == "attenuation_long" else 12,
                               "gain": 0.5 if condition == "attenuation_long" else 0.25}
    return copy.deepcopy(spec)

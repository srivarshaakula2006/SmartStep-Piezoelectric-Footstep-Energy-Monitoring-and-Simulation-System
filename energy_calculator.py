"""Estimate electrical power and energy using simple stated assumptions."""

import math


LOAD_RESISTANCE_OHMS = 1000.0
MEASUREMENT_DURATION_SECONDS = 0.5


def calculate_energy(voltage, load_resistance=LOAD_RESISTANCE_OHMS,
                     duration=MEASUREMENT_DURATION_SECONDS):
    """Return estimated power (W) and energy (J) for a voltage reading."""
    if isinstance(voltage, bool) or not isinstance(voltage, (int, float)):
        raise ValueError("Voltage must be a number.")
    if not math.isfinite(voltage) or voltage < 0:
        raise ValueError("Voltage must be finite and non-negative.")
    if (
        isinstance(load_resistance, bool)
        or not isinstance(load_resistance, (int, float))
        or not math.isfinite(load_resistance)
        or load_resistance <= 0
    ):
        raise ValueError("Load resistance must be a positive number.")
    if (
        isinstance(duration, bool)
        or not isinstance(duration, (int, float))
        or not math.isfinite(duration)
        or duration <= 0
    ):
        raise ValueError("Measurement duration must be a positive number.")

    power_watts = voltage ** 2 / load_resistance
    energy_joules = power_watts * duration
    return round(power_watts, 8), round(energy_joules, 8)

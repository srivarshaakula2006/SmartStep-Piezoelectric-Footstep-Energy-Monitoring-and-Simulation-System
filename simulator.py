"""Generate software-only simulated footstep sensor readings."""

import random


PRESSURE_VOLTAGE_RANGES = {
    "Low": (0.25, 1.20),
    "Medium": (1.21, 2.80),
    "High": (2.81, 5.00),
}


def simulate_footstep(pressure_level):
    """Return one simulated voltage in volts for the selected pressure."""
    if pressure_level not in PRESSURE_VOLTAGE_RANGES:
        raise ValueError("Pressure must be Low, Medium, or High.")

    lowest, highest = PRESSURE_VOLTAGE_RANGES[pressure_level]
    return round(random.uniform(lowest, highest), 3)


def simulate_footsteps(count, pressure_level):
    """Return a list of simulated voltage readings."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("Footstep count must be a positive whole number.")
    if count > 1000:
        raise ValueError("Generate no more than 1,000 footsteps at a time.")
    return [simulate_footstep(pressure_level) for _ in range(count)]

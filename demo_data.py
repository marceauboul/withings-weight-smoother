"""Synthetic body-composition data for the demo mode.

Lets you (and anyone evaluating the app) see the full dashboard without
connecting a real Withings account. Enable with WITHINGS_DEMO=1.
"""

import math
import random


def generate_demo_data(days=210, seed=42):
    """Return ~`days` of realistic, noisy weigh-ins trending gently downward."""
    rng = random.Random(seed)
    now = 1_751_500_000  # a fixed recent-ish unix timestamp (keeps output stable)
    day = 86400

    records = []
    for d in range(days):
        # Skip ~30% of days — people don't weigh in every single day.
        if rng.random() < 0.30:
            continue

        t = now - (days - d) * day
        progress = d / days  # 0 -> 1 over the window

        # Weight glides from ~102 kg to ~95 kg with daily water-weight noise.
        base_weight = 102.0 - 7.0 * progress
        weight = base_weight + rng.gauss(0, 0.7) + 0.3 * math.sin(d / 6.0)

        # Body fat trends down a bit faster than weight (losing fat, keeping muscle).
        fat_ratio = 24.5 - 2.8 * progress + rng.gauss(0, 0.6)

        fat_mass = weight * fat_ratio / 100.0
        fat_free_mass = weight - fat_mass
        muscle_mass = fat_free_mass * 0.55 + rng.gauss(0, 0.3)
        bone_mass = 3.15 + rng.gauss(0, 0.02)
        hydration = fat_free_mass * 0.73 + rng.gauss(0, 0.4)
        visceral_fat = 11.0 - 3.0 * progress + rng.gauss(0, 0.4)

        # Weigh-in mostly around 7am, occasionally off (feeds the confidence score).
        hour_offset = int(rng.gauss(7 * 3600, 40 * 60))

        records.append({
            "timestamp": t + hour_offset,
            "weight": round(weight, 3),
            "fat_ratio": round(fat_ratio, 3),
            "fat_mass": round(fat_mass, 3),
            "fat_free_mass": round(fat_free_mass, 3),
            "muscle_mass": round(muscle_mass, 3),
            "bone_mass": round(bone_mass, 3),
            "hydration": round(hydration, 3),
            "visceral_fat": round(visceral_fat, 1),
        })

    records.sort(key=lambda r: r["timestamp"])
    return records

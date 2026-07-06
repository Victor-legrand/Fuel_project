"""Tests du moteur nutritionnel rule-based."""

from app.models.enums import DigestiveTolerance, Intensity, Level, Sport
from app.services.nutrition_engine import (
    ActivityInput,
    AthleteInput,
    compute_recommendation,
)


def rec(duration=120, intensity=Intensity.moderate, sport=Sport.running,
        level=Level.intermediate, tolerance=DigestiveTolerance.medium,
        temperature=None, elevation=None, recommended=None):
    return compute_recommendation(
        AthleteInput(level=level, digestive_tolerance=tolerance, weight_kg=70,
                     recommended_gph=recommended),
        ActivityInput(
            sport=sport, duration_min=duration, intensity=intensity,
            temperature_c=temperature, elevation_gain_m=elevation,
        ),
    )


# ---------------------------------------------------------- bandes de durée


def test_short_easy_activity_needs_no_carbs():
    r = rec(duration=45, intensity=Intensity.easy)
    assert r.carbs_per_hour == 0
    assert r.fueling_slots == []


def test_short_race_stays_under_30gph():
    r = rec(duration=50, intensity=Intensity.race)
    assert 0 < r.carbs_per_hour <= 30


def test_1_to_2_hours_between_30_and_60():
    r = rec(duration=90, intensity=Intensity.moderate)
    assert 30 <= r.carbs_per_hour <= 60


def test_2_to_4_hours_between_60_and_90():
    r = rec(duration=180, intensity=Intensity.race, tolerance=DigestiveTolerance.good)
    assert 60 <= r.carbs_per_hour <= 90


def test_over_4_hours_at_least_70():
    r = rec(duration=300, intensity=Intensity.moderate, tolerance=DigestiveTolerance.good)
    assert r.carbs_per_hour >= 70


def test_total_carbs_consistent_with_rate():
    r = rec(duration=180, intensity=Intensity.moderate, tolerance=DigestiveTolerance.good)
    assert r.total_carbs == round(r.carbs_per_hour * 3)


# ------------------------------------------------------- tolérance digestive


def test_low_tolerance_caps_at_50_and_warns():
    r = rec(duration=240, intensity=Intensity.competition, tolerance=DigestiveTolerance.low)
    assert r.carbs_per_hour <= 50
    assert any("tolérance" in w.lower() for w in r.warnings)


def test_elite_good_tolerance_can_exceed_90_on_bike():
    r = rec(
        duration=300, intensity=Intensity.competition, sport=Sport.cycling,
        level=Level.elite, tolerance=DigestiveTolerance.very_good,
    )
    assert r.carbs_per_hour >= 100
    assert r.carbs_per_hour <= 120


def test_intermediate_runner_race_capped_at_90():
    r = rec(
        duration=300, intensity=Intensity.competition, sport=Sport.running,
        level=Level.intermediate, tolerance=DigestiveTolerance.very_good,
    )
    assert r.carbs_per_hour <= 90


# ----------------------------------------------------------------- modifieurs


def test_cycling_target_higher_than_running():
    run = rec(duration=180, sport=Sport.running, tolerance=DigestiveTolerance.good)
    bike = rec(duration=180, sport=Sport.cycling, tolerance=DigestiveTolerance.good)
    assert bike.carbs_per_hour >= run.carbs_per_hour


def test_heat_caps_carbs_and_adds_sodium_note():
    hot = rec(duration=300, intensity=Intensity.competition, sport=Sport.cycling,
              level=Level.elite, tolerance=DigestiveTolerance.very_good, temperature=34)
    assert hot.carbs_per_hour <= 80
    assert any("chaleur" in w.lower() for w in hot.warnings)
    assert "sodium" in hot.sodium_note.lower()


def test_trail_big_climb_warns_to_fuel_before_climbs():
    r = rec(duration=240, sport=Sport.trail, elevation=1800, tolerance=DigestiveTolerance.good)
    assert any("montée" in w.lower() for w in r.warnings)


# ------------------------------------------------------------------ créneaux


def test_slots_intervals_bounded_15_to_45_min():
    r = rec(duration=180, intensity=Intensity.race, tolerance=DigestiveTolerance.good)
    minutes = [s.minute for s in r.fueling_slots]
    assert len(minutes) >= 3
    gaps = [b - a for a, b in zip(minutes, minutes[1:])]
    assert all(15 <= g <= 45 for g in gaps)


def test_first_slot_before_35_minutes():
    r = rec(duration=150, intensity=Intensity.moderate)
    assert r.fueling_slots[0].minute <= 35


def test_no_slot_in_final_15_minutes():
    r = rec(duration=120, intensity=Intensity.moderate)
    assert all(s.minute <= 105 for s in r.fueling_slots)


# --------------------------------------------- personnalisation (profil digestif)


def test_personalized_target_replaces_generic():
    # Générique 180 min modérée bonne tolérance = 70 g/h ; profil digestif dit 60.
    r = rec(duration=180, tolerance=DigestiveTolerance.good, recommended=60)
    assert r.carbs_per_hour == 60
    assert "profil digestif" in r.explanation


def test_personalized_target_clamped_when_history_too_low():
    # Historique quasi vide (22 g/h) : la cible ne s'effondre pas sous 50 % du générique.
    r = rec(duration=180, tolerance=DigestiveTolerance.good, recommended=22)
    assert r.carbs_per_hour == 35  # 70 * 0.5


def test_personalized_target_cannot_exceed_115_percent():
    r = rec(duration=180, tolerance=DigestiveTolerance.good, recommended=110)
    assert r.carbs_per_hour <= 70 * 1.15


def test_personalization_ignored_for_short_activities():
    short = rec(duration=60, recommended=80)
    baseline = rec(duration=60)
    assert short.carbs_per_hour == baseline.carbs_per_hour


def test_heat_cap_still_applies_over_personalization():
    r = rec(duration=300, intensity=Intensity.competition, sport=Sport.cycling,
            level=Level.elite, tolerance=DigestiveTolerance.very_good,
            temperature=34, recommended=110)
    assert r.carbs_per_hour <= 80


def test_explanation_mentions_target():
    r = rec(duration=180, tolerance=DigestiveTolerance.good)
    assert f"{r.carbs_per_hour:.0f} g/h" in r.explanation

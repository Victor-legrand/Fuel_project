"""Tests import GPX + mapping Strava + bilan plan vs réel."""

import io

from app.integrations.strava import map_strava_activity
from app.models.enums import Sport
from app.services.gpx_import import GPXParseError, parse_gpx

import pytest

# GPX minimal : 3 points, 10 minutes, montée de 40 m (au-dessus du seuil de bruit).
GPX_SAMPLE = b"""<?xml version="1.0" encoding="UTF-8"?>
<gpx version="1.1" creator="test" xmlns="http://www.topografix.com/GPX/1/1">
  <trk><name>Sortie test</name><trkseg>
    <trkpt lat="45.9000" lon="6.1200"><ele>420</ele><time>2026-07-05T08:00:00Z</time></trkpt>
    <trkpt lat="45.9050" lon="6.1250"><ele>445</ele><time>2026-07-05T08:05:00Z</time></trkpt>
    <trkpt lat="45.9100" lon="6.1300"><ele>460</ele><time>2026-07-05T08:10:00Z</time></trkpt>
  </trkseg></trk>
</gpx>"""


# ------------------------------------------------------------------ GPX pur


def test_parse_gpx_extracts_metrics():
    parsed = parse_gpx(GPX_SAMPLE)
    assert parsed.duration_min == 10
    assert parsed.distance_km and 1.0 < parsed.distance_km < 2.0
    assert parsed.elevation_gain_m == 40
    assert parsed.point_count == 3


def test_parse_gpx_rejects_invalid_xml():
    with pytest.raises(GPXParseError):
        parse_gpx(b"pas du xml")


def test_parse_gpx_rejects_trace_without_time():
    no_time = GPX_SAMPLE.replace(b"<time>2026-07-05T08:00:00Z</time>", b"") \
                        .replace(b"<time>2026-07-05T08:05:00Z</time>", b"") \
                        .replace(b"<time>2026-07-05T08:10:00Z</time>", b"")
    with pytest.raises(GPXParseError):
        parse_gpx(no_time)


# -------------------------------------------------------------- GPX via API


def test_gpx_upload_creates_completed_activity(auth_client):
    r = auth_client.post(
        "/imports/gpx?sport=trail",
        files={"file": ("sortie.gpx", io.BytesIO(GPX_SAMPLE), "application/gpx+xml")},
    )
    assert r.status_code == 201, r.text
    data = r.json()
    assert data["duration_min"] == 10
    assert data["elevation_gain_m"] == 40

    activity = auth_client.get(f"/activities/{data['activity_id']}").json()
    assert activity["sport"] == "trail"
    assert activity["status"] == "completed"
    assert activity["source"] == "gpx"


# --------------------------------------------------------- mapping Strava


def strava_raw(**overrides):
    raw = {
        "id": 123456, "sport_type": "Run", "start_date": "2026-07-04T07:30:00Z",
        "moving_time": 4500, "elapsed_time": 4700, "distance": 15200.0,
        "total_elevation_gain": 260.0,
    }
    raw.update(overrides)
    return raw


def test_map_strava_run():
    activity = map_strava_activity(1, strava_raw())
    assert activity is not None
    assert activity.sport == Sport.running
    assert activity.planned_duration_min == 75
    assert activity.planned_distance_km == 15.2
    assert activity.external_id == "strava-123456"
    assert activity.source == "strava"


def test_map_strava_sport_types():
    assert map_strava_activity(1, strava_raw(sport_type="TrailRun")).sport == Sport.trail
    assert map_strava_activity(1, strava_raw(sport_type="Ride")).sport == Sport.cycling
    assert map_strava_activity(1, strava_raw(sport_type="GravelRide")).sport == Sport.gravel


def test_map_strava_skips_unsupported_and_short():
    assert map_strava_activity(1, strava_raw(sport_type="Swim")) is None
    assert map_strava_activity(1, strava_raw(moving_time=600, elapsed_time=600)) is None


def test_strava_connect_requires_configuration(auth_client):
    # Sans STRAVA_CLIENT_ID/SECRET, l'endpoint explique quoi faire.
    r = auth_client.get("/integrations/strava/connect")
    assert r.status_code == 503
    assert "strava.com/settings/api" in r.json()["detail"]


# ------------------------------------------------------- bilan plan vs réel


def test_activity_summary_compares_plan_and_actual(auth_client):
    auth_client.put("/me/profile", json={"level": "advanced", "digestive_tolerance": "good"})
    r = auth_client.post("/activities", json={
        "sport": "running", "planned_duration_min": 120, "intensity": "moderate",
    })
    activity_id = r.json()["id"]
    plan = auth_client.post(f"/activities/{activity_id}/generate-plan").json()
    auth_client.post(f"/activities/{activity_id}/start")

    # Confirme la moitié des prises, saute une.
    events = plan["events"]
    for event in events[: len(events) // 2]:
        auth_client.post(
            f"/activities/{activity_id}/fueling-events/{event['id']}/confirm",
            json={"minute": event["minute"]},
        )
    auth_client.post(f"/activities/{activity_id}/fueling-events/{events[-1]['id']}/skip")

    summary = auth_client.get(f"/activities/{activity_id}/summary").json()
    assert summary["planned_total_carbs"] == plan["total_carbs"]
    assert summary["events_taken"] == len(events) // 2
    assert summary["events_skipped"] == 1
    assert summary["actual_total_carbs"] > 0
    assert summary["adherence_pct"] is not None
    assert summary["verdict"]

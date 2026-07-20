"""Import de fichiers GPX — parsing sans dépendance externe (xml.etree).

Extrait durée, distance (haversine) et D+ (avec seuil anti-bruit GPS).
L'import FIT viendra ensuite (nécessite le SDK Garmin FIT ou fitparse).
"""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime

# Le bruit altimétrique GPS fait osciller l'élévation de quelques mètres :
# on n'accumule le D+ que par paliers d'au moins 3 m.
ELEVATION_NOISE_THRESHOLD_M = 3.0
EARTH_RADIUS_M = 6371000


@dataclass
class ParsedGPX:
    duration_min: int
    distance_km: float | None
    elevation_gain_m: float | None
    start_time: datetime | None
    point_count: int


class GPXParseError(Exception):
    pass


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def _strip_ns(tag: str) -> str:
    return tag.split("}")[-1]


def parse_gpx(content: bytes) -> ParsedGPX:
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise GPXParseError(f"Fichier GPX invalide : {error}") from error

    points: list[tuple[float, float, float | None, datetime | None]] = []
    for element in root.iter():
        if _strip_ns(element.tag) != "trkpt":
            continue
        try:
            lat, lon = float(element.attrib["lat"]), float(element.attrib["lon"])
        except (KeyError, ValueError):
            continue
        elevation: float | None = None
        timestamp: datetime | None = None
        for child in element:
            name = _strip_ns(child.tag)
            if name == "ele" and child.text:
                try:
                    elevation = float(child.text)
                except ValueError:
                    pass
            elif name == "time" and child.text:
                try:
                    timestamp = datetime.fromisoformat(child.text.replace("Z", "+00:00"))
                except ValueError:
                    pass
        points.append((lat, lon, elevation, timestamp))

    if len(points) < 2:
        raise GPXParseError("Aucune trace exploitable dans ce fichier GPX")

    # Distance cumulée
    distance_m = sum(
        _haversine_m(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1])
        for i in range(len(points) - 1)
    )

    # D+ : accumulation par paliers pour filtrer le bruit GPS
    gain = 0.0
    reference: float | None = None
    has_elevation = False
    for _, _, elevation, _ in points:
        if elevation is None:
            continue
        has_elevation = True
        if reference is None:
            reference = elevation
        elif elevation >= reference + ELEVATION_NOISE_THRESHOLD_M:
            gain += elevation - reference
            reference = elevation
        elif elevation < reference:
            reference = elevation

    # Durée : premier -> dernier timestamp
    timestamps = [t for _, _, _, t in points if t is not None]
    if timestamps:
        duration_min = max(1, round((timestamps[-1] - timestamps[0]).total_seconds() / 60))
        start_time = timestamps[0]
    else:
        raise GPXParseError("Ce GPX ne contient pas d'horodatage (trace sans <time>)")

    return ParsedGPX(
        duration_min=duration_min,
        distance_km=round(distance_m / 1000, 2) if distance_m > 0 else None,
        elevation_gain_m=round(gain) if has_elevation else None,
        start_time=start_time,
        point_count=len(points),
    )

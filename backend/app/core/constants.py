"""Shared enums and constants used across the domain."""
from enum import StrEnum


class ZoneType(StrEnum):
    GATE = "gate"
    CONCOURSE = "concourse"
    SEATING = "seating"
    FOOD_COURT = "food_court"
    RESTROOM = "restroom"
    MEDICAL = "medical"
    PARKING = "parking"
    VIP = "vip"


class CongestionLevel(StrEnum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentType(StrEnum):
    FIRE = "fire"
    MEDICAL = "medical"
    SECURITY = "security"
    LOST_CHILD = "lost_child"
    CROWD_SURGE = "crowd_surge"
    INFRASTRUCTURE = "infrastructure"


class IncidentSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(StrEnum):
    REPORTED = "reported"
    DISPATCHED = "dispatched"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class RouteProfile(StrEnum):
    FASTEST = "fastest"
    LEAST_CROWDED = "least_crowded"
    WHEELCHAIR = "wheelchair"
    EVACUATION = "evacuation"


SUPPORTED_LANGUAGES = ["en", "es", "fr", "pt", "ar", "de", "ja", "hi"]

CONGESTION_THRESHOLDS = {
    CongestionLevel.LOW: 0.45,
    CongestionLevel.MODERATE: 0.70,
    CongestionLevel.HIGH: 0.88,
    CongestionLevel.CRITICAL: 1.0,
}

"""Idempotent database seeding: stadium zone graph, demo users, initial telemetry.

The zone graph models a realistic World Cup venue: 4 gates, ring concourses on
two levels, seating sectors, food courts, restrooms, medical posts, parking
and a VIP level — with adjacency distances in meters for the router.
"""
import asyncio
import random
from datetime import UTC, datetime

from sqlalchemy import select

from app.core.database import Base, get_engine, get_session_factory
from app.core.logging import configure_logging, get_logger
from app.core.security import Role, hash_password
from app.models import QueueMetric, User, Zone, ZoneReading

logger = get_logger(__name__)

# (code, name, type, level, capacity, x, y, accessible, {neighbor: meters})
ZONES: list[tuple] = [
    ("GA", "Gate A (North)", "gate", 1, 4000, 50, 4, True, {"C1": 60, "P1": 120}),
    ("GB", "Gate B (East)", "gate", 1, 4000, 96, 50, True, {"C2": 60, "P2": 120}),
    ("GC", "Gate C (South)", "gate", 1, 4000, 50, 96, True, {"C3": 60, "P3": 120}),
    ("GD", "Gate D (West)", "gate", 1, 4000, 4, 50, True, {"C4": 60, "P4": 120}),
    ("C1", "North Concourse", "concourse", 1, 6000, 50, 18, True, {"GA": 60, "C2": 140, "C4": 140, "S1": 45, "F1": 55, "R1": 40, "M1": 70}),
    ("C2", "East Concourse", "concourse", 1, 6000, 82, 50, True, {"GB": 60, "C1": 140, "C3": 140, "S2": 45, "F2": 55, "R2": 40}),
    ("C3", "South Concourse", "concourse", 1, 6000, 50, 82, True, {"GC": 60, "C2": 140, "C4": 140, "S3": 45, "CS1": 50}),
    ("C4", "West Concourse", "concourse", 1, 6000, 18, 50, True, {"GD": 60, "C3": 140, "C1": 140, "S4": 45, "M2": 60, "U1": 35}),
    ("U1", "Upper Concourse (Elevator Bank)", "concourse", 2, 4000, 22, 42, True, {"C4": 35, "S5": 50, "F3": 60, "V1": 80}),
    ("S1", "North Stand (Sectors 101-118)", "seating", 1, 18000, 50, 30, True, {"C1": 45}),
    ("S2", "East Stand (Sectors 119-136)", "seating", 1, 18000, 70, 50, True, {"C2": 45}),
    ("S3", "South Stand (Sectors 137-154)", "seating", 1, 18000, 50, 70, True, {"C3": 45}),
    ("S4", "West Stand (Sectors 155-172)", "seating", 1, 18000, 30, 50, True, {"C4": 45}),
    ("S5", "Upper Tier (Sectors 201-240)", "seating", 2, 12000, 38, 38, True, {"U1": 50}),
    ("F1", "North Food Court", "food_court", 1, 1200, 58, 14, True, {"C1": 55}),
    ("F2", "East Food Court", "food_court", 1, 1200, 88, 58, True, {"C2": 55}),
    ("F3", "Upper Food Court", "food_court", 2, 900, 30, 30, True, {"U1": 60}),
    ("R1", "North Restrooms", "restroom", 1, 400, 42, 14, True, {"C1": 40}),
    ("R2", "East Restrooms", "restroom", 1, 400, 88, 42, True, {"C2": 40}),
    ("M1", "Medical Post North", "medical", 1, 60, 62, 20, True, {"C1": 70}),
    ("M2", "Medical Post West", "medical", 1, 60, 12, 42, True, {"C4": 60}),
    ("CS1", "Guest Services / Reunification Point", "concourse", 1, 300, 58, 88, True, {"C3": 50}),
    ("V1", "VIP & Hospitality Suites", "vip", 2, 1500, 30, 20, True, {"U1": 80}),
    ("P1", "Parking Lot P1 (Accessible)", "parking", 1, 3000, 50, 0, True, {"GA": 120}),
    ("P2", "Parking Lot P2", "parking", 1, 3000, 100, 50, False, {"GB": 120}),
    ("P3", "Parking Lot P3", "parking", 1, 3000, 50, 100, False, {"GC": 120}),
    ("P4", "Parking Lot P4 (Ride-share)", "parking", 1, 3000, 0, 50, True, {"GD": 120}),
]

DEMO_USERS = [
    ("admin@stadiummind.ai", "Ava Rodriguez", Role.ADMIN, "StadiumMind!Admin1"),
    ("commander@stadiummind.ai", "Marcus Chen", Role.COMMANDER, "StadiumMind!Cmd1"),
    ("operator@stadiummind.ai", "Priya Sharma", Role.OPERATOR, "StadiumMind!Ops1"),
    ("volunteer@stadiummind.ai", "Diego Fernandez", Role.VOLUNTEER, "StadiumMind!Vol1"),
    ("fan@stadiummind.ai", "Yuki Tanaka", Role.FAN, "StadiumMind!Fan1"),
]


def _symmetrize(zones: list[tuple]) -> list[tuple]:
    """Ensure the adjacency graph is undirected."""
    by_code = {z[0]: dict(z[8]) for z in zones}
    for code, neighbors in list(by_code.items()):
        for neighbor, distance in neighbors.items():
            by_code.setdefault(neighbor, {})[code] = distance
    return [(*z[:8], by_code[z[0]]) for z in zones]


async def seed() -> None:
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = get_session_factory()
    async with factory() as session:
        existing = (await session.execute(select(Zone))).scalars().first()
        if existing:
            logger.info("Database already seeded; skipping")
            return

        now = datetime.now(UTC)
        rng = random.Random(2026)
        for code, name, ztype, level, capacity, x, y, accessible, neighbors in _symmetrize(ZONES):
            zone = Zone(
                code=code, name=name, zone_type=ztype, level=level, capacity=capacity,
                x=x, y=y, is_accessible=accessible, neighbors=neighbors,
            )
            session.add(zone)
            await session.flush()
            occupancy = int(capacity * rng.uniform(0.25, 0.85))
            session.add(
                ZoneReading(
                    zone_id=zone.id, occupancy=occupancy,
                    flow_in_per_min=rng.randint(5, 60), flow_out_per_min=rng.randint(5, 50),
                    recorded_at=now,
                )
            )
            if ztype in ("food_court", "gate", "restroom"):
                session.add(
                    QueueMetric(
                        zone_id=zone.id, queue_length=rng.randint(10, 180),
                        service_rate_per_min=round(rng.uniform(3.0, 6.5), 1), recorded_at=now,
                    )
                )

        for email, name, role, password in DEMO_USERS:
            session.add(
                User(
                    email=email, full_name=name, role=role.value,
                    hashed_password=hash_password(password),
                )
            )
        await session.commit()
        logger.info("Seeded %d zones and %d demo users", len(ZONES), len(DEMO_USERS))


if __name__ == "__main__":
    configure_logging()
    asyncio.run(seed())

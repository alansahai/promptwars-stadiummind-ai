"""Smart Indoor Navigation.

Routes are computed with Dijkstra over the zone adjacency graph. The edge cost
function is profile-aware:

- fastest        → pure distance
- least_crowded  → distance × (1 + 4·density²), heavily penalising packed zones
- wheelchair     → fastest, restricted to step-free accessible zones
- evacuation     → shortest paths to every gate, avoiding the incident zone
"""
import heapq

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import RouteProfile, ZoneType
from app.core.exceptions import NotFoundError
from app.models import Zone
from app.repositories.telemetry import TelemetryRepository, ZoneRepository
from app.schemas.navigation import EvacuationResponse, RouteResponse, RouteStep
from app.services.gemini import GeminiService

WALKING_SPEED_M_PER_MIN = 75.0
WHEELCHAIR_SPEED_M_PER_MIN = 55.0


class NavigationService:
    def __init__(self, session: AsyncSession, gemini: GeminiService) -> None:
        self.zones = ZoneRepository(session)
        self.telemetry = TelemetryRepository(session)
        self.gemini = gemini

    async def _graph(self) -> tuple[dict[str, Zone], dict[str, float]]:
        """Return zones keyed by code plus current density per code."""
        zones = {z.code: z for z in await self.zones.list_all()}
        readings = await self.telemetry.latest_readings(per_zone=1)
        density: dict[str, float] = {}
        for zone in zones.values():
            zone_readings = readings.get(zone.id) or []
            occupancy = zone_readings[0].occupancy if zone_readings else 0
            density[zone.code] = min(occupancy / max(zone.capacity, 1), 1.0)
        return zones, density

    @staticmethod
    def _edge_cost(profile: RouteProfile, distance: float, dest_density: float) -> float:
        if profile == RouteProfile.LEAST_CROWDED:
            return distance * (1 + 4 * dest_density**2)
        if profile == RouteProfile.EVACUATION:
            return distance * (1 + 2 * dest_density)
        return distance

    def _dijkstra(
        self,
        zones: dict[str, Zone],
        density: dict[str, float],
        origin: str,
        destination: str,
        profile: RouteProfile,
        blocked: set[str] | None = None,
    ) -> list[str] | None:
        blocked = blocked or set()
        wheelchair = profile == RouteProfile.WHEELCHAIR
        dist: dict[str, float] = {origin: 0.0}
        prev: dict[str, str] = {}
        heap: list[tuple[float, str]] = [(0.0, origin)]
        visited: set[str] = set()
        while heap:
            cost, code = heapq.heappop(heap)
            if code in visited:
                continue
            visited.add(code)
            if code == destination:
                path = [code]
                while code in prev:
                    code = prev[code]
                    path.append(code)
                return list(reversed(path))
            zone = zones[code]
            for neighbor_code, distance in (zone.neighbors or {}).items():
                neighbor = zones.get(neighbor_code)
                if not neighbor or neighbor_code in blocked:
                    continue
                if wheelchair and not neighbor.is_accessible:
                    continue
                edge = self._edge_cost(profile, float(distance), density.get(neighbor_code, 0.0))
                new_cost = cost + edge
                if new_cost < dist.get(neighbor_code, float("inf")):
                    dist[neighbor_code] = new_cost
                    prev[neighbor_code] = code
                    heapq.heappush(heap, (new_cost, neighbor_code))
        return None

    def _build_response(
        self, path: list[str], zones: dict[str, Zone], density: dict[str, float], profile: RouteProfile
    ) -> RouteResponse:
        steps: list[RouteStep] = []
        for i, code in enumerate(path):
            zone = zones[code]
            if i == 0:
                instruction = f"Start at {zone.name}"
            elif i == len(path) - 1:
                instruction = f"Arrive at {zone.name}"
            else:
                prev_zone = zones[path[i - 1]]
                direction = "up" if zone.level > prev_zone.level else "down" if zone.level < prev_zone.level else None
                instruction = (
                    f"Take the {'elevator' if profile == RouteProfile.WHEELCHAIR else 'stairs or escalator'} {direction} to {zone.name}"
                    if direction
                    else f"Continue through {zone.name}"
                )
            steps.append(
                RouteStep(
                    zone_code=zone.code, zone_name=zone.name, x=zone.x, y=zone.y,
                    level=zone.level, instruction=instruction,
                    density=round(density.get(code, 0.0), 3), is_accessible=zone.is_accessible,
                )
            )
        total_distance = sum(
            float(zones[path[i]].neighbors.get(path[i + 1], 0)) for i in range(len(path) - 1)
        )
        speed = WHEELCHAIR_SPEED_M_PER_MIN if profile == RouteProfile.WHEELCHAIR else WALKING_SPEED_M_PER_MIN
        exposure = sum(density.get(c, 0.0) for c in path) / max(len(path), 1)
        return RouteResponse(
            profile=profile,
            total_distance_m=round(total_distance, 1),
            estimated_minutes=round(total_distance / speed, 1),
            crowd_exposure=round(exposure, 3),
            steps=steps,
        )

    async def route(self, origin: str, destination: str, profile: RouteProfile) -> RouteResponse:
        zones, density = await self._graph()
        origin, destination = origin.upper(), destination.upper()
        if origin not in zones:
            raise NotFoundError(f"Origin zone '{origin}' not found")
        if destination not in zones:
            raise NotFoundError(f"Destination zone '{destination}' not found")
        path = self._dijkstra(zones, density, origin, destination, profile)
        if not path:
            raise NotFoundError("No viable route between these zones for the selected profile")
        response = self._build_response(path, zones, density, profile)
        if response.crowd_exposure > 0.7:
            response.advisory = await self.gemini.generate(
                f"A stadium route from {zones[origin].name} to {zones[destination].name} passes through "
                f"zones with average density {response.crowd_exposure:.0%}. Give a one-sentence advisory for the fan.",
                fallback=(
                    "Heavy crowds along this route — allow extra time, keep children close, "
                    "and consider the least-crowded routing option."
                ),
            )
        return response

    async def evacuation(self, zone_code: str) -> EvacuationResponse:
        zones, density = await self._graph()
        zone_code = zone_code.upper()
        if zone_code not in zones:
            raise NotFoundError(f"Zone '{zone_code}' not found")
        gates = [z.code for z in zones.values() if z.zone_type == ZoneType.GATE.value]
        routes: list[RouteResponse] = []
        for gate in gates:
            if gate == zone_code:
                continue
            path = self._dijkstra(zones, density, zone_code, gate, RouteProfile.EVACUATION)
            if path:
                routes.append(self._build_response(path, zones, density, RouteProfile.EVACUATION))
        routes.sort(key=lambda r: r.estimated_minutes)
        routes = routes[:3]
        guidance = await self.gemini.generate(
            f"Evacuation from {zones[zone_code].name}: {len(routes)} exit routes, fastest "
            f"{routes[0].estimated_minutes if routes else 'n/a'} min. Write 2 calm sentences of evacuation guidance.",
            fallback=(
                "Move calmly toward the nearest highlighted exit and follow steward instructions. "
                "Do not run, keep to the right, and assist anyone with reduced mobility."
            ),
        )
        return EvacuationResponse(from_zone=zone_code, routes=routes, guidance=guidance)

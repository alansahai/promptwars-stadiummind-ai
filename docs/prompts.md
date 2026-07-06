# Prompt Documentation

All Gemini interaction is centralized in `backend/app/services/gemini.py` and
invoked from four services. Design principles:

1. **Grounding over generation** — every prompt embeds live telemetry (occupancy,
   flows, queues, incidents). The system persona forbids inventing zone names
   or numbers.
2. **Structured output** — decision-support prompts request a single JSON object
   validated against the same Pydantic schema as the deterministic fallback, so
   live and offline modes are indistinguishable to clients.
3. **Fallback parity** — each call site ships an expert-system fallback of the
   same shape; Gemini upgrades fluency, never structure.

## System persona (all calls)

> You are StadiumMind AI, the operations intelligence for a FIFA World Cup 2026
> smart stadium. Be precise, calm and safety-first. Ground every answer in the
> live telemetry provided. Never invent zone names or numbers.

## Prompt catalog

### 1. Congestion forecast explanation (`CrowdService.forecast`)
```
Zone {name}: occupancy {n}/{capacity}, net flow {f}/min,
forecast {[(minutes, density), …]}.
In 2-3 sentences, explain the congestion outlook and one recommended action
for stadium operators.
```
*Free text; fallback: templated analysis of the damped-flow model's peak.*

### 2. Route advisory (`NavigationService.route`, only when exposure > 70%)
```
A stadium route from {origin} to {destination} passes through zones with
average density {pct}. Give a one-sentence advisory for the fan.
```

### 3. Evacuation guidance (`NavigationService.evacuation`)
```
Evacuation from {zone}: {k} exit routes, fastest {m} min.
Write 2 calm sentences of evacuation guidance.
```

### 4. Incident response plan (`IncidentService._generate_plan`) — JSON
```
Incident: {type} ({severity}) in zone {zone}. Title: … Details: …
Standard doctrine: {doctrine}.
Produce JSON with keys: checklist, dispatch ({unit, count, staging_zone,
rationale}), risk_analysis, estimated_resolution_minutes.
Adapt the doctrine to the specific details.
```
*Fallback: the doctrine itself with severity-scaled unit counts and ETA.*

### 5. Fan chat (`AssistantService.fan_chat`)
```
Live stadium telemetry: {occupancy, busiest zones, longest waits}
Event knowledge: {schedule, food, parking, transport, accessibility, tickets}
Conversation so far: {history}
Fan asks (answer in {language}): {message}
```

### 6. Volunteer copilot (`AssistantService.volunteer_chat`)
```
You are briefing a stadium volunteer. Telemetry: {…} Active incidents: {n}.
Conversation: {history}
Volunteer asks: {message}
Give precise, procedural guidance. Escalate anything involving safety.
```

### 7. Translation (`AssistantService.translate`)
```
Translate the following stadium message to {language}.
Output only the translation.

{text}
```

### 8. Volunteer action plan (`AssistantService.action_plan`) — JSON
```
A stadium volunteer reports: {situation} (zone {zone}).
Produce JSON: steps (5 concrete actions), escalate_to (string or null),
talking_points (2 calm sentences to say to fans).
```

### 9. Executive insights (`InsightsService.ai_insights`) — JSON
```
Stadium KPIs: {…}. Active alerts: {…}. Recent incidents: {…}.
Produce JSON: executive_summary (3 sentences), current_risks,
recommended_actions, operational_insights.
```

## Safety & robustness
- JSON responses are regex-extracted and parsed defensively; any failure serves
  the validated fallback (never a 500 to the user).
- User input is length-capped by Pydantic before reaching prompts (4000 chars),
  and conversation history is truncated to the last 6 turns.
- All calls run in a thread executor with exceptions logged and contained.

# FlytBase Assignment ? Drone Security Analyst Agent

## 1. Feature Spec
**Value to property owner:** A docked drone can patrol on a schedule and an agent turns raw video/telemetry into clear, searchable security insights. The owner gets real-time alerts for risky events and a searchable log of what happened, without watching hours of footage.

**Key requirements (3):**
1. **Detect & log events:** Identify objects/activity from each frame (e.g., person/vehicle/loitering) and store with time, location, and telemetry context.
2. **Real-time alerts:** Trigger rule-based security/safety alerts (e.g., loitering at gate at midnight, unknown person, low battery).
3. **Frame-by-frame index & query:** Persist every frame in a searchable index (SQLite) so users can query by time or object (e.g., ?show all truck events?).

## 2. Architecture (simple)
**Flow:** `Simulated Video Frames + Telemetry -> Frame Analyzer (object/event extraction) -> Rule Engine (alerts) -> SQLite Index -> Streamlit Dashboard / Q&A`

- **Input:** `data.py` provides timed frames (text descriptions) and telemetry (location, altitude, speed, battery).
- **Analyzer:** `agent.py` extracts objects/events via keyword/VLM-placeholder logic (easy to swap with a real VLM like CLIP/BLIP/LLaVA later).
- **Alerting:** rule checks (time window + location + object/event + battery safety).
- **Storage/Index:** SQLite table `frames` (frame_id, timestamp, location, description, objects, event, alert_level, alert_message, telemetry).
- **UI:** Streamlit dashboard shows logs, alerts, searchable index, summary, and follow-up Q&A.

## 3. Prototype Notes
- Built in Python + Streamlit.
- Video frames simulated as text descriptions (per assignment). Telemetry simulated per timestamp.
- AI-assisted component: detection/alert rule scaffolding and test generation were drafted with AI, then reviewed/adjusted.

## 4. Frame-by-frame Indexing
- Each frame is stored as one row in SQLite with timestamp and extracted object labels.
- Supports queries by:
  - **Time:** `timestamp = HH:MM`
  - **Object:** `objects LIKE %truck%` (also person/dog/van etc.)
- This can scale by moving to Postgres + vector DB (embeddings per frame) and adding object/event tables.

## 5. Testing
**How tested:**
- Unit tests (`test_agent.py`) validate:
  - truck is logged correctly
  - midnight loitering alert is raised
  - unknown person alert is raised
  - time-based query works
  - summary/Q&A responds
**Dynamic/emergency cases covered in data/rules:** after-hours person, unknown person with backpack, low-battery safety alert.

## 6. Results (examples)
- Log: `blue Ford F150 parked at garage, 12:00.`
- Alert: `Person loitering at main gate, 00:01.`
- Query: ?show all truck events? returns F150 entries.

## 7. AI Tool Usage (specific)
- Used AI coding assistant to scaffold the project structure, draft extraction/alert rules, and generate initial test cases.
- Manually reviewed and adjusted rules (after-hours/loitering), data scenarios, and dashboard queries to match assignment requirements.

## 8. Assumptions
- Frame descriptions simulate VLM output from real video.
- Single property, fixed camera/drone patrol route.
- Timestamps are same-day HH:MM for simplicity.

## 9. Next Steps (with more time)
- Replace text-simulated frames with real video + VLM (e.g., CLIP/BLIP) per frame.
- Add object tracking across frames (same person/vehicle IDs) and richer rules.
- Use embeddings + vector search for semantic queries (?suspicious behavior near gate?).
- Add auth, multi-camera support, and deployment hardening.

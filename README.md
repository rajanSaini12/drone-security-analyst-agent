# Drone Security Analyst Agent (Prototype)

Simulated docked-drone property monitoring agent. It processes video-frame descriptions + telemetry, extracts objects/events, raises alerts, and indexes frames in SQLite for search.

## What it does
- Processes simulated drone telemetry and video frames
- Detects objects/events (person, vehicle, loitering, etc.) and logs with context
- Raises security/safety alerts via rules
- Indexes frames frame-by-frame in SQLite (query by time/object)
- Streamlit dashboard + 1-line summary + follow-up Q&A

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Run tests
```bash
python -m unittest test_agent.py
```

## Files
- `app.py` - Streamlit dashboard
- `agent.py` - analysis, alert rules, SQLite indexing, Q&A
- `data.py` - simulated frames and telemetry
- `test_agent.py` - basic behavior tests
- `report.md` - short report (convert to PDF for submission)

import sqlite3
import os
import re
from data import simulated_frames, simulated_telemetry

DB_PATH = "drone_index.db"

def get_db(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(path=DB_PATH):
    conn = get_db(path)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS frames (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        frame_id INTEGER,
        timestamp TEXT,
        location TEXT,
        description TEXT,
        objects TEXT,
        event TEXT,
        alert_level TEXT,
        alert_message TEXT,
        altitude_m REAL,
        speed_mps REAL,
        battery_pct INTEGER
    )
    """)
    conn.commit()
    return conn

def extract_objects(description):
    desc = description.lower()
    objects = []
    patterns = [
        ("blue ford f150", "blue Ford F150"),
        ("delivery van", "delivery van"),
        ("person", "person"),
        ("dog", "dog"),
        ("backpack", "backpack"),
    ]
    seen = set()
    for key, label in patterns:
        if key in desc and label.lower() not in seen:
            objects.append(label)
            seen.add(label.lower())
    # normalize vehicle types
    if ("f150" in desc or "truck" in desc or "pickup" in desc) and "truck" not in seen:
        objects.append("truck")
        seen.add("truck")
    if ("van" in desc) and "van" not in seen:
        objects.append("van")
        seen.add("van")
    return objects

def extract_event(description):
    desc = description.lower()
    if "loitering" in desc: return "loitering"
    if "entering" in desc: return "entering"
    if "leaving" in desc: return "leaving"
    if "parked" in desc: return "parked"
    if "stopped" in desc: return "stopped"
    if "carrying" in desc: return "carrying"
    if "walking" in desc: return "walking"
    return "detected"

def parse_hhmm(ts):
    h, m = ts.split(":")
    return int(h) * 60 + int(m)

def evaluate_alert(frame, objects, event, telemetry):
    desc = frame.description.lower()
    ts = frame.timestamp
    mins = parse_hhmm(ts)
    location = frame.location.replace("_", " ")
    alerts = []

    # Rule 1: loitering at gate during late night/early morning
    if event == "loitering" and "gate" in frame.location:
        if mins <= 5*60 or mins >= 22*60:
            alerts.append(("HIGH", f"Person loitering at {location}, {ts}."))
        else:
            alerts.append(("MEDIUM", f"Loitering detected at {location}, {ts}."))

    # Rule 2: unknown person
    if "person" in [o.lower() for o in objects] and "unknown" in desc:
        alerts.append(("HIGH", f"Unknown person at {location}, {ts}."))

    # Rule 3: any person after 22:00
    if "person" in [o.lower() for o in objects] and mins >= 22*60:
        msg = f"Person detected after hours at {location}, {ts}."
        if not any(msg == a[1] for a in alerts):
            alerts.append(("MEDIUM", msg))

    # Rule 4: safety - low battery
    if telemetry and telemetry.battery_pct < 35:
        alerts.append(("SAFETY", f"Low battery ({telemetry.battery_pct}%) during mission at {ts}."))

    if not alerts:
        return "INFO", ""
    priority = {"HIGH": 3, "SAFETY": 2, "MEDIUM": 1, "INFO": 0}
    top = max(alerts, key=lambda x: priority[x[0]])
    combined = " | ".join(a[1] for a in alerts)
    return top[0], combined

def format_log(frame, objects, event):
    loc = frame.location.replace("_", " ")
    main = objects[0] if objects else "object"
    if event == "loitering":
        return f"{main} loitering at {loc}, {frame.timestamp}."
    if event in ("entering", "leaving", "parked", "stopped", "walking", "carrying"):
        return f"{main} {event} at {loc}, {frame.timestamp}."
    return f"{main} detected at {loc}, {frame.timestamp}."

def process_all(path=DB_PATH):
    if os.path.exists(path):
        os.remove(path)
    conn = init_db(path)
    frames = simulated_frames()
    telemetry_list = simulated_telemetry()
    tel_by_ts = {t.timestamp: t for t in telemetry_list}
    logs = []
    alerts = []

    for f in frames:
        objs = extract_objects(f.description)
        event = extract_event(f.description)
        tel = tel_by_ts.get(f.timestamp)
        level, alert_msg = evaluate_alert(f, objs, event, tel)
        log_msg = format_log(f, objs, event)
        conn.execute("""
            INSERT INTO frames (frame_id,timestamp,location,description,objects,event,alert_level,alert_message,altitude_m,speed_mps,battery_pct)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (f.frame_id, f.timestamp, f.location, f.description, ", ".join(objs), event, level, alert_msg,
              tel.altitude_m if tel else None, tel.speed_mps if tel else None, tel.battery_pct if tel else None))
        logs.append({"frame_id": f.frame_id, "timestamp": f.timestamp, "log": log_msg, "objects": objs, "location": f.location})
        if alert_msg:
            for part in alert_msg.split(" | "):
                alerts.append({"timestamp": f.timestamp, "level": level, "message": part, "frame_id": f.frame_id})
    conn.commit()
    conn.close()
    return logs, alerts

def query_frames(path=DB_PATH, time=None, obj=None):
    conn = get_db(path)
    q = "SELECT * FROM frames WHERE 1=1"
    params = []
    if time:
        q += " AND timestamp = ?"
        params.append(time)
    if obj:
        q += " AND lower(objects) LIKE ?"
        params.append(f"%{obj.lower()}%")
    q += " ORDER BY frame_id"
    rows = [dict(r) for r in conn.execute(q, params).fetchall()]
    conn.close()
    return rows

def get_all_frames(path=DB_PATH):
    conn = get_db(path)
    rows = [dict(r) for r in conn.execute("SELECT * FROM frames ORDER BY frame_id").fetchall()]
    conn.close()
    return rows

def get_alerts(path=DB_PATH):
    conn = get_db(path)
    rows = [dict(r) for r in conn.execute("SELECT * FROM frames WHERE alert_message != '' ORDER BY frame_id").fetchall()]
    conn.close()
    return rows

def summarize_video(path=DB_PATH):
    rows = get_all_frames(path)
    if not rows:
        return "No frames processed."
    obj_counts = {}
    locations = set()
    alerts = 0
    for r in rows:
        locations.add(r["location"].replace("_"," "))
        if r["alert_message"]:
            alerts += 1
        for o in (r["objects"] or "").split(", "):
            o=o.strip()
            if not o: continue
            obj_counts[o]=obj_counts.get(o,0)+1
    top_objs = ", ".join(f"{k} ({v})" for k,v in sorted(obj_counts.items(), key=lambda x:-x[1])[:3])
    return (f"Across {len(rows)} frames at {len(locations)} locations, key detections were {top_objs}; "
            f"{alerts} alert(s) were raised, including potential security concerns at the main gate/backyard.")

def answer_question(question, path=DB_PATH):
    q = question.lower().strip()
    rows = get_all_frames(path)
    if not rows:
        return "No data indexed yet. Run processing first."
    if "how many" in q and "alert" in q:
        n = sum(1 for r in rows if r["alert_message"])
        return f"There were {n} frame(s) that triggered alerts."
    if "truck" in q or "f150" in q or "vehicle" in q:
        matches = [r for r in rows if any(x in (r["objects"] or "").lower() for x in ["f150","truck","van"])]
        if not matches: return "No vehicle events found."
        return "Vehicle events: " + "; ".join([f"{r['timestamp']} @ {r['location'].replace('_',' ')} - {r['objects']} ({r['event']})" for r in matches])
    if "person" in q:
        matches = [r for r in rows if "person" in (r["objects"] or "").lower()]
        if not matches: return "No person events found."
        return "Person events: " + "; ".join([f"{r['timestamp']} @ {r['location'].replace('_',' ')} - {r['event']}" for r in matches])
    if "alert" in q:
        matches = [r for r in rows if r["alert_message"]]
        if not matches: return "No alerts."
        return "Alerts: " + " | ".join([f"[{r['alert_level']}] {r['alert_message']}" for r in matches])
    if "object" in q or "what was" in q or "what did" in q:
        all_objs = sorted({o.strip() for r in rows for o in (r["objects"] or "").split(",") if o.strip()})
        return "Objects seen: " + ", ".join(all_objs)
    if "summary" in q or "summarize" in q:
        return summarize_video(path)
    m = re.search(r'\b(\d{1,2}:\d{2})\b', q)
    if m:
        t = m.group(1).zfill(5)
        matches = query_frames(path, time=t)
        if matches: return f"At {t}: " + "; ".join([r["description"] for r in matches])
        return f"No frames found at {t}."
    for token in ["gate","garage","backyard","perimeter","dog","backpack"]:
        if token in q:
            matches = [r for r in rows if token in r["description"].lower() or token in r["location"].lower()]
            if matches:
                return f"Matches for '{token}': " + "; ".join([f"{r['timestamp']} {r['description']}" for r in matches])
    return "I can answer about objects, people, vehicles, alerts, or a specific time (HH:MM). Try: 'What objects were in the video?'"

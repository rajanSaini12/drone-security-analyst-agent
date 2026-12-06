import streamlit as st
import pandas as pd
from agent import process_all, get_all_frames, get_alerts, query_frames, summarize_video, answer_question, DB_PATH

st.set_page_config(page_title="Drone Security Analyst", page_icon="??", layout="wide")

st.markdown("""
<style>
.main {background-color: #0b1220;}
.block-container {padding-top: 1.2rem;}
.card {background:#121a2b; padding:1rem 1.2rem; border-radius:12px; border:1px solid #22314f; margin-bottom:0.8rem;}
.small {color:#9fb0d0; font-size:0.9rem;}
.alert-high {background:#3a1216; border:1px solid #b83a4b; padding:0.7rem 1rem; border-radius:10px; margin-bottom:0.5rem;}
.alert-medium {background:#3a2a12; border:1px solid #d8a23a; padding:0.7rem 1rem; border-radius:10px; margin-bottom:0.5rem;}
.alert-safety {background:#2a163a; border:1px solid #a56ad8; padding:0.7rem 1rem; border-radius:10px; margin-bottom:0.5rem;}
.logline {padding:0.35rem 0; border-bottom:1px solid #22314f;}
</style>
""", unsafe_allow_html=True)

st.title("?? Drone Security Analyst Agent")
st.caption("Simulated docked-drone property monitoring: telemetry + video frame analysis + alerts + indexed search.")

with st.sidebar:
    st.header("Controls")
    if st.button("? Run / Reprocess Simulation", use_container_width=True):
        logs, alerts = process_all(DB_PATH)
        st.session_state["logs"] = logs
        st.session_state["alerts"] = alerts
        st.session_state["ran"] = True
        st.success(f"Processed {len(logs)} frames. {len(alerts)} alert(s) raised.")
    st.markdown("---")
    st.markdown("**Data sources (simulated)**")
    st.write("- Video frames (text descriptions)")
    st.write("- Telemetry (time, location, altitude, speed, battery)")
    st.markdown("---")
    st.markdown("**Alert rules**")
    st.write("- Loitering at gate (late/early) ? HIGH")
    st.write("- Unknown person ? HIGH")
    st.write("- Person after 22:00 ? MEDIUM")
    st.write("- Battery < 35% ? SAFETY")

# auto-run on first load
if "ran" not in st.session_state:
    logs, alerts = process_all(DB_PATH)
    st.session_state["logs"] = logs
    st.session_state["alerts"] = alerts
    st.session_state["ran"] = True

frames = get_all_frames(DB_PATH)
alerts_rows = get_alerts(DB_PATH)

# Top metrics
c1, c2, c3, c4 = st.columns(4)
c1.metric("Frames Indexed", len(frames))
c2.metric("Alerts Raised", len(alerts_rows))
c3.metric("Objects Tracked", len(sorted({o.strip() for r in frames for o in (r["objects"] or "").split(',') if o.strip()})))
c4.metric("Locations", len(set(r["location"] for r in frames)))

st.markdown("### AI Video Summary")
st.info(summarize_video(DB_PATH))

tab1, tab2, tab3, tab4 = st.tabs(["?? Logs & Alerts", "?? Indexed Frames (Search)", "?? Ask the Agent", "??? Telemetry"])

with tab1:
    left, right = st.columns([1.2, 1])
    with left:
        st.subheader("Activity Logs")
        for item in st.session_state.get("logs", []):
            st.markdown(f"<div class='logline'><b>{item['timestamp']}</b> ? {item['log']}</div>", unsafe_allow_html=True)
    with right:
        st.subheader("Alerts")
        if not alerts_rows:
            st.success("No alerts.")
        for r in alerts_rows:
            level = r["alert_level"]
            cls = "alert-high" if level == "HIGH" else ("alert-safety" if level == "SAFETY" else "alert-medium")
            st.markdown(f"<div class='{cls}'><b>[{level}]</b> {r['alert_message']}</div>", unsafe_allow_html=True)

with tab2:
    st.subheader("Frame-by-frame Index")
    q1, q2, q3 = st.columns([1,1,1])
    with q1:
        time_q = st.text_input("Filter by time (HH:MM)", placeholder="e.g. 12:00")
    with q2:
        obj_q = st.text_input("Filter by object", placeholder="e.g. truck, person, dog")
    with q3:
        st.write("")
        st.write("")
        clear = st.button("Clear filters")

    if clear:
        time_q = ""
        obj_q = ""

    if time_q or obj_q:
        rows = query_frames(DB_PATH, time=time_q.strip() or None, obj=obj_q.strip() or None)
    else:
        rows = frames

    if rows:
        df = pd.DataFrame(rows)[["frame_id","timestamp","location","description","objects","event","alert_level","altitude_m","speed_mps","battery_pct"]]
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption(f"Showing {len(rows)} frame(s). Queryable by time or object.")
    else:
        st.warning("No matching frames.")

    st.markdown("#### Quick queries")
    qq1, qq2, qq3 = st.columns(3)
    if qq1.button("Show all truck events"):
        rows = query_frames(DB_PATH, obj="truck")
        st.dataframe(pd.DataFrame(rows)[["frame_id","timestamp","location","description","objects","event"]], use_container_width=True, hide_index=True)
    if qq2.button("Show all person events"):
        rows = query_frames(DB_PATH, obj="person")
        st.dataframe(pd.DataFrame(rows)[["frame_id","timestamp","location","description","objects","event"]], use_container_width=True, hide_index=True)
    if qq3.button("Show 00:01 frame"):
        rows = query_frames(DB_PATH, time="00:01")
        st.dataframe(pd.DataFrame(rows)[["frame_id","timestamp","location","description","objects","event"]], use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Follow-up Questions")
    st.write("Ask about what the agent saw (objects, people, vehicles, alerts, or a time like 12:00).")
    question = st.text_input("Your question", placeholder="What objects were in the video?")
    if st.button("Ask"):
        if question.strip():
            st.success(answer_question(question.strip(), DB_PATH))
        else:
            st.warning("Type a question first.")
    st.markdown("**Examples:**")
    st.code("What objects were in the video?\nShow vehicle events\nWere there any alerts?\nWhat happened at 00:01?")

with tab4:
    st.subheader("Telemetry + Frame Context")
    if frames:
        df = pd.DataFrame(frames)[["frame_id","timestamp","location","altitude_m","speed_mps","battery_pct","description"]]
        st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption("Telemetry is simulated and joined to each frame by timestamp.")

"""Autopilot dashboard (Streamlit). Run:  streamlit run dashboard.py
Shows results, lets you add a registration, run the agent, and view the audit trail."""
import csv, json, os, subprocess, sys
from collections import defaultdict
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
INPUT, RESULTS, AUDIT = "registrations.csv", "results.csv", "audit.jsonl"
ICON = {"CONFIRMED": "✅", "NEEDS_INFO": "❓", "DUPLICATE": "♻️", "FLAGGED": "🚨", "ERROR": "⚠️"}

st.set_page_config(page_title="Event Registration Autopilot", page_icon="🤖", layout="wide")
st.title("🤖 Event Registration Autopilot")
st.caption("Reads messy sign-ups, decides what to do, asks approval, acts, and logs every step.")


def load_results():
    if not os.path.exists(RESULTS):
        return pd.DataFrame(columns=["id", "name", "email", "event", "status", "reason", "notified"])
    return pd.read_csv(RESULTS, dtype=str).fillna("")


def load_inputs():
    if not os.path.exists(INPUT):
        return pd.DataFrame(columns=["id", "message"])
    return pd.read_csv(INPUT, dtype=str).fillna("")


def load_audit():
    trail = defaultdict(list)
    if os.path.exists(AUDIT):
        for line in open(AUDIT, encoding="utf-8"):
            if line.strip():
                d = json.loads(line)
                trail[str(d.get("row_id"))].append(d)
    return trail


# ---------------- sidebar: actions ----------------
with st.sidebar:
    st.header("Actions")

    st.subheader("1. Add a registration")
    with st.form("add", clear_on_submit=True):
        msg = st.text_area("Paste a sign-up message",
                           placeholder="Hi, I'm Sam Lee, sam.lee@college.edu, joining the Hackathon")
        if st.form_submit_button("Add to inbox") and msg.strip():
            inputs = load_inputs()
            new_id = int(inputs["id"].astype(int).max()) + 1 if len(inputs) else 1
            new = not os.path.exists(INPUT)
            with open(INPUT, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["id", "message"])
                w.writerow([new_id, msg.strip()])
            st.success(f"Added as row {new_id}")

    st.subheader("2. Run the agent")
    mock = st.checkbox("Use offline mock AI (backup)", value=False)
    if st.button("▶ Process new rows", type="primary"):
        cmd = [sys.executable, "agent.py", "--auto"] + (["--mock"] if mock else [])
        with st.spinner("Agent working..."):
            out = subprocess.run(cmd, capture_output=True, text=True, cwd=HERE)
        st.code((out.stdout or "") + (out.stderr or ""), language="text")

    st.subheader("3. Reset")
    if st.button("Clear results and logs"):
        for p in (RESULTS, AUDIT):
            if os.path.exists(p):
                os.remove(p)
        st.rerun()

    st.button("🔄 Refresh")

# ---------------- main ----------------
res, inputs, trail = load_results(), load_inputs(), load_audit()
pending = len(inputs) - len(res)
cols = st.columns(6)
cols[0].metric("In inbox", len(inputs))
cols[1].metric("Waiting", max(pending, 0))
for c, s in zip(cols[2:], ["CONFIRMED", "NEEDS_INFO", "DUPLICATE", "FLAGGED"]):
    c.metric(f"{ICON[s]} {s.replace('_', ' ').title()}", int((res["status"] == s).sum()))

if res.empty:
    st.info("No results yet. Use **Process new rows** in the sidebar to run the agent.")
    st.stop()

left, right = st.columns([2, 1])
with right:
    st.subheader("Outcomes")
    st.bar_chart(res["status"].value_counts())
with left:
    st.subheader("All registrations")
    pick = st.multiselect("Filter by status", sorted(res["status"].unique()),
                          default=sorted(res["status"].unique()))
    view = res[res["status"].isin(pick)][["id", "name", "email", "event", "status", "reason", "notified"]]
    st.dataframe(view, width="stretch", hide_index=True)

st.divider()
st.subheader("🔎 Audit trail (black box)")
rid = st.selectbox("Pick a row to inspect", res["id"].tolist())
orig = inputs[inputs["id"] == rid]
if len(orig):
    st.markdown("**Original message**")
    st.code(orig.iloc[0]["message"], language="text")
steps = trail.get(rid, [])
if steps:
    st.markdown("**What the agent did, step by step**")
    for d in steps:
        extra = {k: v for k, v in d.items() if k not in ("time", "row_id", "step")}
        st.write(f"`{d['time'][11:]}`  **{d['step']}**")
        st.json(extra, expanded=False)
else:
    st.caption("No audit entries for this row.")
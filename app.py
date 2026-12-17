import math
import random
import time
import streamlit as st
import plotly.graph_objects as go
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Industrial Conveyor Digital Twin", page_icon="🏭", layout="wide")

# -------------------- SESSION STATE --------------------
defaults = {
    "running": True, "fault": False, "temperature": 38.0,
    "vibration": 1.1, "products": 0, "rpm": 1200,
    "history": [], "chat": []
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# -------------------- SIMULATED DIGITAL TWIN --------------------
def update_machine():
    if st.session_state.running:
        st.session_state.products += random.choice([1, 1, 1, 2])
        st.session_state.rpm = 1200

        if st.session_state.fault:
            st.session_state.temperature = min(105, st.session_state.temperature + random.uniform(0.3, 1.0))
            st.session_state.vibration = min(10, st.session_state.vibration + random.uniform(0.08, 0.25))
        else:
            st.session_state.temperature += (38 - st.session_state.temperature) * 0.12 + random.uniform(-0.25, 0.25)
            st.session_state.vibration += (1.1 - st.session_state.vibration) * 0.15 + random.uniform(-0.04, 0.04)
    else:
        st.session_state.rpm = 0
        st.session_state.temperature += (30 - st.session_state.temperature) * 0.025

    st.session_state.temperature = max(20, st.session_state.temperature)
    st.session_state.vibration = max(0.1, st.session_state.vibration)

    if st.session_state.temperature >= 75 or st.session_state.vibration >= 6:
        health = "WARNING"
    else:
        health = "NORMAL"

    st.session_state.history.append({
        "time": time.strftime("%H:%M:%S"),
        "Temperature (°C)": round(st.session_state.temperature, 1),
        "Vibration (mm/s)": round(st.session_state.vibration, 2),
        "RPM": st.session_state.rpm
    })
    st.session_state.history = st.session_state.history[-60:]
    return health

# -------------------- 3D GEOMETRY HELPERS --------------------
def add_box(fig, center, size, color, name):
    cx, cy, cz = center
    sx, sy, sz = [v / 2 for v in size]
    vertices = [
        (cx-sx,cy-sy,cz-sz),(cx+sx,cy-sy,cz-sz),
        (cx+sx,cy+sy,cz-sz),(cx-sx,cy+sy,cz-sz),
        (cx-sx,cy-sy,cz+sz),(cx+sx,cy-sy,cz+sz),
        (cx+sx,cy+sy,cz+sz),(cx-sx,cy+sy,cz+sz)
    ]
    faces = [(0,1,2),(0,2,3),(4,6,5),(4,7,6),
             (0,4,5),(0,5,1),(1,5,6),(1,6,2),
             (2,6,7),(2,7,3),(3,7,4),(3,4,0)]
    fig.add_trace(go.Mesh3d(
        x=[v[0] for v in vertices], y=[v[1] for v in vertices],
        z=[v[2] for v in vertices],
        i=[f[0] for f in faces], j=[f[1] for f in faces], k=[f[2] for f in faces],
        color=color, opacity=1, name=name, hovertemplate=name+"<extra></extra>"
    ))

def add_cylinder_z(fig, x0, y0, z0, radius, length, color, name, segments=32):
    xs, ys, zs = [], [], []
    for z in (z0-length/2, z0+length/2):
        for n in range(segments):
            a = 2*math.pi*n/segments
            xs.append(x0 + radius*math.cos(a))
            ys.append(y0 + radius*math.sin(a))
            zs.append(z)
    ii, jj, kk = [], [], []
    for n in range(segments):
        nxt = (n+1) % segments
        ii.extend([n, n+segments, n])
        jj.extend([nxt, nxt+segments, nxt+segments])
        kk.extend([n+segments, nxt, nxt])
    fig.add_trace(go.Mesh3d(x=xs, y=ys, z=zs, i=ii, j=jj, k=kk,
                            color=color, name=name, opacity=1,
                            hovertemplate=name+"<extra></extra>"))

def add_motor(fig):
    # Motor cylinder along the X axis
    segments = 32
    xs, ys, zs = [], [], []
    for x in (-2.45, -1.55):
        for n in range(segments):
            a = 2*math.pi*n/segments
            xs.append(x)
            ys.append(0.82 + 0.34*math.cos(a))
            zs.append(0.95 + 0.34*math.sin(a))
    ii, jj, kk = [], [], []
    for n in range(segments):
        q = (n+1) % segments
        ii.extend([n, n+segments, n])
        jj.extend([q, q+segments, q+segments])
        kk.extend([n+segments, q, q])
    fig.add_trace(go.Mesh3d(x=xs,y=ys,z=zs,i=ii,j=jj,k=kk,
                            color="#159c91",name="Electric motor"))
    add_box(fig, (-2.0, 0.43, 0.95), (1.05,0.12,0.7), "#64748b", "Motor mount")

def build_conveyor():
    fig = go.Figure()
    # Main belt and supporting frame
    add_box(fig, (0,0.18,0), (5.8,0.16,1.65), "#202833", "Conveyor belt")
    add_box(fig, (0,-0.08,-0.78), (5.6,0.18,0.12), "#9aa8b8", "Left frame rail")
    add_box(fig, (0,-0.08,0.78), (5.6,0.18,0.12), "#9aa8b8", "Right frame rail")
    # Four legs
    for x in (-2.35, 2.35):
        for z in (-0.68, 0.68):
            add_box(fig, (x,-0.75,z), (0.16,1.35,0.16), "#64748b", "Support leg")
    # Rollers at both ends and intermediate support rollers
    for x in (-2.72, 2.72, -1.35, 0, 1.35):
        add_cylinder_z(fig, x, 0.18, 0, 0.19, 1.55, "#aebdca", "Roller")
    add_motor(fig)
    # Moving products are represented by their current virtual positions
    for idx in range(4):
        x = -2.1 + ((st.session_state.products * 0.055 + idx*1.25) % 4.5)
        color = ["#f4a340", "#4aa3d8", "#e6c84f", "#d97757"][idx]
        add_box(fig, (x,0.58,0), (0.58,0.62,0.62), color, f"Product {idx+1}")
    # Sensor indicator
    sensor_color = "#ef4444" if st.session_state.fault else "#22c55e"
    add_box(fig, (1.9,0.55,0.88), (0.18,0.24,0.18), sensor_color, "Sensor indicator")

    fig.update_layout(
        height=520, margin=dict(l=0,r=0,t=10,b=0),
        paper_bgcolor="#111827", plot_bgcolor="#111827",
        font=dict(color="white"),
        scene=dict(
            bgcolor="#111827",
            xaxis=dict(visible=False, range=[-3.5,3.5]),
            yaxis=dict(visible=False, range=[-1.6,1.6]),
            zaxis=dict(visible=False, range=[-1.2,1.8]),
            aspectmode="manual", aspectratio=dict(x=2.5,y=1.0,z=0.8),
            camera=dict(eye=dict(x=1.7,y=1.4,z=1.25))
        ),
        showlegend=False
    )
    return fig

# -------------------- CHATBOT --------------------
def chatbot_reply(question):
    q = question.lower()
    temp = st.session_state.temperature
    vib = st.session_state.vibration
    rpm = st.session_state.rpm
    health = "WARNING" if temp >= 75 or vib >= 6 else "NORMAL"

    # Optional generative AI: configure OPENAI_API_KEY in Streamlit Secrets.
    try:
        api_key = st.secrets.get("OPENAI_API_KEY", "")
        if api_key:
            from openai import OpenAI
            client = OpenAI(api_key=api_key)
            prompt = (
                "You are an industrial conveyor maintenance assistant for a student digital-twin demo. "
                "Use only the supplied simulated readings. Do not claim to control real machinery. "
                "Give safe, concise explanations and advise qualified inspection for real equipment.\\n"
                f"Machine running: {st.session_state.running}; RPM: {rpm}; "
                f"temperature: {temp:.1f} C; vibration: {vib:.2f} mm/s; "
                f"health: {health}; products: {st.session_state.products}.\\n"
                f"User question: {question}"
            )
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role":"system","content":prompt}],
                temperature=0.3
            )
            return response.choices[0].message.content
    except Exception:
        pass

    if any(w in q for w in ["status","health","condition"]):
        return f"Machine is {'RUNNING' if st.session_state.running else 'STOPPED'}. Health: {health}. RPM: {rpm}. Temperature: {temp:.1f} °C. Vibration: {vib:.2f} mm/s."
    if any(w in q for w in ["temperature","hot","heat"]):
        return f"Current simulated motor temperature is {temp:.1f} °C. Demo warning threshold is 75 °C. If a real motor overheats, isolate it according to site procedure and ask a qualified technician to inspect cooling, load and bearings."
    if any(w in q for w in ["vibration","shake","bearing"]):
        return f"Current simulated vibration is {vib:.2f} mm/s. High vibration can be associated with imbalance, misalignment, loose mounting or bearing wear. This demo uses illustrative values, not an engineering diagnosis."
    if any(w in q for w in ["product","count","production"]):
        return f"Simulated product count: {st.session_state.products}."
    if any(w in q for w in ["fault","problem","maintenance","warning"]):
        return f"Current health: {health}. Temperature: {temp:.1f} °C; vibration: {vib:.2f} mm/s. Check belt alignment, roller condition, motor cooling and mounting during a properly isolated inspection."
    if "stop" in q:
        return "Use the STOP MACHINE button in the control panel. This only stops the software simulation."
    if "start" in q or "run" in q:
        return "Use the START MACHINE button in the control panel to restart the software simulation."
    return "I can explain machine status, RPM, temperature, vibration, production count, faults and maintenance. Try: 'What is the machine status?'"

# -------------------- APP UI --------------------
st.title("🏭 Industrial Conveyor Belt — Digital Twin")
st.caption("Industry 4.0 | 3D virtual machine | Simulated IoT sensors | Maintenance assistant")
health = update_machine()

with st.sidebar:
    st.header("⚙️ Machine Controls")
    if st.button("▶ START MACHINE", use_container_width=True):
        st.session_state.running = True
        st.rerun()
    if st.button("⏹ STOP MACHINE", use_container_width=True):
        st.session_state.running = False
        st.rerun()
    if st.button("⚠️ TOGGLE FAULT", use_container_width=True):
        st.session_state.fault = not st.session_state.fault
        st.rerun()
    if st.button("↺ RESET SIMULATION", use_container_width=True):
        st.session_state.running = True
        st.session_state.fault = False
        st.session_state.temperature = 38.0
        st.session_state.vibration = 1.1
        st.session_state.products = 0
        st.session_state.history = []
        st.rerun()
    st.divider()
    st.write("**Simulation mode:**", "Fault injected" if st.session_state.fault else "Normal")
    st.caption("All sensor values are simulated. No physical PLC or machine is connected.")

# Auto-refresh for continuously changing simulation
st_autorefresh(interval=1500, key="conveyor_refresh")
health = "WARNING" if st.session_state.temperature >= 75 or st.session_state.vibration >= 6 else "NORMAL"

c1,c2,c3,c4 = st.columns(4)
c1.metric("Motor Speed", f"{st.session_state.rpm} RPM")
c2.metric("Temperature", f"{st.session_state.temperature:.1f} °C", delta="High" if st.session_state.temperature >= 75 else "Normal")
c3.metric("Vibration", f"{st.session_state.vibration:.2f} mm/s", delta="High" if st.session_state.vibration >= 6 else "Normal")
c4.metric("Product Count", st.session_state.products)

if health == "WARNING":
    st.error("⚠️ MACHINE HEALTH WARNING — simulated threshold exceeded. Inspect the machine model.")
else:
    st.success("✅ MACHINE HEALTH NORMAL")

left,right = st.columns([1.7,1])
with left:
    st.subheader("🧊 Interactive 3D Conveyor Model")
    st.plotly_chart(build_conveyor(), use_container_width=True, config={"scrollZoom":True})
    st.caption("Drag to rotate • Scroll to zoom • Hover over parts for labels")
with right:
    st.subheader("📊 Sensor Trends")
    if st.session_state.history:
        import pandas as pd
        df = pd.DataFrame(st.session_state.history).set_index("time")
        st.line_chart(df[["Temperature (°C)"]])
        st.line_chart(df[["Vibration (mm/s)"]])
        st.line_chart(df[["RPM"]])
    st.subheader("📋 Machine Parameters")
    st.write({
        "Machine": "Industrial Conveyor CT-01",
        "State": "RUNNING" if st.session_state.running else "STOPPED",
        "Health": health,
        "Fault Injection": st.session_state.fault
    })

st.divider()
st.subheader("🤖 AI Maintenance Chatbot")
st.caption("Optional generative AI is enabled when OPENAI_API_KEY is added to Streamlit Secrets. Without it, a built-in maintenance assistant answers common questions.")
for item in st.session_state.chat[-8:]:
    with st.chat_message(item["role"]):
        st.write(item["content"])

question = st.chat_input("Ask: Why is temperature high? What is machine status?")
if question:
    st.session_state.chat.append({"role":"user","content":question})
    answer = chatbot_reply(question)
    st.session_state.chat.append({"role":"assistant","content":answer})
    st.rerun()

with st.expander("📘 Project explanation / Digital Twin architecture"):
    st.markdown("""
    **Digital Twin workflow**

    1. Python simulation generates RPM, temperature, vibration and product-count values.
    2. The 3D conveyor is rendered from Python-generated Plotly geometry.
    3. The dashboard updates from the same simulation state.
    4. Fault injection increases simulated temperature and vibration.
    5. The chatbot reads the current simulated values and explains machine condition.

    **Important:** This is a software-only educational prototype. It is not connected to a real industrial conveyor, PLC, or certified safety system. The fault thresholds are illustrative and must not be used as real machine safety limits.
    """)

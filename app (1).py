
import math, random, time
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Conveyor Digital Twin", page_icon="🏭", layout="wide")
for k,v in {"running":True,"fault":False,"temp":38.0,"vib":1.1,"count":0,"tick":0,"history":[],"chat":[]}.items():
    if k not in st.session_state: st.session_state[k]=v

def update():
    st.session_state.tick += 1
    if st.session_state.running:
        st.session_state.count += random.choice([0,1,1,2])
        if st.session_state.fault:
            st.session_state.temp=min(105,st.session_state.temp+random.uniform(.3,.9))
            st.session_state.vib=min(10,st.session_state.vib+random.uniform(.08,.2))
        else:
            st.session_state.temp += (38-st.session_state.temp)*.12+random.uniform(-.2,.2)
            st.session_state.vib += (1.1-st.session_state.vib)*.15+random.uniform(-.03,.03)
    else:
        st.session_state.temp += (30-st.session_state.temp)*.025
    st.session_state.temp=max(20,st.session_state.temp)
    st.session_state.vib=max(.1,st.session_state.vib)
    st.session_state.history.append({"Time":time.strftime("%H:%M:%S"),"Temperature °C":round(st.session_state.temp,1),"Vibration mm/s":round(st.session_state.vib,2),"RPM":1200 if st.session_state.running else 0})
    st.session_state.history=st.session_state.history[-50:]

def box(fig, center, size, color, name):
    x,y,z=center; a,b,c=[v/2 for v in size]
    pts=[(x-a,y-b,z-c),(x+a,y-b,z-c),(x+a,y+b,z-c),(x-a,y+b,z-c),(x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)]
    faces=[(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)]
    fig.add_trace(go.Mesh3d(x=[q[0] for q in pts],y=[q[1] for q in pts],z=[q[2] for q in pts],
        i=[q[0] for q in faces],j=[q[1] for q in faces],k=[q[2] for q in faces],
        color=color,name=name,flatshading=True,hovertemplate=name+"<extra></extra>"))

def roller(fig,x,y=0.20,r=.13,length=1.48,color="#b8c2cc",name="Roller"):
    n=32; X=[];Y=[];Z=[]
    for zz in [ -length/2, length/2 ]:
        for i in range(n):
            a=2*math.pi*i/n; X.append(x+r*math.cos(a));Y.append(y+r*math.sin(a));Z.append(zz)
    I=[];J=[];K=[]
    for i in range(n):
        j=(i+1)%n; I += [i,i+n,i]; J += [j,j+n,j+n]; K += [i+n,j,j]
    fig.add_trace(go.Mesh3d(x=X,y=Y,z=Z,i=I,j=J,k=K,color=color,name=name,hovertemplate=name+"<extra></extra>"))

def model():
    f=go.Figure()
    # Steel frame, support legs and feet
    for z in [-.82,.82]:
        box(f,(0,-.10,z),(5.9,.22,.16),"#64748b","Steel side beam")
        for x in [-2.4,2.4]:
            box(f,(x,-.78,z),(.16,1.25,.16),"#94a3b8","Support leg")
            box(f,(x,-1.42,z),(.42,.10,.34),"#475569","Foot plate")
    for x in [-2.5,-1.25,0,1.25,2.5]:
        box(f,(x,-.12,0),(.12,.16,1.55),"#9aa7b5","Cross member")
    # Rubber belt, return belt and moving transverse cleats
    box(f,(0,.23,0),(5.45,.075,1.48),"#20262e","Rubber conveyor belt")
    box(f,(0,-.30,0),(5.1,.055,1.30),"#343b43","Return belt")
    off=(st.session_state.tick*.10)%0.38 if st.session_state.running else 0
    for i in range(16):
        x=-2.55+((i*.38+off)%5.1)
        box(f,(x,.278,0),(.035,.018,1.43),"#59636d","Belt cleat")
    # Drums and idler rollers, across belt width
    for x,n in [(-2.68,"Tail drum"),(2.68,"Drive drum"),(-1.55,"Idler roller"),(0,"Idler roller"),(1.55,"Idler roller")]:
        roller(f,x,name=n)
        for z in [-.80,.80]:
            box(f,(x,.20,z),(.25,.26,.10),"#334155","Bearing housing")
    # Motor, gearbox, coupling and cooling fins
    box(f,(2.98,-.02,.99),(.68,.20,.50),"#475569","Gearbox")
    # Motor body along X axis
    f.add_trace(go.Cylinder(x=3.35,y=.18,z=.99,radius=.29,height=.95,
        direction="x",colorscale=[[0,"#087f75"],[1,"#16b6a6"]],showscale=False,
        name="Electric motor",hoverinfo="name"))
    for x in [2.98,3.08,3.18,3.28,3.38,3.48,3.58]:
        box(f,(x,.18,.99),(.035,.39,.39),"#087f75","Motor cooling fin")
    # Sensor mast and photoelectric sensor
    box(f,(1.78,.69,.82),(.09,.80,.09),"#a3adb8","Sensor bracket")
    box(f,(1.78,1.12,.82),(.34,.16,.22),"#eab308","Photoelectric sensor")
    box(f,(1.78,1.12,.69),(.09,.09,.08),"#ef4444" if st.session_state.fault else "#22c55e","Sensor light")
    # Cartons moving along the belt
    palette=["#d99a42","#4c9bd6","#e3c34f","#d77d62"]
    for i in range(4):
        x=-2.25+((st.session_state.count*.075+i*1.30)%4.65)
        z=-.18 if i%2==0 else .18
        box(f,(x,.66,z),(.58,.70,.58),palette[i],f"Product carton {i+1}")
        box(f,(x,.66+.355,z),(.12,.012,.59),"#f5e7c8",f"Carton tape {i+1}")
    # Safety guard rails
    for z in [-.96,.96]:
        for x in [-2.25,-.75,.75,2.25]:
            box(f,(x,.46,z),(.07,.48,.07),"#b6c0ca","Guard post")
        f.add_trace(go.Scatter3d(x=[-2.65,2.65],y=[.70,.70],z=[z,z],mode="lines",
            line=dict(color="#e2e8f0",width=6),name="Safety guard rail"))
    f.update_layout(height=620,margin=dict(l=0,r=0,t=0,b=0),paper_bgcolor="#0b1220",
        font=dict(color="white"),showlegend=False,
        scene=dict(bgcolor="#0b1220",xaxis=dict(visible=False,range=[-3.7,4.1]),
        yaxis=dict(visible=False,range=[-1.7,1.55]),zaxis=dict(visible=False,range=[-1.5,1.5]),
        aspectmode="manual",aspectratio=dict(x=2.4,y=1.1,z=1.0),
        camera=dict(eye=dict(x=1.7,y=1.4,z=1.55))))
    return f

def answer(q):
    q=q.lower(); t=st.session_state.temp; v=st.session_state.vib
    health="WARNING" if t>=75 or v>=6 else "NORMAL"
    try:
        key=st.secrets.get("OPENAI_API_KEY","")
        if key:
            from openai import OpenAI
            client=OpenAI(api_key=key)
            prompt=(f"Industrial conveyor demo assistant. Simulated status running={st.session_state.running}, "
                    f"RPM={1200 if st.session_state.running else 0}, temperature={t:.1f} C, vibration={v:.2f} mm/s, "
                    f"health={health}, products={st.session_state.count}. Never claim real-machine control. User: {q}")
            r=client.chat.completions.create(model="gpt-4o-mini",messages=[{"role":"system","content":prompt}])
            return r.choices[0].message.content
    except Exception: pass
    if any(w in q for w in ["status","health","condition"]):
        return f"Machine {'RUNNING' if st.session_state.running else 'STOPPED'}; health {health}; temperature {t:.1f} °C; vibration {v:.2f} mm/s; products {st.session_state.count}."
    if "temperature" in q or "hot" in q:
        return f"Simulated temperature is {t:.1f} °C. Demo warning threshold is 75 °C. For real equipment, have a qualified technician inspect cooling, loading and bearings."
    if "vibration" in q or "bearing" in q:
        return f"Simulated vibration is {v:.2f} mm/s. Possible real causes include imbalance, misalignment, loose mounting or bearing wear."
    if "product" in q or "count" in q:
        return f"Simulated product count: {st.session_state.count}."
    if "fault" in q or "maintenance" in q:
        return f"Health: {health}. Inspect belt tracking, rollers, bearings, motor cooling and frame fasteners using proper isolation procedures."
    return "Ask about machine status, temperature, vibration, production count, faults or maintenance."

st.title("🏭 Industrial Conveyor Belt — Realistic Digital Twin")
st.caption("Interactive 3D machine • Python sensor simulation • Fault detection • Maintenance chatbot")
with st.sidebar:
    st.header("Machine controls")
    if st.button("▶ START",use_container_width=True): st.session_state.running=True; st.rerun()
    if st.button("⏹ STOP",use_container_width=True): st.session_state.running=False; st.rerun()
    if st.button("⚠ TOGGLE FAULT",use_container_width=True): st.session_state.fault=not st.session_state.fault; st.rerun()
    if st.button("↺ RESET",use_container_width=True):
        for k,v in {"running":True,"fault":False,"temp":38.0,"vib":1.1,"count":0,"tick":0,"history":[]}.items(): st.session_state[k]=v
        st.rerun()
    st.info("Software simulation only. Not connected to physical machinery or PLC.")
st_autorefresh(interval=1500,key="refresh")
update()
health="WARNING" if st.session_state.temp>=75 or st.session_state.vib>=6 else "NORMAL"
a,b,c,d=st.columns(4)
a.metric("Motor RPM",1200 if st.session_state.running else 0)
b.metric("Temperature",f"{st.session_state.temp:.1f} °C")
c.metric("Vibration",f"{st.session_state.vib:.2f} mm/s")
d.metric("Products",st.session_state.count)
if health=="WARNING": st.error("⚠️ Simulated machine health warning")
else: st.success("✅ Machine health normal")
left,right=st.columns([1.7,1])
with left:
    st.subheader("3D industrial conveyor")
    st.plotly_chart(model(),use_container_width=True,config={"scrollZoom":True})
    st.caption("Drag to rotate • Scroll to zoom • Hover for component labels")
with right:
    st.subheader("Live sensor trends")
    df=pd.DataFrame(st.session_state.history)
    if not df.empty:
        st.line_chart(df.set_index("Time")[["Temperature °C"]])
        st.line_chart(df.set_index("Time")[["Vibration mm/s"]])
        st.line_chart(df.set_index("Time")[["RPM"]])
    st.subheader("Asset information")
    st.write({"Asset ID":"CONV-001","State":"RUNNING" if st.session_state.running else "STOPPED","Health":health,"Fault mode":st.session_state.fault})
st.divider()
st.subheader("🤖 Maintenance chatbot")
st.caption("Built-in assistant works without an API key. For generative AI, add OPENAI_API_KEY in Streamlit Secrets.")
for m in st.session_state.chat[-8:]:
    with st.chat_message(m["role"]): st.write(m["content"])
q=st.chat_input("Ask about status, temperature, vibration or maintenance...")
if q:
    st.session_state.chat.append({"role":"user","content":q})
    st.session_state.chat.append({"role":"assistant","content":answer(q)})
    st.rerun()
with st.expander("Digital Twin explanation"):
    st.write("Python generates simulated machine telemetry. Plotly renders the 3D frame, belt, rollers, motor, sensor and cartons. Fault mode increases simulated temperature and vibration. This is an educational prototype, not a real industrial control system.")

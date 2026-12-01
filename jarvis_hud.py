import streamlit as st
import psutil
import requests
import time

# ============================================================
# JARVIS STREAMLIT HUD - SECONDARY MONITOR
# ============================================================
# IMPORTANT:
# This HUD does NOT run a second microphone, Whisper model,
# pyttsx3 engine, or Ollama instance.
# All commands go through the main Python backend.
# ============================================================

BACKEND = "http://127.0.0.1:8765"

st.set_page_config(
    page_title="JARVIS HUD",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CUSTOM HUD STYLE
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background: #020711;
        color: #dff7ff;
    }

    h1, h2, h3 {
        color: #62e6ff;
        text-shadow: 0 0 12px #21cfff;
    }

    .stButton > button {
        background: #06202d;
        color: #9ff5ff;
        border: 1px solid #42dfff;
        border-radius: 8px;
        font-weight: 700;
    }

    .stButton > button:hover {
        background: #0a3040;
        border-color: #9ff5ff;
        color: white;
    }

    div[data-testid="stMetricValue"] {
        color: #63e4fa;
        text-shadow: 0 0 10px #21cfff;
    }

    .jarvis-card {
        padding: 16px;
        border: 1px solid #16465a;
        background: #04101ad9;
        border-radius: 10px;
        margin-bottom: 12px;
    }

    .online {
        color: #63e4fa;
        font-weight: 700;
    }

    .offline {
        color: #ff7080;
        font-weight: 700;
    }

    .muted {
        color: #6f9aaa;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ============================================================
# HELPERS
# ============================================================

def get_status():
    response = requests.get(
        f"{BACKEND}/api/status",
        timeout=2,
    )
    response.raise_for_status()
    return response.json()


def send_command(command):
    response = requests.post(
        f"{BACKEND}/api/command",
        json={"command": command},
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


# ============================================================
# SESSION STATE
# ============================================================

if "last_command" not in st.session_state:
    st.session_state.last_command = ""

if "last_reply" not in st.session_state:
    st.session_state.last_reply = ""

if "history" not in st.session_state:
    st.session_state.history = []


# ============================================================
# BACKEND STATUS
# ============================================================

try:
    status = get_status()
    backend_ok = True
except Exception as exc:
    status = {}
    backend_ok = False
    backend_error = str(exc)

# ============================================================
# HEADER
# ============================================================

st.title("J.A.R.V.I.S. — BACKEND HUD")

if backend_ok:
    st.success("Python backend connected")
else:
    st.error(
        "Python backend is not running. Start server.py first."
    )
    st.caption(f"Connection error: {backend_error}")

# ============================================================
# STATUS METRICS
# ============================================================

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Backend",
    "ONLINE" if status.get("online") else "OFFLINE",
)

col2.metric(
    "Voice",
    "ACTIVE" if status.get("voice_running") else "STANDBY",
)

col3.metric(
    "Whisper",
    "READY" if status.get("whisper_ready") else "LOADING",
)

col4.metric(
    "Ollama",
    status.get("model", "unknown"),
)

# ============================================================
# SIDEBAR SYSTEM DIAGNOSTICS
# ============================================================

with st.sidebar:
    st.header("🤖 JARVIS OS")
    st.divider()

    st.subheader("System Diagnostics")

    cpu = psutil.cpu_percent(interval=0.2)
    ram = psutil.virtual_memory()
    battery = psutil.sensors_battery()

    c1, c2 = st.columns(2)

    with c1:
        st.metric("CPU", f"{cpu}%")

    with c2:
        st.metric("RAM", f"{ram.percent}%")

    if battery:
        battery_state = (
            "Plugged"
            if battery.power_plugged
            else "Battery"
        )
        st.metric(
            "Battery",
            f"{battery.percent}%",
            delta=battery_state,
        )
    else:
        st.info("No battery detected")

    st.divider()

    if backend_ok:
        st.markdown(
            '<span class="online">● SYSTEM ONLINE</span>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<span class="offline">● SYSTEM OFFLINE</span>',
            unsafe_allow_html=True,
        )

    st.caption("Main frontend: React HUD")
    st.caption("Secondary monitor: Streamlit HUD")


# ============================================================
# COMMAND PANEL
# ============================================================

st.subheader("Command")

command = st.text_input(
    "Tell JARVIS what to do",
    placeholder="weather in Hyderabad",
    key="command_input",
)

send_clicked = st.button(
    "SEND COMMAND",
    use_container_width=True,
)

if send_clicked:
    clean = command.strip()

    if not clean:
        st.warning("Enter a command first.")
    elif not backend_ok:
        st.error("Start server.py before sending commands.")
    else:
        with st.spinner("JARVIS is processing..."):
            try:
                data = send_command(clean)
                reply = data.get(
                    "reply",
                    "Command completed.",
                )

                st.session_state.last_command = clean
                st.session_state.last_reply = reply
                st.session_state.history.append(
                    {
                        "command": clean,
                        "reply": reply,
                        "time": time.strftime("%H:%M:%S"),
                    }
                )

                st.success(reply)

            except Exception as exc:
                st.error(f"Backend error: {exc}")

# ============================================================
# LAST RESPONSE
# ============================================================

st.subheader("Last Response")

if st.session_state.last_reply:
    st.markdown(
        f"""
        <div class="jarvis-card">
            <b>Command:</b> {st.session_state.last_command}<br><br>
            <b>JARVIS:</b> {st.session_state.last_reply}
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.info("No command has been processed yet.")


# ============================================================
# QUICK COMMANDS
# ============================================================

st.subheader("Quick Commands")

quick_commands = [
    "open youtube",
    "search youtube for Iron Man",
    "open spotify",
    "search spotify for Arijit Singh",
    "open chatgpt",
    "open chrome",
    "search google for latest AI news",
    "weather in Hyderabad",
    "open calculator",
    "open notepad",
]

quick_cols = st.columns(2)

for index, quick_command in enumerate(quick_commands):
    with quick_cols[index % 2]:
        if st.button(
            quick_command,
            key=f"quick_{index}",
            use_container_width=True,
        ):
            if not backend_ok:
                st.error("Backend is offline.")
            else:
                try:
                    data = send_command(quick_command)
                    reply = data.get(
                        "reply",
                        "Command completed.",
                    )

                    st.session_state.last_command = quick_command
                    st.session_state.last_reply = reply
                    st.session_state.history.append(
                        {
                            "command": quick_command,
                            "reply": reply,
                            "time": time.strftime("%H:%M:%S"),
                        }
                    )

                    st.success(reply)
                except Exception as exc:
                    st.error(f"Backend error: {exc}")


# ============================================================
# COMMAND HISTORY
# ============================================================

st.subheader("Command History")

if st.session_state.history:
    for item in reversed(st.session_state.history[-10:]):
        st.markdown(
            f"""
            <div class="jarvis-card">
                <span class="muted">{item["time"]}</span><br>
                <b>You:</b> {item["command"]}<br>
                <b>JARVIS:</b> {item["reply"]}
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    st.caption("No commands yet.")


# ============================================================
# REFRESH
# ============================================================

st.divider()

if st.button("REFRESH STATUS"):
    st.rerun()

st.caption(
    "JARVIS AI SYSTEM | Streamlit secondary monitor | "
    "All commands are routed through server.py → Jarvis_brain.py"
)
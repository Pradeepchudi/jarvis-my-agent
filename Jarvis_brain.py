import json
import os
import re
import subprocess
import shutil
import threading
import time
import traceback
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue
from collections import deque
from urllib.parse import quote_plus

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel

try:
    from openwakeword.model import Model as WakeWordModel
except Exception:
    WakeWordModel = None

# Windows system-volume control (no extra package required)
import ctypes

VOLUME_CONTROL_AVAILABLE = os.name == "nt"

VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_KEYUP = 0x0002

# Screenshots are optional: only enabled if Pillow is installed.
try:
    from PIL import ImageGrab
except Exception:
    ImageGrab = None


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
PROFILE_FILE = BASE_DIR / "jarvis_profile.json"

SAMPLE_RATE = 16000
MAX_RECORD_SECONDS = 6
RECORD_CHUNK_SECONDS = 0.1
SILENCE_CHUNKS_TO_STOP = 6          # 0.6 s after speech ends
QUIET_LEVEL = 0.0015

OLLAMA_HOST = "http://127.0.0.1:11434"
OLLAMA_PREFERRED_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
OLLAMA_MODEL = OLLAMA_PREFERRED_MODEL
OLLAMA_HEALTH_TIMEOUT_SECONDS = 0.5
OLLAMA_REQUEST_TIMEOUT_SECONDS = int(
    os.getenv("OLLAMA_REQUEST_TIMEOUT_SECONDS", "60")
)
OLLAMA_STATUS_TTL_SECONDS = 15
OLLAMA_KEEP_ALIVE = -1              # keep the model loaded between commands
OLLAMA_NUM_PREDICT = 64
OLLAMA_THINK = False                # critical for fast qwen3 voice replies
WHISPER_MODEL_NAME = os.getenv("WHISPER_MODEL", "tiny")
WAKE_WORD_THRESHOLD = 0.35
WAKE_PREBUFFER_SECONDS = 0.8
WHISPER_MODEL_LOAD_TIMEOUT_SECONDS = 60
WEATHER_TIMEOUT_SECONDS = 8

WAKE_PREFIXES = (
    "hey jarvis",
    "hey javis",
    "a jarvis",
    "hey drivers",
    "hey jarvis please",
)

# Phrases that fully stop the voice loop (microphone released, must be
# restarted from the UI) versus phrases that only end the current
# hands-free session (wake word needed again, loop keeps running).
FULL_STOP_PHRASES = {
    "stop listening",
    "stop voice",
    "go to standby",
    "exit",
    "quit",
}
SESSION_END_PHRASES = {
    "sleep",
    "sleep jarvis",
    "exit voice",
}
ALL_STOP_PHRASES = FULL_STOP_PHRASES | SESSION_END_PHRASES

FOLDER_SHORTCUTS = {
    "downloads": "Downloads",
    "documents": "Documents",
    "desktop": "Desktop",
    "pictures": "Pictures",
}
chat_history = [
    {
        "role": "system",
        "content": (
            "You are JARVIS, a personal desktop AI assistant. "
            "Keep spoken answers concise and useful. "
            "Address the user politely. "
            "Never claim an action succeeded unless it actually succeeded."
        ),
    }
]

event_queue = Queue()

_state = {
    "online": True,
    "voice_running": False,
    "model_loading": False,
    "whisper_ready": False,
    "whisper_status": "loading",
    "whisper_error": "",
    "ollama_status": "unknown",
    "ollama_error": "",
    "state": "STANDBY",
    "last_command": "",
    "last_reply": "",
    "user_name": "",
    "wake_word_ready": False,
    "wake_word_status": "loading",
    "wake_word_error": "",
}

_model_state = {}
_wake_model = None
_voice_thread = None
_model_executor = ThreadPoolExecutor(max_workers=1)
_command_lock = threading.Lock()
_ollama_lock = threading.Lock()
_ollama_checked_at = 0.0
_mic_lock_handle = None
_MIC_LOCK_FILE = BASE_DIR / ".jarvis-microphone.lock"

# Continuous voice-session controls
MIC_BLOCK_SECONDS = 0.10
COMMAND_CAPTURE_SECONDS = 5.0
MIC_FLUSH_SECONDS = 0.75



# ============================================================
# LOGGING / EVENTS
# ============================================================

def log(message):
    print(f"[JARVIS] {message}", flush=True)


def emit(event, **data):
    event_queue.put({"event": event, **data})


def _ollama_tags():
    """Return installed Ollama model names, or raise if the server is unavailable."""
    req = urllib.request.Request(
        OLLAMA_HOST + "/api/tags",
        headers={"Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=OLLAMA_HEALTH_TIMEOUT_SECONDS) as response:
        data = json.loads(response.read().decode("utf-8"))
    return [
        str(item.get("name", ""))
        for item in data.get("models", [])
        if item.get("name")
    ]


def _start_ollama_server():
    """Start Ollama locally when it is installed but its server is not running."""
    if os.name != "nt":
        return False

    candidates = [
        shutil.which("ollama"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"),
        r"C:\Program Files\Ollama\ollama.exe",
        r"C:\Program Files (x86)\Ollama\ollama.exe",
    ]
    ollama_exe = next((x for x in candidates if x and os.path.exists(x)), None)
    if not ollama_exe:
        return False

    try:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            [ollama_exe, "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            creationflags=creationflags,
        )
        log("Ollama server was not reachable; started 'ollama serve'.")
        return True
    except Exception as exc:
        log(f"Could not start Ollama server: {exc}")
        return False


def ensure_ollama(force=False):
    """Ensure the local server is reachable and choose an installed fast model."""
    global OLLAMA_MODEL, _ollama_checked_at

    now = time.monotonic()
    if (
        not force
        and _state["ollama_status"] == "online"
        and now - _ollama_checked_at < OLLAMA_STATUS_TTL_SECONDS
    ):
        return True

    with _ollama_lock:
        now = time.monotonic()
        if (
            not force
            and _state["ollama_status"] == "online"
            and now - _ollama_checked_at < OLLAMA_STATUS_TTL_SECONDS
        ):
            return True

        try:
            names = _ollama_tags()
        except Exception:
            _start_ollama_server()
            try:
                names = _ollama_tags()
            except Exception:
                names = []

    if not names:
        _state["ollama_status"] = "error"
        _state["ollama_error"] = (
            "Ollama server is not reachable. Start Ollama Desktop or "
            "run 'ollama serve'."
        )
        return False

    # Prefer the configured model, then the requested Llama model, and finally
    # smaller installed models so a missing local tag does not break commands.
    preferred_order = (
        OLLAMA_PREFERRED_MODEL,
        "llama3.2:latest",
        "llama3.2:3b",
        "llama3.2:1b",
        "qwen3:4b",
        "qwen3:1.7b",
        "qwen2.5:3b",
        "qwen3:8b",
    )
    selected = next((m for m in preferred_order if m in names), None)

    if selected is None:
        # Use the first installed model rather than falsely saying Ollama is
        # disconnected. The user can still change OLLAMA_PREFERRED_MODEL.
        selected = names[0]

    OLLAMA_MODEL = selected
    _state["ollama_status"] = "online"
    _state["ollama_error"] = ""
    _ollama_checked_at = time.monotonic()
    log(f"Ollama connected. Using model: {OLLAMA_MODEL}")
    return True


def check_ollama():
    """Refresh local Ollama status without blocking startup for minutes."""
    return ensure_ollama()


def get_status():
    status = dict(_state)
    status["model"] = OLLAMA_MODEL
    return status


# ============================================================
# PROFILE
# ============================================================

def load_profile():
    if not PROFILE_FILE.exists():
        return

    try:
        data = json.loads(
            PROFILE_FILE.read_text(encoding="utf-8")
        )
        _state["user_name"] = str(
            data.get("name", "")
        ).strip()

    except Exception as exc:
        log(f"Profile read error: {exc}")


def save_profile(name):
    name = name.strip()

    if not name:
        return

    PROFILE_FILE.write_text(
        json.dumps({"name": name}, indent=2),
        encoding="utf-8"
    )

    _state["user_name"] = name


# ============================================================
# TEXT TO SPEECH
# ============================================================

_tts_lock = threading.Lock()
_tts_process = None
_tts_done = threading.Event()

# TTS starts in the finished state so the first command does not block.
_tts_done.set()

def _watch_tts(proc):
    global _tts_process
    try:
        return_code = proc.wait(timeout=30)
        if return_code != 0:
            log(f"TTS process exited with code {return_code}.")
            emit("error", message="Windows speech service could not speak the reply.")
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    finally:
        with _tts_lock:
            if _tts_process is proc:
                _tts_process = None
                _tts_done.set()


def speak_text(message):
    global _tts_process

    message = str(message).strip()
    if not message:
        return

    _state["last_reply"] = message
    _state["state"] = "SPEAKING"
    emit("voice_state", state="SPEAKING", status=get_status())
    emit("speech", text=message)
    log(f"SPEAK: {message}")

    if os.name != "nt":
        _tts_done.set()
        return

    try:
        with _tts_lock:
            old = _tts_process
            if old is not None and old.poll() is None:
                try:
                    old.kill()
                except Exception:
                    pass

            _tts_done.clear()

            ps = (
                "Add-Type -AssemblyName System.Speech; "
                "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                "$s.Rate=0; $s.Volume=100; "
                "$t=[Console]::In.ReadToEnd(); "
                "$s.Speak($t); $s.Dispose()"
            )

            proc = subprocess.Popen(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy", "Bypass",
                    "-Command", ps
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
                creationflags=getattr(
                    subprocess, "CREATE_NO_WINDOW", 0
                )
            )

            proc.stdin.write(message)
            proc.stdin.close()
            _tts_process = proc

            threading.Thread(
                target=_watch_tts,
                args=(proc,),
                daemon=True,
                name="JarvisTTSWatcher"
            ).start()

    except Exception as exc:
        log(f"TTS error: {exc}")
        _tts_done.set()


def wait_for_tts(timeout=10.0, stream=None):
    def _timed_out():
        log("TTS timeout; continuing voice loop.")
        with _tts_lock:
            proc = _tts_process
            if proc is not None and proc.poll() is None:
                try:
                    proc.kill()
                except Exception:
                    pass
        _tts_done.set()

    if stream is None:
        # No microphone stream supplied: just block on the event as before.
        if not _tts_done.wait(timeout):
            _timed_out()
    else:
        # Keep actively reading (and discarding) mic audio while JARVIS is
        # speaking. This prevents the input buffer from overflowing during
        # long replies, and drains out JARVIS's own voice so it can't be
        # picked up as a "command" the instant TTS finishes.
        chunk_size = int(MIC_BLOCK_SECONDS * SAMPLE_RATE)
        deadline = time.time() + timeout
        while not _tts_done.is_set():
            try:
                stream.read(chunk_size)
            except Exception:
                pass
            if time.time() >= deadline:
                _timed_out()
                break

    if _state["voice_running"]:
        _state["state"] = "LISTENING"
        emit("voice_state", state="LISTENING", status=get_status())
    else:
        _state["state"] = "STANDBY"
        emit("voice_state", state="STANDBY", status=get_status())


# ============================================================
# WHISPER
# ============================================================

def load_whisper_model_background():
    try:
        log(
            f"Loading Whisper {WHISPER_MODEL_NAME} "
            "model on CPU..."
        )

        _model_state["model"] = WhisperModel(
            WHISPER_MODEL_NAME,
            device="cpu",
            compute_type="int8"
        )

        _state["whisper_ready"] = True
        _state["model_loading"] = False
        _state["whisper_status"] = "ready"
        _state["whisper_error"] = ""

        emit("status", status=get_status())

        log("Whisper model ready.")

    except Exception as exc:
        _state["model_loading"] = False
        _state["whisper_ready"] = False
        _state["whisper_status"] = "error"
        _state["whisper_error"] = str(exc)
        _model_state["error"] = exc

        log(f"Whisper model failed: {exc}")
        emit("status", status=get_status())


def start_model_loading():
    if "model" in _model_state:
        return

    if _state["model_loading"]:
        return

    _state["model_loading"] = True
    _state["whisper_status"] = "loading"
    _state["whisper_error"] = ""
    emit("status", status=get_status())
    _model_executor.submit(
        load_whisper_model_background
    )


def get_whisper_model(
    timeout_seconds=WHISPER_MODEL_LOAD_TIMEOUT_SECONDS
):
    start_model_loading()

    waited = 0.0

    while (
        "model" not in _model_state
        and "error" not in _model_state
    ):
        if waited >= timeout_seconds:
            raise RuntimeError(
                "Whisper model did not finish loading in time."
            )

        time.sleep(0.1)
        waited += 0.1

    if "error" in _model_state:
        raise _model_state["error"]

    return _model_state["model"]


def transcribe(audio):
    """Fast, reliable Whisper transcription for short voice commands."""
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    if audio.size == 0:
        return ""

    # The voice loop already performs speech/silence detection. Running
    # Whisper's VAD again can incorrectly reject short commands such as
    # "open YouTube", so disable the second VAD pass.
    model = get_whisper_model()

    segments, _ = model.transcribe(
        audio,
        beam_size=1,
        best_of=1,
        language=None,                 # keep multilingual support
        vad_filter=False,
        condition_on_previous_text=False,
        temperature=0.0,
        without_timestamps=True,
    )

    text = " ".join(
        segment.text for segment in segments
    ).strip()

    log(f"[WHISPER] {text}" if text else "[WHISPER] No speech recognized.")
    return text


# ============================================================
# MICROPHONE
# ============================================================

def _read_stream_audio(stream, seconds):
    chunk_size = int(MIC_BLOCK_SECONDS * SAMPLE_RATE)
    total_chunks = max(1, int(seconds / MIC_BLOCK_SECONDS))
    chunks = []

    for _ in range(total_chunks):
        if not _state["voice_running"]:
            break
        data, overflowed = stream.read(chunk_size)
        if overflowed:
            log("Microphone overflow; continuing.")
        chunks.append(np.asarray(data, dtype=np.float32).reshape(-1))

    if not chunks:
        return np.array([], dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32, copy=False)


def _capture_until_silence(stream):
    chunk_size = int(MIC_BLOCK_SECONDS * SAMPLE_RATE)
    max_chunks = int(MAX_RECORD_SECONDS / MIC_BLOCK_SECONDS)
    chunks = []
    speech_started = False
    silence_chunks = 0

    for _ in range(max_chunks):
        if not _state["voice_running"]:
            break
        data, overflowed = stream.read(chunk_size)
        if overflowed:
            log("Microphone overflow; continuing.")
        chunk = np.asarray(data, dtype=np.float32).reshape(-1)
        level = float(np.sqrt(np.mean(np.square(chunk)))) if chunk.size else 0.0

        if not speech_started:
            if level >= QUIET_LEVEL:
                speech_started = True
                chunks.append(chunk)
            continue

        chunks.append(chunk)
        if level < QUIET_LEVEL:
            silence_chunks += 1
        else:
            silence_chunks = 0
        if silence_chunks >= SILENCE_CHUNKS_TO_STOP:
            break

    if not chunks:
        return np.array([], dtype=np.float32), 0.0

    audio = np.concatenate(chunks).astype(np.float32, copy=False)
    level = float(np.sqrt(np.mean(np.square(audio)))) if audio.size else 0.0
    return audio, level


def capture_command_audio(stream=None):
    # If a stream is supplied, reuse it. Otherwise preserve compatibility
    # with manual callers by opening a temporary stream.
    if stream is not None:
        return _capture_until_silence(stream)

    try:
        with sd.InputStream(
            samplerate=SAMPLE_RATE, channels=1, dtype="float32",
            blocksize=int(MIC_BLOCK_SECONDS * SAMPLE_RATE), latency="low"
        ) as local_stream:
            return _capture_until_silence(local_stream)
    except Exception as exc:
        log(f"Microphone capture error: {exc}")
        emit("error", message=f"Microphone capture error: {exc}")
        return np.array([], dtype=np.float32), 0.0


def capture_followup_command(stream=None):
    try:
        if stream is not None:
            audio = _read_stream_audio(stream, COMMAND_CAPTURE_SECONDS)
        else:
            with sd.InputStream(
                samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                blocksize=int(MIC_BLOCK_SECONDS * SAMPLE_RATE), latency="low"
            ) as local_stream:
                audio = _read_stream_audio(local_stream, COMMAND_CAPTURE_SECONDS)

        level = float(np.sqrt(np.mean(np.square(audio)))) if audio.size else 0.0
        log(f"COMMAND AUDIO CAPTURED: level={level:.6f}, seconds={len(audio)/SAMPLE_RATE:.1f}")
        return audio, level
    except Exception as exc:
        log(f"Command microphone error: {exc}")
        emit("error", message=f"Command microphone error: {exc}")
        return np.array([], dtype=np.float32), 0.0


def flush_microphone(stream, seconds=MIC_FLUSH_SECONDS):
    try:
        _read_stream_audio(stream, seconds)
    except Exception as exc:
        log(f"Microphone flush error: {exc}")


# ============================================================
# WAKE WORD
# ============================================================

def normalize_voice_text(text):
    # Keep Unicode letters so Telugu/Hindi/etc. search terms are not destroyed.
    text = re.sub(r"[^\w\s]", " ", str(text).lower(), flags=re.UNICODE)
    return re.sub(r"\s+", " ", text, flags=re.UNICODE).strip()


def _wake_word_match(text):
    txt = normalize_voice_text(text)
    prefixes = "|".join(
        re.escape(prefix)
        for prefix in sorted(set(WAKE_PREFIXES), key=len, reverse=True)
    )
    return re.search(rf"\b(?:{prefixes})\b", txt, flags=re.I)


def strip_wake_word(text):
    txt = normalize_voice_text(text)
    match = _wake_word_match(txt)
    if match:
        return txt[match.end():].strip()
    return txt


def has_wake_word(text):
    return _wake_word_match(text) is not None


# ============================================================
# BROWSER / APP CONTROL
# ============================================================

def open_url_in_browser(url):
    try:
        if os.name == "nt":
            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
            ]
            for chrome in chrome_paths:
                if os.path.exists(chrome):
                    subprocess.Popen([chrome, "--new-window", url])
                    return True
            os.startfile(url)
            return True

        subprocess.Popen(["xdg-open", url])
        return True
    except Exception as exc:
        log(f"Browser open error: {exc}")
        return False


def open_in_chrome(
    url="https://www.google.com"
):
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
        ),
    ]

    for path in chrome_paths:

        if os.path.exists(path):

            try:
                subprocess.Popen(
                    [path, url]
                )
                return True

            except Exception as exc:
                log(
                    f"Chrome launch error: {exc}"
                )

    try:
        subprocess.Popen(
            [
                "cmd",
                "/c",
                "start",
                "",
                "chrome",
                url
            ],
            shell=False
        )

        return True

    except Exception:
        return open_url_in_browser(url)


def extract_query(command, phrases):
    q = command.strip()

    for phrase in phrases:
        q = re.sub(
            r"^"
            + re.escape(phrase)
            + r"\s*(?:for|about)?\s*",
            "",
            q,
            count=1,
            flags=re.I
        )

    return q.strip(
        " ,.!?\"'"
    )


# ============================================================
# YOUTUBE
# ============================================================

def youtube_action(txt):
    if "youtube" not in txt:
        return None

    # Search first so "open YouTube and search Telugu movies" and
    # "open YouTube, search in Telugu movies" do not get reduced to only open.
    search_patterns = (
        r"\b(?:open|launch|start)\s+youtube\b\s*[,;:]?\s*(?:and\s+)?"
        r"search\s+(?:on\s+|in\s+)?(?:for\s+|about\s+)?(.+)$",
        r"\bsearch\s+(?:on\s+|in\s+)?youtube\b(?:\s+(?:for|about))?\s*(.*)$",
        r"\byoutube\s+(?:and\s+)?search\s+(?:on\s+|in\s+)?"
        r"(?:for\s+|about\s+)?(.+)$",
        r"\bsearch\s+(?:for\s+|about\s+)?(.+?)\s+on\s+youtube\b",
    )

    for pattern in search_patterns:
        match = re.search(pattern, txt, flags=re.I)
        if match:
            q = match.group(1).strip(" ,.!?'\"")
            if not q:
                return "Tell me what you want to search on YouTube."
            url = "https://www.youtube.com/results?search_query=" + quote_plus(q)
            ok = open_url_in_browser(url)
            return (
                f"Searching YouTube for {q}, sir."
                if ok else "I could not open YouTube search."
            )

    if re.search(r"\b(?:open|launch|start)\s+youtube\b", txt, flags=re.I):
        ok = open_url_in_browser("https://www.youtube.com")
        return "Opening YouTube, sir." if ok else "I could not open YouTube."

    return None


# ============================================================
# SPOTIFY
# ============================================================

def open_spotify():
    spotify_paths = [
        os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe"),
        r"C:\Program Files\Spotify\Spotify.exe",
        r"C:\Program Files (x86)\Spotify\Spotify.exe",
    ]
    for path in spotify_paths:
        if os.path.exists(path):
            try:
                subprocess.Popen([path])
                return True
            except Exception as exc:
                log(f"Spotify launch error: {exc}")

    if os.name == "nt":
        try:
            os.startfile("spotify:")
            return True
        except Exception as exc:
            log(f"Spotify URI error: {exc}")

    return open_url_in_browser("https://open.spotify.com")


def spotify_action(txt):
    txt = normalize_voice_text(txt)

    search_patterns = (
        r"\b(?:open|launch|start)\s+spotify\b\s*[,;:]?\s*(?:and\s+)?"
        r"search\s+(?:on\s+|in\s+)?(?:for\s+|about\s+)?(.+)$",
        r"\bsearch\s+(?:on\s+|in\s+)?spotify\b(?:\s+(?:for|about))?\s*(.*)$",
        r"\bsearch\s+(?:for|about)\s+(.+?)\s+on\s+spotify\b",
    )

    for pattern in search_patterns:
        match = re.search(pattern, txt, flags=re.I)
        if match:
            q = match.group(1).strip(" ,.!?'\"")
            if not q:
                return "Tell me what you want to search on Spotify."
            url = "https://open.spotify.com/search/" + quote_plus(q)
            log(f"[ROUTER] LOCAL -> SPOTIFY SEARCH: {q}")
            ok = open_url_in_browser(url)
            return (
                f"Searching Spotify for {q}, sir."
                if ok else "I could not open Spotify search."
            )

    if re.search(r"\b(?:open|launch|start)\s+spotify\b", txt, flags=re.I):
        log("[ROUTER] LOCAL -> SPOTIFY OPEN")
        ok = open_spotify()
        return "Opening Spotify, sir." if ok else "I could not open Spotify."

    return None


# ============================================================
# SOCIAL APPLICATIONS
# ============================================================

def social_action(txt):
    services = {
        "instagram": "https://www.instagram.com",
        "facebook": "https://www.facebook.com",
        "twitter": "https://x.com",
        "x": "https://x.com",
    }

    for name, base_url in services.items():
        if not re.search(
            rf"\b(?:open|launch|start)\s+{re.escape(name)}\b",
            txt,
        ):
            continue

        ok = open_url_in_browser(base_url)
        label = "Twitter" if name == "x" else name.title()
        return (
            f"Opening {label}, sir."
            if ok
            else f"I could not open {label}."
        )

    for name, base_url in services.items():
        match = re.search(
            rf"\bsearch\s+(?:on\s+)?{re.escape(name)}\b"
            r"(?:\s+(?:for|about))?\s*(.*)$",
            txt,
        )
        if not match:
            continue

        query = match.group(1).strip(" ,.!?\"'")
        label = "Twitter" if name == "x" else name.title()
        if not query:
            return f"Tell me what you want to search on {label}."

        url = f"{base_url}/search?q={quote_plus(query)}"
        ok = open_url_in_browser(url)
        return (
            f"Searching {label} for {query}, sir."
            if ok
            else f"I could not open {label} search."
        )

    return None


# ============================================================
# CHATGPT
# ============================================================

def chatgpt_action(txt):
    txt = normalize_voice_text(txt)

    search_patterns = (
        r"\b(?:open|launch|start)\s+chat\s*gpt\b\s*[,;:]?\s*(?:and\s+)?"
        r"search\s+(?:in\s+|on\s+|for\s+|about\s+)?(.+)$",
        r"\bsearch\s+(?:in\s+|on\s+)?chat\s*gpt\b(?:\s+(?:for|about))?\s*(.*)$",
    )

    for pattern in search_patterns:
        match = re.search(pattern, txt, flags=re.I)
        if match:
            q = match.group(1).strip(" ,.!?'\"")
            if not q:
                return "Tell me what you want to search in ChatGPT."
            url = "https://chatgpt.com/?q=" + quote_plus(q)
            ok = open_url_in_browser(url)
            return (
                f"Opening ChatGPT with your query: {q}, sir."
                if ok else "I could not open ChatGPT."
            )

    if re.search(r"\b(?:open|launch|start)\s+chat\s*gpt\b", txt, flags=re.I):
        ok = open_url_in_browser("https://chatgpt.com")
        return "Opening ChatGPT, sir." if ok else "I could not open ChatGPT."

    # "ChatGPT, explain ..." should use the local JARVIS brain.
    if re.match(r"^chat\s*gpt\b", txt, flags=re.I):
        question = re.sub(r"^chat\s*gpt\s*", "", txt, flags=re.I).strip(" ,:.")
        if question:
            return ask_ollama(question)
        return "Yes, sir. Ask me a question."

    return None


# ============================================================
# HELP / CAPABILITIES
# ============================================================

def help_action(txt):
    if txt not in (
        "help",
        "what can you do",
        "what can you do for me",
        "what can you help with",
        "what can you help me with",
        "list commands",
        "list your commands",
        "show commands",
        "show me what you can do",
    ):
        return None

    return (
        "I can open Word, Notepad, Calculator, and File Explorer; "
        "open or search YouTube, Spotify, ChatGPT, Google, and social apps; "
        "control system volume and media playback; lock your computer; "
        "open your Downloads, Documents, Desktop, or Pictures folder; "
        "take a screenshot; tell you the time, date, weather, and battery "
        "level; look things up on Wikipedia; and answer general questions, sir."
    )


# ============================================================
# GOOGLE / CHROME
# ============================================================

def google_action(txt):
    txt = normalize_voice_text(txt)

    explicit = re.search(
        r"^(?:please\s+)?(?:search\s+(?:from|in|on)?\s*(?:chrome|google)|google\s+search)"
        r"(?:\s+(?:for|about))?\s*(.*)$", txt, flags=re.I
    )
    if explicit:
        q = explicit.group(1).strip()
        if not q:
            return "Tell me what you want to search on Google."
        return _google_search(q)

    natural_google = re.search(
        r"^(?:please\s+)?google\s+(.+)$", txt, flags=re.I
    )
    if natural_google and natural_google.group(1).strip():
        return _google_search(natural_google.group(1).strip())

    # Natural commands such as: "search Telugu topics", "search for Telugu topics",
    # and "open search Telugu topics" should never fall through to Ollama.
    generic = re.search(
        r"^(?:please\s+)?(?:open\s+)?(?:search|look\s+up|find)"
        r"(?:\s+(?:for|about))?\s+(.+)$", txt, flags=re.I
    )
    if generic and generic.group(1).strip():
        return _google_search(generic.group(1).strip())

    if re.match(r"^(?:open|launch|start)\s+chrome$", txt, flags=re.I):
        ok = open_chrome_blank()
        return "Opening Chrome, sir." if ok else "I could not open Chrome."

    if re.match(r"^(?:open|launch|start)\s+google$", txt, flags=re.I):
        ok = open_url_in_browser("https://www.google.com")
        return "Opening Google, sir." if ok else "I could not open Google."

    return None


def open_chrome_blank():
    """Open a blank/new-tab Chrome window without forcing a Google search."""
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in chrome_paths:
        if os.path.exists(path):
            try:
                subprocess.Popen([path, "--new-window"])
                return True
            except Exception as exc:
                log(f"Chrome launch error: {exc}")

    try:
        subprocess.Popen(["cmd", "/c", "start", "", "chrome"], shell=False)
        return True
    except Exception as exc:
        log(f"Chrome launch fallback error: {exc}")
        return False


def _google_search(q):
    url = "https://www.google.com/search?q=" + quote_plus(q)
    ok = open_in_chrome(url)
    return f"Searching Google for {q}, sir." if ok else "I could not open Google search."

# ============================================================
# WEATHER REPORT
# ============================================================

def weather_report(city):
    city = city.strip()
    auto_location = not city

    encoded_city = quote_plus(city) if city else ""

    url = (
        f"https://wttr.in/{encoded_city}"
        "?format=j1"
    )

    try:
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "JARVIS/1.0"
            }
        )

        with urllib.request.urlopen(
            request,
            timeout=WEATHER_TIMEOUT_SECONDS
        ) as response:

            data = json.loads(
                response.read().decode(
                    "utf-8"
                )
            )

        current = data["current_condition"][0]

        temp = current.get(
            "temp_C",
            "unknown"
        )

        feels = current.get(
            "FeelsLikeC",
            "unknown"
        )

        humidity = current.get(
            "humidity",
            "unknown"
        )

        wind = current.get(
            "windspeedKmph",
            "unknown"
        )

        description = (
            current.get(
                "weatherDesc",
                [{"value": "unknown"}]
            )[0]["value"]
        )

        precip = current.get("precipMM", "0")
        try:
            precip_value = float(precip)
        except (TypeError, ValueError):
            precip_value = 0.0
        rain_note = (
            f"{precip} millimeters of precipitation"
            if precip_value > 0
            else "no rain expected right now"
        )

        if auto_location:
            try:
                location_label = data["nearest_area"][0]["areaName"][0]["value"]
            except Exception:
                location_label = "your location"
        else:
            location_label = city

        return (
            f"Weather in {location_label}: "
            f"{description}, "
            f"{temp} degrees Celsius, "
            f"feels like {feels}, "
            f"{rain_note}, "
            f"humidity {humidity} percent, "
            f"wind {wind} kilometers per hour."
        )

    except Exception as exc:

        log(
            f"Weather error: {exc}"
        )

        where = city if city else "your location"
        return (
            f"I could not get the weather "
            f"for {where}, sir."
        )


def weather_action(txt):
    txt = normalize_voice_text(txt)

    # Weather/rain intent must be recognized even when the keyword is
    # embedded in a question such as "is it raining".
    weather_intent = (
        re.search(r"\bweather\b", txt, re.I)
        or re.search(r"\btemperature\b", txt, re.I)
        or re.search(r"\bforecast\b", txt, re.I)
        or re.search(r"\bprecipitation\b", txt, re.I)
        or re.search(r"\brain(?:ing|s|ed)?\b", txt, re.I)
    )
    if not weather_intent:
        return None

    # Extract an explicit city only when the user actually says
    # "weather in/at/for CITY". Otherwise use IP-based current location.
    city = ""
    match = re.search(
        r"\b(?:weather|temperature|forecast|rain(?:ing)?|precipitation)"
        r"\s+(?:in|at|for|of)\s+(.+)$",
        txt,
        flags=re.I,
    )
    if match:
        city = match.group(1).strip(" ,.!?")

    if not city:
        match = re.search(
            r"\b(?:in|at|for)\s+([a-z][a-z .'-]+)$",
            txt,
            flags=re.I,
        )
        if match and not re.search(
            r"\b(?:right now|now|today|currently|is it|will it)\b",
            match.group(1),
            flags=re.I,
        ):
            city = match.group(1).strip(" ,.!?")

    return weather_report(city)


# ============================================================
# WIKIPEDIA
# ============================================================

def wikipedia_action(txt):
    # Only trigger on an explicit "wikipedia" mention so this never hijacks
    # generic "what is/who is" questions that are better answered by Ollama.
    match = re.search(
        r"^(?:search\s+)?wikipedia\s+(?:for\s+|about\s+)?(.+)$", txt, flags=re.I
    )
    if not match:
        match = re.search(
            r"^(?:look\s+up|lookup)\s+(.+?)\s+on\s+wikipedia$", txt, flags=re.I
        )
    if not match:
        return None

    query = match.group(1).strip(" ,.!?\"'")
    if not query:
        return "Tell me what you want to look up on Wikipedia, sir."

    try:
        url = (
            "https://en.wikipedia.org/api/rest_v1/page/summary/"
            + quote_plus(query.replace(" ", "_"))
        )
        request = urllib.request.Request(url, headers={"User-Agent": "JARVIS/1.0"})
        with urllib.request.urlopen(request, timeout=WEATHER_TIMEOUT_SECONDS) as response:
            data = json.loads(response.read().decode("utf-8"))
        extract = str(data.get("extract", "")).strip()
        if extract:
            return extract
        return f"I could not find a Wikipedia summary for {query}, sir."
    except Exception as exc:
        log(f"Wikipedia lookup error: {exc}")
        return f"I could not reach Wikipedia for {query}, sir."


# ============================================================
# SYSTEM VOLUME
# ============================================================

def _press_volume_key(vk, presses=5):
    if not VOLUME_CONTROL_AVAILABLE:
        return False
    try:
        for _ in range(presses):
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
            time.sleep(0.03)
        return True
    except Exception as exc:
        log(f"Volume key error: {exc}")
        return False


def volume_action(txt):
    if any(x in txt for x in (
        "volume up",
        "increase volume",
        "turn up volume",
        "volume increase",
        "make it louder",
        "louder",
        "increase the volume",
        "turn the volume up",
        "raise volume",
        "raise the volume",
        "increase sound",
        "turn sound up",
        "make volume louder"
    )):
        return (
            "Volume increased, sir."
            if _press_volume_key(VK_VOLUME_UP)
            else "I could not increase the volume, sir."
        )

    if any(x in txt for x in (
        "volume down",
        "decrease volume",
        "turn down volume",
        "volume decrease",
        "make it quieter",
        "quieter",
        "decrease the volume",
        "turn the volume down",
        "lower volume",
        "lower the volume",
        "decrease sound",
        "turn sound down",
        "make volume quieter"
    )):
        return (
            "Volume decreased, sir."
            if _press_volume_key(VK_VOLUME_DOWN)
            else "I could not decrease the volume, sir."
        )

    if "mute" in txt and "unmute" not in txt:
        return (
            "Muted, sir."
            if _press_volume_key(VK_VOLUME_MUTE, 1)
            else "I could not mute the volume, sir."
        )

    if "unmute" in txt:
        return (
            "Unmuted, sir."
            if _press_volume_key(VK_VOLUME_MUTE, 1)
            else "I could not unmute the volume, sir."
        )

    return None


def media_action(txt):
    if any(x in txt for x in (
        "play music", "resume music", "play the music",
        "play song", "resume song", "play the song",
    )):
        return (
            "Playing, sir."
            if _press_volume_key(VK_MEDIA_PLAY_PAUSE, 1)
            else "I could not control media playback, sir."
        )

    if any(x in txt for x in (
        "pause music", "pause song", "pause the music", "pause the song",
    )):
        return (
            "Paused, sir."
            if _press_volume_key(VK_MEDIA_PLAY_PAUSE, 1)
            else "I could not control media playback, sir."
        )

    if any(x in txt for x in (
        "next song", "next track", "skip song", "skip track", "skip this song",
    )):
        return (
            "Skipping, sir."
            if _press_volume_key(VK_MEDIA_NEXT_TRACK, 1)
            else "I could not skip the track, sir."
        )

    if any(x in txt for x in (
        "previous song", "previous track", "last song", "go back a track",
        "play the previous song",
    )):
        return (
            "Going back, sir."
            if _press_volume_key(VK_MEDIA_PREV_TRACK, 1)
            else "I could not go back a track, sir."
        )

    if any(x in txt for x in (
        "stop music", "stop the music", "stop song", "stop playback",
    )):
        return (
            "Stopped, sir."
            if _press_volume_key(VK_MEDIA_STOP, 1)
            else "I could not stop playback, sir."
        )

    return None


# ============================================================
# LOCK COMPUTER
# ============================================================

def lock_computer_action(txt):
    if not any(phrase in txt for phrase in (
        "lock computer", "lock my computer", "lock the computer",
        "lock my pc", "lock the pc", "lock screen", "lock the screen",
        "lock my screen",
    )):
        return None

    if os.name != "nt":
        return "Locking the screen is only supported on Windows right now, sir."

    try:
        ctypes.windll.user32.LockWorkStation()
        return "Locking your computer, sir."
    except Exception as exc:
        log(f"Lock computer error: {exc}")
        return "I could not lock the computer, sir."


# ============================================================
# FOLDER SHORTCUTS
# ============================================================

def folder_action(txt):
    match = re.search(
        r"\bopen\s+(?:my\s+)?(downloads|documents|desktop|pictures)\s+folder\b",
        txt,
        flags=re.I,
    )
    if not match:
        match = re.search(
            r"\bopen\s+(?:my\s+)?(downloads|documents|desktop|pictures)$",
            txt,
            flags=re.I,
        )
    if not match:
        return None

    key = match.group(1).lower()
    folder_name = FOLDER_SHORTCUTS[key]
    path = str(Path.home() / folder_name)

    try:
        if os.name == "nt":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path])
        return f"Opening your {folder_name} folder, sir."
    except Exception as exc:
        log(f"Folder open error: {exc}")
        return f"I could not open your {folder_name} folder, sir."


# ============================================================
# SCREENSHOT
# ============================================================

def screenshot_action(txt):
    if not any(phrase in txt for phrase in (
        "take a screenshot", "take screenshot", "capture the screen",
        "capture my screen", "screenshot", "grab a screenshot",
    )):
        return None

    if ImageGrab is None:
        return (
            "Screenshots need the Pillow package installed, sir. "
            "Run: pip install Pillow"
        )

    try:
        image = ImageGrab.grab()
        folder = Path.home() / "Pictures" / "Jarvis Screenshots"
        folder.mkdir(parents=True, exist_ok=True)
        filename = folder / time.strftime("screenshot_%Y-%m-%d_%H-%M-%S.png")
        image.save(filename)
        return f"Screenshot saved to your Pictures folder, sir."
    except Exception as exc:
        log(f"Screenshot error: {exc}")
        return "I could not take a screenshot, sir."


# ============================================================
# BATTERY STATUS
# ============================================================

class _SystemPowerStatus(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("Reserved1", ctypes.c_byte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def get_battery_status():
    if os.name != "nt":
        return None
    try:
        status = _SystemPowerStatus()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.pointer(status)):
            return None
        percent = status.BatteryLifePercent
        # 255 means "unknown" per the Win32 API; treat as no battery reading.
        if percent < 0 or percent > 100:
            return None
        charging = status.ACLineStatus == 1
        return percent, charging
    except Exception as exc:
        log(f"Battery status error: {exc}")
        return None


def battery_action(txt):
    if not any(phrase in txt for phrase in (
        "battery", "battery status", "battery level", "battery percentage",
        "how much battery", "how much charge", "how is my battery",
    )):
        return None

    result = get_battery_status()
    if result is None:
        return "I could not read the battery status on this system, sir."

    percent, charging = result
    state = "and charging" if charging else "and not charging"
    return f"Battery is at {percent} percent {state}, sir."


# SYSTEM APPS
# ============================================================

def app_action(txt):
    volume_reply = volume_action(txt)
    if volume_reply:
        return volume_reply

    media_reply = media_action(txt)
    if media_reply:
        return media_reply

    lock_reply = lock_computer_action(txt)
    if lock_reply:
        return lock_reply

    folder_reply = folder_action(txt)
    if folder_reply:
        return folder_reply

    screenshot_reply = screenshot_action(txt)
    if screenshot_reply:
        return screenshot_reply

    if any(phrase in txt for phrase in (
        "open word",
        "launch word",
        "start word",
        "open microsoft word",
        "launch microsoft word",
        "start microsoft word",
    )):
        try:
            try:
                subprocess.Popen("winword.exe")
            except OSError:
                if os.name != "nt":
                    raise
                os.startfile("winword:")
            return "Opening Word, sir."
        except Exception as exc:
            log(f"Word launch error: {exc}")
            return "I could not open Word, sir."

    if any(phrase in txt for phrase in (
        "open notepad",
        "launch notepad",
        "start notepad",
    )):
        try:
            subprocess.Popen("notepad.exe")
            return "Opening Notepad, sir."
        except Exception:
            return "I could not open Notepad, sir."

    if any(phrase in txt for phrase in (
        "open calculator",
        "open calc",
        "launch calculator",
        "start calculator",
    )):
        try:
            subprocess.Popen("calc.exe")
            return "Opening Calculator, sir."
        except Exception:
            return "I could not open Calculator, sir."

    if any(phrase in txt for phrase in (
        "open file explorer",
        "open explorer",
        "launch file explorer",
        "start file explorer",
    )):
        try:
            subprocess.Popen("explorer.exe")
            return "Opening File Explorer, sir."
        except Exception:
            return "I could not open File Explorer, sir."

    return None


# ============================================================
# OLLAMA
# ============================================================

def ask_ollama(user_text):
    """Run one bounded local Ollama request without blocking command routing."""
    global chat_history

    user_text = str(user_text).strip()
    if not user_text:
        return "Please tell me what you need, sir."

    if not ensure_ollama():
        return (
            "Ollama is not running. I tried to start the local server, "
            "but it is still unavailable."
        )

    chat_history.append({"role": "user", "content": user_text})
    if len(chat_history) > 9:
        chat_history = [chat_history[0]] + chat_history[-8:]

    payload = {
        "model": OLLAMA_MODEL,
        "messages": chat_history,
        "stream": False,
        "think": OLLAMA_THINK,
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": {
            "temperature": 0.2,
            "num_predict": OLLAMA_NUM_PREDICT,
        },
    }

    try:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            OLLAMA_HOST + "/api/chat/completions",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(
            req, timeout=OLLAMA_REQUEST_TIMEOUT_SECONDS
        ) as response:
            data = json.loads(response.read().decode("utf-8"))

        reply = str(data.get("message", {}).get("content", "")).strip()
        if reply:
            _state["ollama_status"] = "online"
            _state["ollama_error"] = ""
            chat_history.append({"role": "assistant", "content": reply})
            log("OLLAMA: fast HTTP response received")
            return reply

        raise RuntimeError("Ollama returned an empty response.")

    except Exception as exc:
        log(f"Ollama request failed: {exc}")
        _state["ollama_error"] = str(exc)

    _state["ollama_status"] = "error"
    return (
        f"Ollama did not answer within {OLLAMA_REQUEST_TIMEOUT_SECONDS} seconds. "
        f"Model: {OLLAMA_MODEL}. Make sure Ollama is running and the model is "
        "installed with: ollama pull llama3.2:latest"
    )


# ============================================================
# COMMAND PROCESSOR
# ============================================================

def _process_command(
    command,
    speak=True
):
    raw = str(command).strip()
    _state["last_command"] = raw
    emit(
        "command",
        text=raw
    )

    txt = strip_wake_word(raw)

    if not txt:
        reply = "Yes, sir. I am listening."

        if speak:
            speak_text(reply)

        _state["state"] = "STANDBY"
        return reply

    if txt in FULL_STOP_PHRASES:
        stop_voice_loop()
        reply = "Voice listening stopped, sir."
        if speak:
            speak_text(reply)
        return reply

    if txt in SESSION_END_PHRASES:
        reply = "Going to sleep, sir. Say 'Hey Jarvis' when you need me."
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # REPEAT LAST REPLY
    # --------------------------------------------------------

    if txt in (
        "repeat that",
        "repeat",
        "say that again",
        "say again",
        "what did you say",
    ):
        reply = _state["last_reply"] or "I have not said anything yet, sir."
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # HELP / CAPABILITIES
    # --------------------------------------------------------

    reply = help_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # NAME / PROFILE
    # --------------------------------------------------------

    if txt.startswith("my name is "):

        name = txt[
            len("my name is "):
        ].strip().title()

        save_profile(name)

        reply = (
            f"Understood, {name}. "
            "I will remember your name "
            "on this computer."
        )

        if speak:
            speak_text(reply)

        _state["state"] = "STANDBY"
        return reply

    if txt == "what is my name":

        if _state["user_name"]:
            reply = (
                f"Your name is "
                f"{_state['user_name']}."
            )
        else:
            reply = (
                "I do not know your name yet. "
                "Say: my name is, followed by your name."
            )

        if speak:
            speak_text(reply)

        return reply

    # --------------------------------------------------------
    # WEATHER
    # --------------------------------------------------------

    reply = weather_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # YOUTUBE
    # --------------------------------------------------------

    reply = youtube_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # SPOTIFY
    # --------------------------------------------------------

    reply = spotify_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # CHATGPT
    # --------------------------------------------------------

    reply = chatgpt_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # WIKIPEDIA
    # --------------------------------------------------------
    # Placed before Google so "look up X on wikipedia" isn't swallowed by
    # Google's generic "look up ..." search pattern first.

    reply = wikipedia_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # SOCIAL APPLICATIONS
    # --------------------------------------------------------

    reply = social_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # GOOGLE / CHROME
    # --------------------------------------------------------

    reply = google_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # SYSTEM APPS
    # --------------------------------------------------------

    reply = app_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # Generic search is deterministic and must never invoke Ollama.
    reply = google_action(txt)
    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # BATTERY
    # --------------------------------------------------------

    reply = battery_action(txt)

    if reply:
        if speak:
            speak_text(reply)
        return reply

    # --------------------------------------------------------
    # TIME / DATE
    # --------------------------------------------------------

    if txt == "time" or "what time" in txt:

        reply = time.strftime(
            "It is %I:%M %p, sir."
        ).lstrip("0")

        if speak:
            speak_text(reply)

        return reply

    if (
        txt == "date"
        or "what date" in txt
        or "today's date" in txt
        or "today s date" in txt
        or "what date is it" in txt
    ):

        reply = time.strftime(
            "Today is %A, %B %d, %Y, sir."
        )

        if speak:
            speak_text(reply)

        return reply

    # --------------------------------------------------------
    # OLLAMA AI
    # --------------------------------------------------------

    log("Thinking...")

    reply = ask_ollama(
        txt
    )

    if speak:
        speak_text(reply)

    return reply


def process_command(command, speak=True):
    with _command_lock:
        _state["state"] = "THINKING"
        emit("voice_state", state="THINKING", status=get_status())
        try:
            return _process_command(command, speak=speak)
        finally:
            if _state["voice_running"]:
                _state["state"] = (
                    "LISTENING"
                    if _tts_done.is_set()
                    else "SPEAKING"
                )
            else:
                _state["state"] = "STANDBY"
            emit("voice_state", state=_state["state"], status=get_status())


# ============================================================
# FAST WAKE-WORD DETECTION
# ============================================================

def load_wake_word_model():
    global _wake_model
    if WakeWordModel is None:
        _state["wake_word_status"] = "unavailable"
        _state["wake_word_error"] = "openwakeword is not installed"
        return None
    try:
        _wake_model = WakeWordModel(wakeword_models=["hey_jarvis_v0.1"])
        _state["wake_word_ready"] = True
        _state["wake_word_status"] = "ready"
        _state["wake_word_error"] = ""
        log("Wake-word model ready.")
        return _wake_model
    except Exception as exc:
        _state["wake_word_ready"] = False
        _state["wake_word_status"] = "error"
        _state["wake_word_error"] = str(exc)
        log(f"Wake-word model unavailable; using Whisper fallback: {exc}")
        return None


def _wake_detected(model, chunk):
    if model is None:
        return False
    try:
        # OpenWakeWord models are trained against mono 16-bit PCM. Passing
        # sounddevice's float samples directly can keep scores below threshold.
        samples = np.asarray(chunk, dtype=np.float32).reshape(-1)
        samples = np.clip(samples, -1.0, 1.0)
        pcm16 = (samples * 32767.0).astype(np.int16, copy=False)
        predictions = model.predict(pcm16)
        return any(float(score) >= WAKE_WORD_THRESHOLD for score in predictions.values())
    except Exception as exc:
        log(f"Wake detector error: {exc}")
        return False


def _acquire_microphone_lock():
    """Allow only one JARVIS process to own the microphone at a time."""
    global _mic_lock_handle
    if _mic_lock_handle is not None:
        return True
    if os.name != "nt":
        return True

    handle = None
    try:
        import msvcrt

        handle = open(_MIC_LOCK_FILE, "a+")
        handle.seek(0)
        handle.write("1")
        handle.flush()
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        _mic_lock_handle = handle
        return True
    except (OSError, IOError) as exc:
        log(f"Microphone is already owned by another JARVIS process: {exc}")
        if handle is not None:
            handle.close()
        return False


def _release_microphone_lock():
    global _mic_lock_handle
    handle = _mic_lock_handle
    _mic_lock_handle = None
    if handle is None or os.name != "nt":
        return
    try:
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    except (OSError, IOError):
        pass
    finally:
        handle.close()


# ============================================================
# VOICE LOOP
# ============================================================

def voice_loop():
    log("Voice loop started. Say 'Hey Jarvis'.")
    session_active = False
    wake_model = load_wake_word_model()

    while _state["voice_running"]:
        try:
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=int(MIC_BLOCK_SECONDS * SAMPLE_RATE),
                latency="low",
            ) as stream:
                log("Persistent microphone stream opened.")
                prebuffer = deque(maxlen=max(1, int(WAKE_PREBUFFER_SECONDS / MIC_BLOCK_SECONDS)))

                while _state["voice_running"]:
                    try:
                        _state["state"] = "LISTENING"
                        emit("voice_state", state="LISTENING", status=get_status())

                        # Fast path: openWakeWord checks tiny audio chunks and does not
                        # invoke Whisper on ambient speech. This removes the large
                        # standby latency of repeatedly transcribing noise.
                        if wake_model is not None and not session_active:
                            data, overflowed = stream.read(int(MIC_BLOCK_SECONDS * SAMPLE_RATE))
                            chunk = np.asarray(data, dtype=np.float32).reshape(-1)
                            prebuffer.append(chunk.copy())
                            if overflowed:
                                log("Microphone overflow; continuing.")
                            if not _wake_detected(wake_model, chunk):
                                continue
                            log("WAKE WORD DETECTED")
                            session_active = True
                            _state["state"] = "LISTENING"
                            emit("voice_state", state="LISTENING", status=get_status())

                            # Keep a short prebuffer so commands spoken immediately
                            # after "Hey Jarvis" are not clipped.
                            command_audio, level = capture_command_audio(stream)
                            if command_audio.size and prebuffer:
                                command_audio = np.concatenate([*prebuffer, command_audio])
                        else:
                            audio, level = capture_command_audio(stream)
                            if level <= QUIET_LEVEL:
                                continue
                            text = normalize_voice_text(transcribe(audio))
                            if not text:
                                continue
                            log(f"HEARD: {text}")
                            if not session_active and not has_wake_word(text):
                                continue
                            session_active = True
                            command_audio = audio
                            if not has_wake_word(text):
                                command = text
                            else:
                                command = strip_wake_word(text)

                            if not command:
                                flush_microphone(stream, 0.15)
                                continue
                            process_command(command, speak=True)
                            wait_for_tts(8.0, stream=stream)
                            if normalize_voice_text(command) in ALL_STOP_PHRASES:
                                session_active = False
                            continue

                        if not _state["voice_running"]:
                            break
                        if level <= QUIET_LEVEL:
                            session_active = False
                            continue

                        _state["state"] = "PROCESSING"
                        emit("voice_state", state="PROCESSING", status=get_status())
                        command = normalize_voice_text(transcribe(command_audio))
                        command = strip_wake_word(command)
                        if not command:
                            speak_text("I didn't catch that, sir.")
                            wait_for_tts(5.0, stream=stream)
                            session_active = False
                            continue

                        log(f"COMMAND: {command}")
                        process_command(command, speak=True)
                        wait_for_tts(8.0, stream=stream)

                        if normalize_voice_text(command) in ALL_STOP_PHRASES:
                            session_active = False
                            prebuffer.clear()
                            flush_microphone(stream, 0.3)
                        else:
                            # One wake word activates a short hands-free session.
                            session_active = True
                            prebuffer.clear()
                            flush_microphone(stream, 0.25)

                    except Exception as exc:
                        log(f"VOICE ITERATION ERROR: {exc}")
                        log(traceback.format_exc())
                        emit("error", message=str(exc))
                        if _state["voice_running"]:
                            _state["state"] = "LISTENING"
                            emit("voice_state", state="LISTENING", status=get_status())
                        time.sleep(0.2)

        except Exception as exc:
            log(f"VOICE ENGINE ERROR: {exc}")
            log(traceback.format_exc())
            emit("error", message=str(exc))
            if _state["voice_running"]:
                time.sleep(1.0)

    _state["state"] = "STANDBY"
    emit("voice_state", state="STANDBY", status=get_status())
    _release_microphone_lock()
    log("Voice loop stopped.")


def start_voice_loop():
    global _voice_thread

    if _state["voice_running"]:
        if _voice_thread is not None and _voice_thread.is_alive():
            return True
        log("Voice thread was not running; restarting it.")

    if not _acquire_microphone_lock():
        _state["voice_running"] = False
        _state["state"] = "ERROR"
        emit("error", message="Another JARVIS process already owns the microphone.")
        emit("voice_state", state="ERROR", status=get_status())
        return False

    # Load Whisper completely BEFORE opening the microphone loop.
    # This prevents JARVIS from saying/listing "Waiting for model" after
    # the user has already spoken a command.
    _state["state"] = "PROCESSING"
    emit("voice_state", state="PROCESSING", status=get_status())
    start_model_loading()

    try:
        get_whisper_model(timeout_seconds=WHISPER_MODEL_LOAD_TIMEOUT_SECONDS)
    except Exception as exc:
        _state["voice_running"] = False
        _state["state"] = "ERROR"
        _state["whisper_status"] = "error"
        _state["whisper_error"] = str(exc)
        emit("error", message=f"Whisper startup failed: {exc}")
        emit("voice_state", state="ERROR", status=get_status())
        _release_microphone_lock()
        log(f"Whisper startup failed: {exc}")
        return False

    _state["voice_running"] = True
    _state["state"] = "LISTENING"
    emit("voice_state", state="LISTENING", status=get_status())
    log("Whisper is ready. Starting voice loop.")

    _voice_thread = threading.Thread(
        target=voice_loop,
        name="JarvisVoice",
        daemon=True
    )

    _voice_thread.start()

    emit(
        "status",
        status=get_status()
    )

    return True


def stop_voice_loop():
    _state["voice_running"] = False
    _state["state"] = "STANDBY"
    if _voice_thread is None or not _voice_thread.is_alive():
        _release_microphone_lock()

    emit(
        "status",
        status=get_status()
    )


# ============================================================
# STARTUP
# ============================================================

load_profile()
# Do not block import/startup on Ollama. It is only required for AI questions.
threading.Thread(target=check_ollama, name="OllamaStatus", daemon=True).start()

log("JARVIS AI BRAIN")
log("=" * 50)
log(f"Ollama model: {OLLAMA_MODEL}")
log(f"Ollama status: {_state['ollama_status']}")
if _state["ollama_error"]:
    log(f"Ollama detail: {_state['ollama_error']}")
log("YouTube: enabled")
log("Spotify: enabled")
log("ChatGPT: enabled")
log("Weather report: enabled")
log("Google/Chrome: enabled")
log("Calculator: enabled")
log("Notepad: enabled")
log("System volume controls: enabled")
log("Media playback controls: enabled" if VOLUME_CONTROL_AVAILABLE else "Media playback controls: disabled (Windows only)")
log("Lock computer: enabled" if os.name == "nt" else "Lock computer: disabled (Windows only)")
log("Battery status: enabled" if os.name == "nt" else "Battery status: disabled (Windows only)")
log("Folder shortcuts: enabled")
log("Screenshots: enabled" if ImageGrab is not None else "Screenshots: disabled (pip install Pillow)")
log("Wikipedia lookup: enabled")
log("Say 'Hey Jarvis' to activate.")
log("=" * 50)

# Start the voice assistant when this file is run directly.
if __name__ == "__main__":

    try:
        start_voice_loop()

        while _state["voice_running"]:
            time.sleep(1)

    except KeyboardInterrupt:

        log("Shutting down Jarvis...")

        stop_voice_loop()

    except Exception as exc:

        log(
           f"Fatal error: {exc}"
        )

        stop_voice_loop()
        
 
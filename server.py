import json
import os
import queue
import threading
import traceback

from flask import Flask, Response, jsonify, request
from flask_cors import CORS


# ============================================================
# JARVIS BRAIN IMPORT
# ============================================================

jarvis = None
_import_error = None

try:
    import Jarvis_brain as jarvis

    print("[JARVIS] Jarvis_brain loaded successfully.", flush=True)

except Exception:
    _import_error = traceback.format_exc()

    print("[JARVIS] FATAL: Jarvis_brain failed to import.", flush=True)
    print(_import_error, flush=True)


# ============================================================
# FLASK APP
# ============================================================

app = Flask(__name__)

# Allow React/Vite frontend to communicate with Flask
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": "*"
        }
    }
)


# ============================================================
# HEALTH
# ============================================================

@app.get("/api/health")
def health():

    if jarvis is None:
        return jsonify({
            "ok": False,
            "backend": "offline",
            "import_error": _import_error
        }), 503

    return jsonify({
        "ok": True,
        "backend": "online"
    })


# ============================================================
# STATUS
# ============================================================

@app.get("/api/status")
def status():

    if jarvis is None:
        return jsonify({
            "online": False,
            "voice_running": False,
            "whisper_ready": False,
            "model_loading": False,
            "import_error": _import_error
        }), 503

    try:
        result = jarvis.get_status()

        # Make sure the frontend always receives a dictionary
        if not isinstance(result, dict):
            result = {
                "online": True,
                "voice_running": False,
                "whisper_ready": False
            }

        return jsonify(result)

    except Exception as exc:

        print(
            f"[JARVIS] Status error: {exc}",
            flush=True
        )

        return jsonify({
            "online": False,
            "error": str(exc)
        }), 500


# ============================================================
# COMMAND
# ============================================================

@app.post("/api/command")
def command():

    if jarvis is None:
        return jsonify({
            "ok": False,
            "error": "Jarvis_brain failed to load",
            "details": _import_error
        }), 503

    data = request.get_json(
        silent=True
    ) or {}

    text = str(
        data.get("command", "")
    ).strip()

    if not text:
        return jsonify({
            "ok": False,
            "error": "command is required"
        }), 400

    print(
        f"[JARVIS] API COMMAND: {text}",
        flush=True
    )

    try:

        reply = jarvis.process_command(
            text,
            speak=True
        )

        print(
            f"[JARVIS] REPLY: {reply}",
            flush=True
        )

        return jsonify({
            "ok": True,
            "reply": reply
        })

    except Exception as exc:

        print(
            "[JARVIS] API COMMAND ERROR:",
            flush=True
        )

        print(
            traceback.format_exc(),
            flush=True
        )

        return jsonify({
            "ok": False,
            "error": str(exc)
        }), 500


# ============================================================
# START VOICE
# ============================================================

@app.post("/api/voice/start")
def voice_start():

    if jarvis is None:
        return jsonify({
            "ok": False,
            "error": "Jarvis_brain failed to load",
            "details": _import_error
        }), 503

    try:

        started = jarvis.start_voice_loop()

        print(
            f"[JARVIS] Voice start requested: {started}",
            flush=True
        )

        return jsonify({
            "ok": True,
            "started": started,
            "status": jarvis.get_status()
        })

    except Exception as exc:

        print(
            "[JARVIS] VOICE START ERROR:",
            flush=True
        )

        print(
            traceback.format_exc(),
            flush=True
        )

        return jsonify({
            "ok": False,
            "error": str(exc)
        }), 500


# ============================================================
# STOP VOICE
# ============================================================

@app.post("/api/voice/stop")
def voice_stop():

    if jarvis is None:
        return jsonify({
            "ok": False,
            "error": "Jarvis_brain failed to load",
            "details": _import_error
        }), 503

    try:

        jarvis.stop_voice_loop()

        print(
            "[JARVIS] Voice loop stopped.",
            flush=True
        )

        return jsonify({
            "ok": True,
            "status": jarvis.get_status()
        })

    except Exception as exc:

        print(
            "[JARVIS] VOICE STOP ERROR:",
            flush=True
        )

        print(
            traceback.format_exc(),
            flush=True
        )

        return jsonify({
            "ok": False,
            "error": str(exc)
        }), 500


# ============================================================
# SERVER-SENT EVENTS
# ============================================================

@app.get("/api/events")
def events():

    if jarvis is None:
        return jsonify({
            "ok": False,
            "error": "Jarvis_brain failed to load",
            "details": _import_error
        }), 503

    def stream():

        while True:

            try:

                item = jarvis.event_queue.get(
                    timeout=20
                )

                yield (
                    "data: "
                    + json.dumps(item)
                    + "\n\n"
                )

            except queue.Empty:

                # Keep browser connection alive
                yield ": keep-alive\n\n"

            except GeneratorExit:

                break

            except Exception as exc:

                print(
                    f"[JARVIS] Event stream error: {exc}",
                    flush=True
                )

                break

    return Response(
        stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# ============================================================
# START BACKEND
# ============================================================

if __name__ == "__main__":

    print()
    print("=" * 60)
    print("              J.A.R.V.I.S BACKEND")
    print("=" * 60)

    if jarvis is None:

        print(
            "[JARVIS] Backend cannot start because "
            "Jarvis_brain.py failed.",
            flush=True
        )

        print(
            _import_error,
            flush=True
        )

        raise SystemExit(1)

    def initialize_jarvis():
        try:
            # Load Whisper independently of microphone capture so its real state
            # is visible immediately and voice start does not block on the model.
            jarvis.start_model_loading()
            if os.getenv("JARVIS_AUTOSTART_VOICE", "").lower() in {"1", "true", "yes"}:
                jarvis.start_voice_loop()
        except Exception:
            print("[JARVIS] Startup error:", flush=True)
            print(traceback.format_exc(), flush=True)

    # --------------------------------------------------------
    # SERVER CONFIG
    # --------------------------------------------------------

    # 0.0.0.0 allows localhost AND LAN access.
    host = os.getenv(
        "BACKEND_HOST",
        "0.0.0.0"
    )

    port = int(
        os.getenv(
            "BACKEND_PORT",
            "8765"
        )
    )

    print()
    print(
        f"[JARVIS] Backend: http://127.0.0.1:{port}",
        flush=True
    )

    print(
        f"[JARVIS] LAN: http://<YOUR-PC-IP>:{port}",
        flush=True
    )

    print(
        "[JARVIS] API ready.",
        flush=True
    )

    print("=" * 60)
    print()

    # Make health/status available immediately; model and microphone startup can be slow.
    threading.Thread(target=initialize_jarvis, name="JarvisStartup", daemon=True).start()
    app.run(
        host=host,
        port=port,
        threaded=True,
        debug=False,
        use_reloader=False
    )
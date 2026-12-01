# J.A.R.V.I.S. — Fixed Connected Build

## Architecture
Browser -> Vite :3000 -> `/api/*` proxy -> Flask :8765 -> Jarvis_brain.py -> Whisper / Ollama / TTS / Windows actions.

The React HUD is the only frontend. The old Streamlit/standalone voice scripts are retained only as legacy files and should not be started together with `server.py`.

## Clean setup on Windows PowerShell

```powershell
# 1. Activate Python environment
.\.venv\Scripts\Activate.ps1

# 2. Install Python dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 3. Rebuild the Node dependency tree if node_modules was corrupted
Remove-Item -Recurse -Force node_modules -ErrorAction SilentlyContinue
npm ci

# 4. Check TypeScript
npm run lint

# 5. Build frontend
npm run build
```

## Start JARVIS

Terminal 1:
```powershell
python server.py
```

Terminal 2:
```powershell
npm run dev
```

Open:
```text
http://localhost:3000
```

## Voice

The React UI does NOT use browser SpeechRecognition. The microphone, Faster-Whisper and TTS belong to the Python backend.

1. Start `server.py`.
2. Wait for Whisper to become READY on first run.
3. Click `START VOICE` or press Space.
4. Say `Hey Jarvis`.
5. Speak the command.

## Test text commands first

Use the HUD command box:
- `what is 2 plus 2`
- `open youtube`
- `search youtube for iron man`
- `open spotify`
- `search spotify for music`
- `open chatgpt`
- `search chatgpt for Python`
- `search google for latest AI news`
- `open chrome`
- `open notepad`
- `open calculator`
- `open file explorer`
- `volume up`
- `volume down`
- `mute`
- `unmute`
- `weather in Hyderabad`
- `time`
- `date`

## Ollama model

The backend prefers `llama3.2:latest` and allows up to 60 seconds for a local
CPU response. Install the model once with:

```powershell
ollama pull llama3.2:latest
```

To use another installed model or change the timeout, set `OLLAMA_MODEL` or
`OLLAMA_REQUEST_TIMEOUT_SECONDS` before starting `server.py`.

## Important

Do not run `jarvis_legacy.py`, `wake_word_jarvis.py`, or the Streamlit HUD at the same time as `server.py`. They create competing microphone/TTS loops.
"# jarvis-my-agent" 

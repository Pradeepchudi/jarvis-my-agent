import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import pyttsx3
import ollama
import time
import urllib.parse
import subprocess
import keyboard

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


# ============================================================
# JARVIS STARTUP
# ============================================================

print("JARVIS - EPISODE 8")
print("=" * 50)


# ============================================================
# 1. INITIALIZE VOICE ENGINE
# ============================================================

print("Starting Voice Engine...")

try:
    engine = pyttsx3.init()
    engine.setProperty("rate", 150)
    engine.setProperty("volume", 1.0)
    print("Voice Engine Ready!")

except Exception as e:
    print(f"Voice Engine Error: {e}")
    exit()


# ============================================================
# 2. LOAD WHISPER MODEL
# ============================================================

print("Loading Whisper Model...")

try:
    whisper_model = WhisperModel(
        "base",
        device="cpu",
        compute_type="int8"
    )

    print("Whisper Loaded!")

except Exception as e:
    print(f"Whisper Error: {e}")
    exit()


# ============================================================
# 3. INITIALIZE CHROME
# ============================================================

print("Initializing Browser...")

driver = None

try:
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    print("Browser Ready!")

except Exception as e:
    print(f"Browser Error: {e}")
    driver = None


# ============================================================
# 4. CHAT HISTORY
# ============================================================

chat_history = [
    {
        "role": "system",
        "content": "You are Jarvis. Answer briefly and clearly."
    }
]


# ============================================================
# CONTROLS
# ============================================================

print("CONTROLS:")
print("- Press [SPACEBAR] to activate instantly")
print("- Or say 'Hey Jarvis'")
print("- Speak your full question")
print("- Press [CTRL+C] to exit")
print()


# ============================================================
# 5. RECORD UNTIL SILENCE
# ============================================================

def record_until_silence():

    samplerate = 16000
    chunk_duration = 0.2
    threshold = 0.02
    silence_timeout = 1.5
    max_time = 20

    print("Listening... Speak now!")

    frames = []
    silence_start = None
    is_speaking = False
    start_time = time.time()

    while True:

        try:
            chunk = sd.rec(
                int(chunk_duration * samplerate),
                samplerate=samplerate,
                channels=1,
                dtype="float32"
            )

            sd.wait()

        except Exception as e:
            print(f"Microphone Error: {e}")
            return np.array([])

        level = np.max(np.abs(chunk))

        if level > threshold:

            is_speaking = True
            silence_start = None
            frames.append(chunk)

        else:

            if is_speaking:

                if silence_start is None:
                    silence_start = time.time()

                elif time.time() - silence_start > silence_timeout:

                    print("Silence detected. Processing...")
                    break

        if time.time() - start_time > max_time:

            print("Maximum recording time reached.")
            break

    if frames:
        return np.concatenate(frames, axis=0)

    return np.array([])


# ============================================================
# 6. BROWSER ACTIONS
# ============================================================

def browser_action(query):

    if driver is None:
        return "Browser is not initialized, sir."

    txt = query.lower().strip()

    # --------------------------------------------------------
    # YOUTUBE
    # --------------------------------------------------------

    if "youtube" in txt:

        search_term = (
            txt
            .replace("search for", "")
            .replace("search", "")
            .replace("on youtube", "")
            .replace("youtube", "")
            .replace("play", "")
            .strip()
        )

        if not search_term:

            driver.get("https://www.youtube.com")
            return "Opening YouTube, sir."

        encoded_query = urllib.parse.quote_plus(search_term)

        driver.get(
            f"https://www.youtube.com/results?search_query={encoded_query}"
        )

        return f"Searching YouTube for {search_term}, sir."

    # --------------------------------------------------------
    # GOOGLE
    # --------------------------------------------------------

    elif "google" in txt:

        search_term = (
            txt
            .replace("search for", "")
            .replace("search", "")
            .replace("on google", "")
            .replace("google", "")
            .strip()
        )

        if not search_term:

            driver.get("https://www.google.com")
            return "Opening Google, sir."

        encoded_query = urllib.parse.quote_plus(search_term)

        driver.get(
            f"https://www.google.com/search?q={encoded_query}"
        )

        return f"Searching Google for {search_term}, sir."

    return None


# ============================================================
# 7. MAIN JARVIS LOOP
# ============================================================

try:

    while True:

        print("Waiting for [SPACEBAR] or 'Hey Jarvis'...")

        wake_detected = False

        # ----------------------------------------------------
        # SPACEBAR ACTIVATION
        # ----------------------------------------------------

        if keyboard.is_pressed("space"):

            wake_detected = True

            print()
            print("SPACEBAR ACTIVATED!")
            print()

            time.sleep(0.5)

        # ----------------------------------------------------
        # VOICE ACTIVATION
        # ----------------------------------------------------

        else:

            try:

                audio_check = sd.rec(
                    int(2 * 16000),
                    samplerate=16000,
                    channels=1,
                    dtype="float32"
                )

                sd.wait()

                audio_level = np.max(np.abs(audio_check))

                if audio_level > 0.02:

                    segments, _ = whisper_model.transcribe(
                        audio_check.flatten(),
                        language="en",
                        beam_size=3
                    )

                    text = "".join(
                        segment.text for segment in segments
                    ).strip().lower()

                    print(f"Heard: {text}")

                    if "jarvis" in text:

                        wake_detected = True

                        print()
                        print("WAKE WORD DETECTED!")
                        print()

            except Exception as e:

                print(f"Wake-word listening error: {e}")
                time.sleep(1)

        # ----------------------------------------------------
        # WAIT IF NOT ACTIVATED
        # ----------------------------------------------------

        if not wake_detected:
            continue

        # ----------------------------------------------------
        # RECORD USER COMMAND
        # ----------------------------------------------------

        audio = record_until_silence()

        if len(audio) == 0:

            print("No speech detected.")
            continue

        # ----------------------------------------------------
        # TRANSCRIBE COMMAND
        # ----------------------------------------------------

        print("Transcribing...")

        try:

            segments, _ = whisper_model.transcribe(
                audio.flatten(),
                beam_size=5,
                language="en",
                vad_filter=True
            )

            user_text = "".join(
                segment.text for segment in segments
            ).strip()

        except Exception as e:

            print(f"Transcription Error: {e}")
            continue

        print(f"You said: '{user_text}'")

        if not user_text:
            continue

        txt = user_text.lower().strip()

        reply = ""

        # ====================================================
        # YOUTUBE / GOOGLE
        # ====================================================

        if "youtube" in txt or "google" in txt:

            result = browser_action(user_text)

            if result:
                reply = result
            else:
                reply = "I could not perform that browser command, sir."

        # ====================================================
        # CALCULATOR
        # ====================================================

        elif "open calculator" in txt:

            try:
                subprocess.Popen("calc.exe")
                reply = "Opening Calculator, sir."

            except Exception as e:
                print(f"Calculator Error: {e}")
                reply = "I could not open Calculator, sir."

        # ====================================================
        # NOTEPAD
        # ====================================================

        elif "open notepad" in txt:

            try:
                subprocess.Popen("notepad.exe")
                reply = "Opening Notepad, sir."

            except Exception as e:
                print(f"Notepad Error: {e}")
                reply = "I could not open Notepad, sir."

        # ====================================================
        # CHROME
        # ====================================================

                                                                                       
        elif "open chrome" in txt:

            try:

                subprocess.Popen(
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe"
                )

                reply = "Opening Chrome, sir."

            except Exception as e:

                print(f"Chrome Error: {e}")

                # Try Windows PATH
                try:

                    subprocess.Popen("chrome.exe")
                    reply = "Opening Chrome, sir."

                except Exception:

                    reply = "I could not open Chrome, sir."

        # ====================================================
        # OLLAMA AI BRAIN
        # ====================================================

        else:

            print("Thinking...")

            chat_history.append(
                {
                    "role": "user",
                    "content": user_text
                }
            )

            # Keep recent conversation only
            if len(chat_history) > 11:

                chat_history = (
                    [chat_history[0]]
                    + chat_history[-10:]
                )

            try:

                response = ollama.chat(
                    model="llama3",
                    messages=chat_history
                )

                reply = response["message"]["content"]

                chat_history.append(
                    {
                        "role": "assistant",
                        "content": reply
                    }
                )

            except Exception as e:

                print(f"Ollama Error: {e}")

                reply = "My brain is offline, sir."

        # ====================================================
        # SPEAK RESPONSE
        # ====================================================

        print(f"Jarvis: {reply}")

        try:

            engine.say(reply)
            engine.runAndWait()

        except Exception as e:

            print(f"Voice Output Error: {e}")

        print("=" * 50)


# ============================================================
# SHUTDOWN
# ============================================================

except KeyboardInterrupt:

    print()
    print("Shutting down Jarvis...")

    if driver is not None:

        try:
            driver.quit()
        except Exception:
            pass

    print("Jarvis stopped safely.")


except Exception as e:

    print(f"Unexpected Error: {e}")

    if driver is not None:

        try:
            driver.quit()
        except Exception:
            pass
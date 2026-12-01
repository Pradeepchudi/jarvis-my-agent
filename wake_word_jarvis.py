import openwakeword
from openwakeword.model import Model
import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import pyttsx3

# ============================================================
# JARVIS STARTUP
# ============================================================

print("Jarvis AI Agent - Always Listening")
print("Say 'Hey Jarvis' to activate")

# ============================================================
# LOAD WAKE WORD MODEL
# ============================================================

print("Loading Hey Jarvis wake-word model...")

oww_model = Model(
    wakeword_models=["hey_jarvis_v0.1"]
)

print("Wake-word model loaded successfully!")

# ============================================================
# LOAD WHISPER ONCE
# ============================================================

print("Loading Faster-Whisper...")

whisper_model = WhisperModel(
    "tiny",
    device="cpu",
    compute_type="int8"
)

print("Faster-Whisper loaded successfully!")

# ============================================================
# TEXT TO SPEECH
# ============================================================

engine = pyttsx3.init()
engine.setProperty("rate", 150)

# ============================================================
# AUDIO SETTINGS
# ============================================================

SAMPLE_RATE = 16000
CHUNK_SIZE = 1280

# ============================================================
# LISTEN FOR COMMAND
# ============================================================

def listen_for_command():

    print("Listening for your command...")

    audio = sd.rec(
        int(3 * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="float32"
    )

    sd.wait()

    audio = audio.flatten()

    return audio


# ============================================================
# SPEECH TO TEXT
# ============================================================

def transcribe_audio(audio):

    print("Converting speech to text...")

    segments, info = whisper_model.transcribe(
        audio,
        beam_size=1
    )

    text = "".join(segment.text for segment in segments)

    return text.strip()


# ============================================================
# MAIN JARVIS LOOP
# ============================================================

print("\nStarting microphone...")
print("READY! Say 'Hey Jarvis'.\n")

try:

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=1,
        blocksize=CHUNK_SIZE,
        dtype="float32"
    ) as stream:

        while True:

            # ------------------------------------------------
            # READ MICROPHONE AUDIO
            # ------------------------------------------------

            audio_chunk, overflowed = stream.read(CHUNK_SIZE)

            audio_data = audio_chunk[:, 0]

            # ------------------------------------------------
            # CHECK WAKE WORD
            # ------------------------------------------------

            predictions = oww_model.predict(audio_data)

            for model_name, score in predictions.items():

                if score > 0.1:
                    print(
                        f"{model_name} Score: {score:.3f}",
                        end="\r"
                    )

                # --------------------------------------------
                # WAKE WORD DETECTED
                # --------------------------------------------

                if score > 0.3:

                    print("\n\nWAKE WORD DETECTED!")
                    print("Welcome back, sir.")

                    # Reset wake-word detector
                    oww_model.reset()

                    # Stop background microphone stream
                    stream.stop()

                    try:

                        # ------------------------------------
                        # RECORD COMMAND
                        # ------------------------------------

                        command_audio = listen_for_command()

                        # ------------------------------------
                        # TRANSCRIBE COMMAND
                        # ------------------------------------

                        text = transcribe_audio(command_audio)

                        print(f"You said: {text}")

                        # ------------------------------------
                        # JARVIS RESPONSE
                        # ------------------------------------

                        if text:

                            response = f"You said: {text}"

                            print(f"Jarvis: {response}")

                            engine.say(response)
                            engine.runAndWait()

                        else:

                            print("I didn't hear a command.")

                    except Exception as error:

                        print(f"Command error: {error}")

                    finally:

                        # ------------------------------------
                        # RESTART LISTENING
                        # ------------------------------------

                        stream.start()

                        print("\nListening for 'Hey Jarvis'...")

                    break


# ============================================================
# SAFE SHUTDOWN
# ============================================================

except KeyboardInterrupt:

    print("\n\nJarvis shutting down safely...")

except Exception as error:

    print(f"\nMicrophone error: {error}")
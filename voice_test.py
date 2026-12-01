import argparse
import time

import Jarvis_brain as jarvis

def main():
    parser = argparse.ArgumentParser(description='JARVIS voice test')
    parser.add_argument('--voice', action='store_true', help='Start microphone voice loop')
    args = parser.parse_args()

    jarvis.start_model_loading()

    if args.voice:
        jarvis.start_voice_loop()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print('\nVoice test stopped.')
        return

    print('JARVIS command test. Type a command or Ctrl+C to quit.')
    while True:
        try:
            command = input('You > ').strip()
        except (EOFError, KeyboardInterrupt):
            print('\nStopped.')
            break
        if command:
            print('Jarvis >', jarvis.process_command(command, speak=True))


if __name__ == '__main__':
    main()

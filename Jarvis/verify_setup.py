#!/usr/bin/env python3
"""
JARVIS setup verification.
Run:  python verify_setup.py
"""

import importlib
import json
import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

OK = "[OK]  "
FAIL = "[FAIL]"
WARN = "[WARN]"

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def check_module(name, package=None):
    package = package or name
    try:
        importlib.import_module(name)
        print(f"{OK}{package:28} installed")
        return True
    except ImportError:
        print(f"{FAIL} {package:28} missing  -> pip install {package}")
        return False


def check_tesseract():
    if os.path.exists(TESSERACT_PATH):
        print(f"{OK}Tesseract OCR               found")
        return True
    print(f"{WARN} Tesseract OCR               not found")
    print("       Install from: https://github.com/UB-Mannheim/tesseract/wiki")
    print(f"       Expected at:  {TESSERACT_PATH}")
    return False


def check_profile():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")
    if not os.path.exists(path):
        print(f"{FAIL} profile.json                not found")
        return False

    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        print(f"{FAIL} profile.json                invalid ({exc})")
        return False

    name = data.get("name", "unknown")
    print(f"{OK}profile.json                loaded ({name})")

    if data.get("openai_api_key"):
        print(f"{OK}OpenAI API key              present in profile.json")
        return True

    print(f"{WARN} OpenAI API key              missing in profile.json")
    print('       Add:  "openai_api_key": "sk-..."')
    print("       AI screen Q&A and code generation will not work without it.")
    return False


def check_microphone():
    try:
        import speech_recognition as sr

        count = len(sr.Microphone.list_microphone_names())
        print(f"{OK}Microphone                  {count} device(s) detected")
        return True
    except Exception as exc:
        print(f"{FAIL} Microphone                  {exc}")
        return False


def check_tts():
    try:
        import pyttsx3

        engine = pyttsx3.init()
        voices = engine.getProperty("voices")
        print(f"{OK}Text-to-speech              {len(voices)} voice(s)")
        return True
    except Exception as exc:
        print(f"{FAIL} Text-to-speech              {exc}")
        return False


def check_jarvis_init():
    """Quick init test without opening a visible window."""
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt5.QtWidgets import QApplication

        app = QApplication.instance() or QApplication(sys.argv)
        from jarvis import JarvisCore

        core = JarvisCore()
        has_tts = core.engine is not None
        has_mic = core.microphone is not None
        has_gui = core.gui is not None
        core.stop_listening()

        if has_tts and has_mic and has_gui:
            print(f"{OK}JarvisCore init             passed")
            return True

        print(f"{WARN} JarvisCore init             partial")
        print(f"       TTS={has_tts}, Mic={has_mic}, GUI={has_gui}")
        return False
    except Exception as exc:
        print(f"{FAIL} JarvisCore init             {exc}")
        return False


def main():
    print("\n" + "=" * 62)
    print(" JARVIS - Setup Verification")
    print("=" * 62)

    print("\n1. Python packages\n")
    packages = {
        "PyQt5": "PyQt5",
        "OpenGL": "PyOpenGL",
        "pyttsx3": "pyttsx3",
        "speech_recognition": "SpeechRecognition",
        "pyaudio": "pyaudio",
        "numpy": "numpy",
        "pyautogui": "pyautogui",
        "pyperclip": "pyperclip",
        "psutil": "psutil",
        "win32api": "pywin32",
        "PIL": "Pillow",
        "pytesseract": "pytesseract",
        "cv2": "opencv-python",
        "openai": "openai",
    }
    pkg_ok = all(check_module(mod, pkg) for mod, pkg in packages.items())

    print("\n2. External tools\n")
    tess_ok = check_tesseract()

    print("\n3. Configuration\n")
    profile_ok = check_profile()

    print("\n4. Hardware / runtime\n")
    mic_ok = check_microphone()
    tts_ok = check_tts()
    init_ok = check_jarvis_init()

    print("\n" + "=" * 62)
    print(" Summary")
    print("=" * 62)

    core_ready = mic_ok and tts_ok and init_ok
    ai_ready = pkg_ok and tess_ok and profile_ok

    if core_ready:
        print(f"{OK}Voice assistant core is ready to start.")
        print("     Run:  python run_jarvis.py")
        print("     Or:   start_jarvis.bat")
    else:
        print(f"{FAIL} Core startup may fail. Fix FAIL items above first.")

    if not pkg_ok:
        print(f"{WARN} Install missing packages:")
        print("       pip install -r requirements.txt")

    if core_ready and not ai_ready:
        print(f"{WARN} Screen AI features need Tesseract + openai + API key.")

    print("=" * 62 + "\n")

    if not core_ready:
        return 1
    if not (pkg_ok and tess_ok and profile_ok):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

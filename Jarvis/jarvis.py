import sys
import time
import threading
import pyttsx3
import speech_recognition as sr
import subprocess
import ctypes
import os
import pickle
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QWidget, QShortcut, QMessageBox, QDesktopWidget
from PyQt5.QtCore import Qt, QTimer, QPoint, QThread, pyqtSignal
from PyQt5.QtGui import QKeySequence, QColor
from PyQt5.QtOpenGL import QGLWidget
from OpenGL.GL import *
from OpenGL.GLU import *
import math
import random
import re
import shutil
import urllib.request
import urllib.parse
import json
import webbrowser
import pyautogui
import pyperclip
# Import screen reader module
try:
    from screen_reader import ScreenReader, SCREEN_READING_ENABLED
except ImportError:
    SCREEN_READING_ENABLED = False
# Import GUI module - Sphere version (primary), fallback to regular GUI
try:
    from gui_sphere import JarvisSpherGUI
    GUI_AVAILABLE = True
    SPHERE_GUI = True
except ImportError:
    try:
        from gui import JarvisGUI
        GUI_AVAILABLE = True
        SPHERE_GUI = False
    except ImportError:
        GUI_AVAILABLE = False
        SPHERE_GUI = False
try:
    import cv2
except Exception:
    cv2 = None

class JarvisCore:
    def __init__(self):
        # Initialize text-to-speech engine with error handling
        
        # OpenAI API configuration - set your API key in profile.json
        self.openai_api_key = None
        self.load_openai_config()
        
        # Tesseract OCR configuration is handled inside ScreenReader
        try:
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', 150)
            self.engine.setProperty('volume', 1.0)
            
            # Get available voices and set a male voice if available
            voices = self.engine.getProperty('voices')
            for voice in voices:
                if "male" in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
        except Exception as e:
            print(f"Error initializing text-to-speech: {e}")
            self.engine = None
        
        # Initialize speech recognition with error handling
        try:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = 2500
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.pause_threshold = 0.5
            self.recognizer.non_speaking_duration = 0.3
            self.microphone = sr.Microphone()
            
            # Calibrate the recognizer for ambient noise
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.6)
        except Exception as e:
            print(f"Error initializing speech recognition: {e}")
            self.recognizer = None
            self.microphone = None
        
        # Thread safety
        self.thread_lock = threading.Lock()
        
        # Flag to control continuous listening
        self.listening = False
        self.listen_thread = None
        
        # Command history
        self.command_history = []
        
        # Voice profile data
        self.voice_profile_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voice_profile.pkl")
        self.voice_profile = self.load_voice_profile()
        
        # Load OpenAI API key from profile
        self.load_openai_config()
        
        # Activation state
        self.is_active = False
        self.wake_command = "Activate"
        
        # Initialize screen reader if enabled
        if SCREEN_READING_ENABLED:
            try:
                self.screen_reader = ScreenReader(self)
                print("Screen reading capabilities initialized")
            except Exception as e:
                print(f"Error initializing screen reader: {e}")
                self.screen_reader = None
        
        # Initialize GUI if available
        self.gui = None
        if GUI_AVAILABLE:
            try:
                if SPHERE_GUI:
                    self.gui = JarvisSpherGUI(self)
                    print("Sphere GUI initialized successfully")
                else:
                    self.gui = JarvisGUI()
                    self.gui.jarvis_core = self
                    print("GUI initialized successfully")
                self.gui.show()
            except Exception as e:
                print(f"Error initializing GUI: {e}")
        
        # Persona and speaking modes - Default to silent and serious
        self.persona_mode = False
        self.muted = True
        self.proactive_friend = False
        self.last_chitchat_time = time.time()
        self.chitchat_interval = 45
        # Track last search query for result opening
        self.last_search_query = None
        # Multilingual recognition support and enrollment samples
        self.language_codes = ['en-IN', 'hi-IN', 'en-US']
        self.voice_samples = []

        # Fallback speech cooldown to avoid repetition
        self.last_fallback_time = 0
        self.fallback_cooldown = 12
        
        # Common directories (robust, avoid Controlled Folder Access blocks)
        self.home_dir = os.path.expanduser("~")
        jarvis_root = os.path.dirname(os.path.abspath(__file__))
        # Personal profile
        self.profile_path = os.path.join(jarvis_root, "profile.json")
        self.profile = self.load_profile()
        
        # Choose a writable Notes directory
        candidate_notes = [
            os.path.join(self.home_dir, "Documents", "Jarvis Notes"),
            os.path.join(self.home_dir, "OneDrive", "Documents", "Jarvis Notes"),
            os.path.join(jarvis_root, "Notes"),
        ]
        self.default_notes_dir = None
        for p in candidate_notes:
            try:
                os.makedirs(p, exist_ok=True)
                # quick write test to detect Controlled Folder Access
                test_file = os.path.join(p, ".jarvis_write_test")
                with open(test_file, "w", encoding="utf-8") as f:
                    f.write("ok")
                os.remove(test_file)
                self.default_notes_dir = p
                break
            except Exception as e:
                print(f"Notes dir not writable: {p} -> {e}")
        if not self.default_notes_dir:
            # last-resort fallback
            self.default_notes_dir = os.path.join(jarvis_root, "Notes")
            os.makedirs(self.default_notes_dir, exist_ok=True)
        
        # Choose a writable Downloads directory
        candidate_downloads = [
            os.path.join(self.home_dir, "Downloads"),
            os.path.join(self.home_dir, "OneDrive", "Downloads"),
            os.path.join(jarvis_root, "Downloads"),
        ]
        self.downloads_dir = None
        for p in candidate_downloads:
            try:
                os.makedirs(p, exist_ok=True)
                self.downloads_dir = p
                break
            except Exception as e:
                print(f"Downloads dir not writable: {p} -> {e}")
        if not self.downloads_dir:
            self.downloads_dir = os.path.join(jarvis_root, "Downloads")
            os.makedirs(self.downloads_dir, exist_ok=True)
        
        # Camera state
        self.cv2_available = cv2 is not None
        self.camera_running = False
        self.camera_index = 0
        self.camera_thread = None
        self.last_frame = None
        
        # Dictation state
        self.dictating = False
        self.dictation_thread = None
        self.dictation_stop_event = None
        
        # Intent synonyms across English/Hindi/Hinglish
        self.intent_synonyms = {
            'greet': [
                'hello', 'hi jarvis', 'hey jarvis', 'hey', 'hi',
                'namaste', 'namaskar', 'pranam'
            ],
            'time': [
                'what time is it', 'tell me the time', 'time',
                'samay', 'kya time hai', 'kitne baje', 'kitna baj gaya'
            ],
            'date': [
                'date', 'what day is it', 'aaj kya din hai', 'taareekh'
            ],
            'shutdown': [
                'shutdown', 'turn off computer', 'turn off pc', 'switch off computer', 'switch off pc',
                'power off', 'band karo', 'computer band', 'system band kar'
            ],
            'restart': [
                'restart', 'restart pc', 'restart computer', 'reboot', 'reboot pc', 'dobara chalu', 'computer restart'
            ],
            'cancel_shutdown': [
                'cancel shutdown', 'shutdown cancel', 'bandi rok', 'cancel kar'
            ],
            'file_explorer': [
                'show files', 'open file explorer', 'files dikhao', 'folder khol', 'explorer khol',
                'file manager', 'file manager khol', 'file manager kholo'
            ],
            'browser': [
                'open browser', 'launch browser', 'chrome kholo', 'browser kholo', 'internet khol', 'chrome'
            ],
            'stop_listening': [
                'stop listening', 'sunna band karo'
            ],
            'volume_up': [
                'volume up', 'awaz badhao'
            ],
            'volume_down': [
                'volume down', 'awaz kam karo'
            ],
            'mute': [
                'mute', 'awaz band karo', 'mute karo'
            ],
            'hide_ui': [
                'hide', 'chhupa do', 'minimize jarvis'
            ],
            'deactivate': [
                'deactivate yourself', 'band ho jao'
            ],
            'exit': [
                'close yourself', 'exit', 'quit'
            ],
            'show_ui': [
                'show', 'jarvis dikhao', 'jarvis khol'
            ],
            'minimize_window': [
                'minimize', 'minimise', 'show desktop', 'desktop dikhao', 'sab minimize'
            ],
            'tell_joke': [
                'joke', 'joke sunao', 'mazaak', 'funny', 'hansi'
            ],
            'motivate_me': [
                'motivate me', 'inspire me', 'himmat do', 'motivation chahiye', 'boost me'
            ],
            'comfort_me': [
                'comfort me', 'console me', 'sambhalo mujhe', 'dukhi hoon', 'sad hoon'
            ],
            'celebrate': [
                'celebrate with me', 'party time', 'main khush hoon', 'mood badiya', 'mast lag raha'
            ],
            'persona_on': [
                'friend mode on', 'fun mode on', 'be friendly', 'be funny', 'empathy on'
            ],
            'persona_off': [
                'serious mode on', 'be serious', 'no jokes', 'professional mode'
            ],
        }
        
        # UI reference (will be set later)
        self.ui = None
        
        # Enrollment status
        self.is_enrolled = os.path.exists(self.voice_profile_path)
        
        print("JARVIS system initialized. Waiting for activation command.")
        if not self.is_enrolled:
            self.speak("Welcome to JARVIS. I need to learn your voice. Let's begin voice enrollment.")
    
    def speak(self, text):
        """Convert text to speech with friendly persona"""
        try:
            final_text = self.apply_persona(text)
        except Exception:
            final_text = text
        print(f"JARVIS: {final_text}")
        
        # Update GUI if available
        if self.gui and hasattr(self.gui, 'signals'):
            self.gui.signals.speaking_started.emit(final_text)
            self.gui.signals.response_received.emit(final_text)
        
        if getattr(self, 'muted', False):
            if self.gui and hasattr(self.gui, 'signals'):
                self.gui.signals.speaking_stopped.emit()
            return
        
        # Reinitialize engine if it's not working
        if not self.engine:
            try:
                self.engine = pyttsx3.init()
                self.engine.setProperty('rate', 150)
                self.engine.setProperty('volume', 1.0)
                
                # Get available voices and set a male voice if available
                voices = self.engine.getProperty('voices')
                for voice in voices:
                    if "male" in voice.name.lower():
                        self.engine.setProperty('voice', voice.id)
                        break
            except Exception as e:
                print(f"Error reinitializing text-to-speech: {e}")
                return
        
        try:
            self.engine.say(final_text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"Error in text-to-speech: {e}")
            # Try one more time with a new engine instance
            try:
                new_engine = pyttsx3.init()
                new_engine.setProperty('rate', 150)
                new_engine.setProperty('volume', 1.0)
                new_engine.say(final_text)
                new_engine.runAndWait()
                self.engine = new_engine  # Replace the old engine
            except Exception as e2:
                print(f"Second attempt failed: {e2}")
        finally:
            if self.gui and hasattr(self.gui, 'signals'):
                self.gui.signals.speaking_stopped.emit()

    def apply_persona(self, text):
         """Decorate responses based on detected emotion and language; keep it friendly/humorous."""
         e = getattr(self, 'last_emotion', 'neutral')
         lang = getattr(self, 'last_language', 'en')
         if not getattr(self, 'persona_mode', True):
             return text
         prefix_map_by_lang = {
             'en': {
                 'angry': ["I've got your back.", "Deep breath—I'm on it."],
                 'sad': ["I'm here with you.", "Sending a warm hug."],
                 'happy': ["Love the vibe!", "Haha, that's awesome!"],
                 'excited': ["Big energy—let's go!", "Yesss!"],
                 'neutral': [""]
             },
             'hi': {
                 'angry': ["Main hoon na.", "Gussa thoda kam karein—main sambhaal leta hoon."],
                 'sad': ["Main saath hoon.", "Ek garam jhappi samjho."],
                 'happy': ["Badiya feel aa raha hai!", "Kya baat hai!"],
                 'excited': ["Bohot energy hai—chalte hain!", "Yeh hui na baat!"],
                 'neutral': [""]
             },
             'hi_en': {
                 'angry': ["I'm here, chill karo—main handle karta hoon."],
                 'sad': ["Main yahin hoon, sab theek hoga."],
                 'happy': ["Vibes on! Yeh awesome hai!"],
                 'excited': ["Full send! Chalo!"],
                 'neutral': [""]
             }
         }
         options = prefix_map_by_lang.get(lang, prefix_map_by_lang['en']).get(e, [""])
         prefix = random.choice(options) if options else ""
         if prefix:
             return f"{prefix} {text}"
         return text

    def detect_emotion(self, text):
        """Naive emotion detection from text keywords (English/Hindi/Hinglish)."""
        t = (text or '').lower()
        lex = {
            'angry': ['angry','frustrated','annoyed','gussa','bhadak','mad','furious','hate'],
            'sad': ['sad','down','upset','dukhi','bura','cry','lonely'],
            'happy': ['happy','awesome','great','badiya','mast','love','yay','good','nice'],
            'excited': ['omg','wow','finally','yess','super','excited','thrilled']
        }
        scores = {k:0 for k in lex}
        for k, words in lex.items():
            for w in words:
                if w in t:
                    scores[k] += 1
        top = max(scores, key=lambda k: scores[k])
        return top if scores[top] > 0 else 'neutral'

    def detect_language(self, text):
        """Detect language: English ('en'), Hindi ('hi'), or Hinglish ('hi_en')."""
        t = text or ''
        # Devanagari -> Hindi
        if re.search(r'[\u0900-\u097F]', t):
            return 'hi'
        tl = t.lower()
        hindi_roman = [
            'kya','hai','nahi','haan','theek','acha','bhai','yaar','kar','karo','band',
            'kholo','khol','dikhao','baje','samay','jaldi','thoda','bahut','khush','dukhi'
        ]
        english_words = [
            'the','and','is','you','me','open','search','time','date','window','tab','folder','note'
        ]
        hi_hits = sum(1 for w in hindi_roman if w in tl)
        en_hits = sum(1 for w in english_words if w in tl)
        if hi_hits and en_hits:
            return 'hi_en'
        return 'hi' if hi_hits > en_hits else 'en'

    def get_joke(self):
        """Return a short joke in the current language."""
        lang = getattr(self, 'last_language', 'en')
        jokes = {
            'en': [
                "Why did the developer go broke? Because he used up all his cache.",
                "I told my computer a joke—now it has a byte of laughter.",
                "Debugging: Being the detective in a crime you committed yourself."
            ],
            'hi': [
                "Programmer gareeb kyu ho gaya? Kyunki saara 'cache' khatam ho gaya!",
                "Computer ko joke sunaya—ab uske paas 'byte' bhar hansi hai.",
                "Debugging matlab wahi crime jiska raaz tumne khud rakha hai."
            ],
            'hi_en': [
                "Yaar, developer ka paisa kyu khatam? Cache hi toh khatam ho gaya!",
                "Computer ko joke diya—ab uske paas ek byte hansi hai.",
                "Debugging = apni hi galti dhoondhna, detective ban ke."
            ]
        }
        return random.choice(jokes.get(lang, jokes['en']))

    def get_motivation(self):
        """Return a short motivational line in the current language."""
        lang = getattr(self, 'last_language', 'en')
        lines = {
            'en': [
                "You’ve got range—let’s ship something awesome.",
                "Tiny steps, big wins. I’m with you.",
                "You’re closer than you think—keep pushing."
            ],
            'hi': [
                "Tumhare paas dum hai—aaj kuch zabardast karte hain.",
                "Chhote kadam, bade results. Main saath hoon.",
                "Tum jitne soch rahe ho, usse zyada kareeb ho—lage raho."
            ],
            'hi_en': [
                "Tu kar lega—aaj kuch solid ship karte hain.",
                "Chhote steps, big wins. Main yahin hoon.",
                "Bas thoda aur—success bilkul paas hai."
            ]
        }
        return random.choice(lines.get(lang, lines['en']))

    def get_comfort(self):
        """Return a comforting line in the current language."""
        lang = getattr(self, 'last_language', 'en')
        lines = {
            'en': [
                "I’m here. Let’s take it slow and fix one thing at a time.",
                "It’s okay to pause—your pace is perfect.",
                "You’re safe with me. We’ll figure this out together."
            ],
            'hi': [
                "Main yahin hoon. Araam se, ek ek cheez theek karte hain.",
                "Thoda rukna theek hai—tumhara pace perfect hai.",
                "Mere saath ho to sab theek hoga—saath milkar karte hain."
            ],
            'hi_en': [
                "Main hoon na. Slow chalein, ek ek step lete hain.",
                "Pause karna bilkul theek—tumhara pace best hai.",
                "Don’t worry, hum saath mein figure kar lenge."
            ]
        }
        return random.choice(lines.get(lang, lines['en']))

    def get_celebration(self):
        """Return a celebratory line in the current language."""
        lang = getattr(self, 'last_language', 'en')
        lines = {
            'en': [
                "Boom! That’s a win. High-five!",
                "Let’s mark this as legendary—nicely done.",
                "Happy vibes detected—party hat mode enabled."
            ],
            'hi': [
                "Wah! Ye jeet hai—high-five!",
                "Isko legendary mark karte hain—badiya kaam.",
                "Khushi vibes detected—party hat on!"
            ],
            'hi_en': [
                "Boom! Solid win—high-five yaar!",
                "Legendary stamp lag gaya—bahut badhiya.",
                "Full happy vibes—party hat enabled."
            ]
        }
        return random.choice(lines.get(lang, lines['en']))

    def recognize_text(self, audio):
        """Try multiple language recognizers (Hindi/English/Hinglish)"""
        for lang in getattr(self, 'language_codes', ['en-IN']):
            try:
                text = self.recognizer.recognize_google(audio, language=lang)
                if text:
                    return text
            except sr.UnknownValueError:
                continue
            except sr.RequestError:
                continue
        return ""

    def listen(self):
        """Listen for voice commands"""
        if not self.recognizer or not self.microphone:
            print("Speech recognition not available")
            return ""
        
        # Emit listening started signal
        if self.gui and hasattr(self.gui, 'signals'):
            self.gui.signals.listening_started.emit()
            
        try:
            with self.thread_lock:  # Thread safety
                with self.microphone as source:
                    print("Listening...")
                    audio = self.recognizer.listen(source, timeout=4, phrase_time_limit=4)
            
            text = self.recognize_text(audio)
            if text:
                print(f"You said: {text}")
                # Emit command processed signal
                if self.gui and hasattr(self.gui, 'signals'):
                    self.gui.signals.command_processed.emit(text)
                
                self.last_emotion = self.detect_emotion(text)
                self.last_language = self.detect_language(text)
                # Store audio data for enrollment if needed
                if not self.is_enrolled and len(self.voice_samples) < 5:
                    self.voice_samples.append(audio.get_raw_data())
                return text.lower()
            else:
                return ""
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            self.speak("I'm having trouble accessing the speech recognition service.")
            return ""
        except Exception as e:
            print(f"Error in listen function: {e}")
            return ""
        finally:
            # Emit listening stopped signal
            if self.gui and hasattr(self.gui, 'signals'):
                self.gui.signals.listening_stopped.emit()
    
    def continuous_listening(self):
        """Continuously listen for the wake command or regular commands if active"""
        while self.listening:
            # Set listening state on UI if available
            if hasattr(self, 'ui') and self.ui is not None:
                self.ui.listening_state_signal.emit(True)
            
            # Update GUI status
            if self.gui and hasattr(self.gui, 'signals'):
                self.gui.signals.status_changed.emit("listening")
            
            text = self.listen()
            
            # Reset listening state on UI
            if hasattr(self, 'ui') and self.ui is not None:
                self.ui.listening_state_signal.emit(False)
            
            if not text:
                # Proactive friendly chatter at intervals while active and not muted
                if self.is_active and getattr(self, 'proactive_friend', True) and not getattr(self, 'muted', False):
                    now = time.time()
                    if now - getattr(self, 'last_chitchat_time', 0) > getattr(self, 'chitchat_interval', 45):
                        try:
                            line = self.get_joke() if random.random() < 0.6 else self.get_motivation()
                            self.speak(line)
                        except Exception:
                            pass
                        self.last_chitchat_time = now
                time.sleep(0.1)
                continue
                
            # Check for wake command if not active
            if not self.is_active:
                print(f"Checking for wake command: '{self.wake_command}' in '{text}'")
                # Make the wake command check more flexible
                if self.wake_command.lower() in text.lower():
                    print("Wake command detected!")
                    self.activate()
            else:
                # Process deactivation commands
                if "close yourself" in text or "exit" in text or "quit" in text:
                    self.speak("Shutting down JARVIS system")
                    sys.exit()
                elif "hide" in text:
                    self.speak("Going into background mode")
                    if hasattr(self, 'ui'):
                        self.ui.hide_signal.emit()
                elif "deactivate yourself" in text:
                    self.deactivate()
                else:
                    # Process regular commands when active
                    print(f"Processing command: {text}")
                    self.process_command(text)
            
            # Small delay to prevent high CPU usage
            time.sleep(0.1)
    
    def activate(self):
        """Activate JARVIS"""
        self.is_active = True
        # Speak and show UI via the main thread if UI is available
        if hasattr(self, 'ui') and self.ui is not None:
            self.ui.speak_signal.emit("JARVIS activated. How can I assist you?")
            self.ui.show_signal.emit()
        else:
            self.speak("JARVIS activated. How can I assist you?")
    
    def deactivate(self):
        """Deactivate JARVIS but keep listening for wake command"""
        self.is_active = False
        if hasattr(self, 'ui') and self.ui is not None:
            self.ui.speak_signal.emit("JARVIS deactivated. I'll wait for your command.")
            self.ui.hide_signal.emit()
        else:
            self.speak("JARVIS deactivated. I'll wait for your command.")
    
    def start_listening(self):
        """Start the continuous listening thread"""
        if not self.listening:
            self.listening = True
            self.listen_thread = threading.Thread(target=self.continuous_listening)
            self.listen_thread.daemon = True
            self.listen_thread.start()
            print("Voice recognition activated")  # Silent activation
    
    def stop_listening(self):
        """Stop the continuous listening thread"""
        if self.listening:
            self.listening = False
            if self.listen_thread:
                self.listen_thread.join(timeout=1)
            self.speak("Voice recognition deactivated")
    
    def is_admin(self):
        """Check if the program is running with admin privileges"""
        try:
            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except:
            return False
    
    def run_as_admin(self, command):
        """Run a command with admin privileges"""
        if not self.is_admin():
            self.speak("I need administrator privileges to execute this command.")
            return False
        
        try:
            subprocess.run(command, shell=True, check=True)
            return True
        except subprocess.CalledProcessError:
            return False
    
    def execute_command(self, command):
        """Execute a system command"""
        try:
            print(f"Executing command: {command}")
            # Always use subprocess.Popen for better reliability
            process = subprocess.Popen(command, shell=True, creationflags=subprocess.CREATE_NO_WINDOW)
            # Wait a short time to catch immediate errors
            try:
                process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                # Command is still running, which is fine for long-running processes
                pass
            return True
        except Exception as e:
            print(f"Error executing command: {e}")
            return False
    
    def enroll_voice(self):
        """Enroll user's voice for recognition"""
        if len(self.voice_samples) < 5:
            self.speak(f"I need {5 - len(self.voice_samples)} more voice samples. Please speak naturally.")
            return False
        
        # Create a simple voice profile (in a real system, this would use more sophisticated voice recognition)
        voice_profile = {
            'samples': self.voice_samples,
            'created_at': time.time()
        }
        
        # Save the profile
        with open(self.voice_profile_path, 'wb') as f:
            pickle.dump(voice_profile, f)
        
        self.voice_profile = voice_profile
        self.is_enrolled = True
        self.speak("Voice enrollment complete. I will now respond only to your voice.")
        return True
    
    def load_voice_profile(self):
        """Load voice profile if it exists"""
        if os.path.exists(self.voice_profile_path):
            try:
                with open(self.voice_profile_path, 'rb') as f:
                    return pickle.load(f)
            except:
                return None
        return None
    
    def set_ui(self, ui):
        """Set reference to UI for visibility control"""
        self.ui = ui
    
    def parse_duration(self, t):
        """Parse simple durations like '5 minutes', '2 min', '30 seconds', '1 hour'"""
        t = t.lower()
        total = 0
        # hours
        m = re.search(r"(\d+)\s*(hour|hours|hr|hrs)", t)
        if m:
            total += int(m.group(1)) * 3600
        # minutes
        m = re.search(r"(\d+)\s*(minute|minutes|min|mins)", t)
        if m:
            total += int(m.group(1)) * 60
        # seconds
        m = re.search(r"(\d+)\s*(second|seconds|sec|secs)", t)
        if m:
            total += int(m.group(1))
        # bare number -> seconds
        if total == 0:
            m = re.search(r"^\s*(\d+)\s*$", t)
            if m:
                total = int(m.group(1))
        return total if total > 0 else None

    def resolve_path(self, raw):
        """Resolve common path keywords and expand user paths"""
        if not raw:
            return None
        t = raw.strip().strip('"').strip("'").lower()
        if t in ('documents', 'document', 'docs'):
            return os.path.join(self.home_dir, 'Documents')
        if t in ('downloads', 'download'):
            return self.downloads_dir
        if t in ('desktop'):
            return os.path.join(self.home_dir, 'Desktop')
        if t in ('notes', 'jarvis notes'):
            return self.default_notes_dir
        if t in ('pictures', 'photos', 'images'):
            return os.path.join(self.home_dir, 'Pictures')
        if t in ('videos', 'video'):
            return os.path.join(self.home_dir, 'Videos')
        if t in ('music', 'songs', 'audio'):
            return os.path.join(self.home_dir, 'Music')
        if t in ('home', 'user profile'):
            return self.home_dir
        if t in ('temp', 'temporary'):
            return os.path.join(os.getenv('TEMP') or os.getenv('TMP') or self.home_dir, '')
        # Expand environment and user variables
        p = os.path.expandvars(os.path.expanduser(raw.strip().strip('"').strip("'")))
        return p

    def parse_intent(self, text):
        """Parse intent and args using multilingual synonyms and patterns"""
        t = text.lower().strip()
        
        # Screen reading and coding intents
        if SCREEN_READING_ENABLED:
            # Memorize selected text
            if re.search(r'\b(memorize|remember|remember this|remember it|capture selection)\b', t):
                return 'memorize_selection', None
            
            # Type memorized text - fast
            if re.search(r'\b(type|type it|type fast|type quickly|type memo)\b.*\b(fast|quickly)\b', t):
                return 'type_memorized_fast', None
            
            # Type memorized text - slow
            if re.search(r'\b(type|type it|type slowly|type slow)\b.*\b(slow|slowly)\b', t):
                return 'type_memorized_slow', None
            
            # Type memorized text - normal
            if re.search(r'\b(type|type it|type now|type memo|type memorized|just type|start typing)\b', t):
                return 'type_memorized', None
            
            # Check memory status
            if re.search(r'\b(memory status|what.*memorized|memory check|check memory)\b', t):
                return 'memory_status', None
            
            # Read screen or specific region
            if re.search(r'\b(read|scan|analyze|check)\s+(the\s+)?(screen|display|monitor)\b', t):
                return 'read_screen', None
                
            # Read specific region of screen
            region_match = re.search(r'\b(read|scan|analyze|check)\s+(the\s+)?(left|right|top|bottom|center)\s+(side|part|portion|area|region)\b', t)
            if region_match:
                return 'read_screen_region', region_match.group(3)
                
            # Read highlighted/selected text
            if re.search(r'\b(read|scan|analyze|check)\s+(the\s+)?(highlighted|selected|marked)\s+(text|area|region|portion|part)\b', t):
                return 'read_highlighted', None
                
            # Answer question on screen
            if re.search(r'\b(answer|solve|respond to)\s+(the\s+)?(question|problem|query|exercise)\b', t):
                location_match = re.search(r'\b(on|in|at|from)\s+(the\s+)?(left|right|top|bottom|center|screen|highlighted|selected)\b', t)
                location = location_match.group(3) if location_match else 'screen'
                return 'answer_question', location
                
            # Code solution in specific language
            code_match = re.search(r'\b(write|create|generate|provide)\s+(a|the)?\s+(code|solution|program|implementation|algorithm)\s+(in|using|with)\s+([a-zA-Z\+\#]+)\b', t)
            if code_match:
                return 'code_solution', code_match.group(5)
        
        # Exit/deactivate command (not system shutdown)
        if re.search(r'\b(exit|quit|deactivate|close jarvis)\b', t):
            return 'deactivate', None
            
        # Persona mode toggles
        if re.search(r'\b(friend mode on|fun mode on|be friendly|be funny|empathy on)\b', t):
            return 'persona_on', None
        if re.search(r'\b(serious mode on|be serious|no jokes|professional mode)\b', t):
            return 'persona_off', None

        # Quiet mode toggles
        if re.search(r'\b(be quiet|quiet|silent mode|silence|chup)\b', t):
            return 'mute_on', None
        if re.search(r'\b(speak|you can speak now|unmute|resume speaking|talk)\b', t):
            return 'mute_off', None

        # Empathy actions
        if re.search(r'\b(joke|mazaak|funny|hansi)\b', t):
            return 'tell_joke', None
        if re.search(r'\b(motivate|inspire|himmat|boost)\b', t):
            return 'motivate_me', None
        if re.search(r'\b(dukhi|sad|upset|feeling down|i feel down)\b', t):
            return 'comfort_me', None
        if re.search(r'\b(happy|khush|excited|mast|celebrate|party)\b', t):
            return 'celebrate', None

        # Minimize / show desktop
        if re.search(r'\b(minimize|minimise|show desktop|desktop)\b', t):
            return 'minimize_window', None

        # Incognito/private browsing
        if re.search(r'\b(?:incognito|private|gopniya|niji)\b', t):
            url_match = re.search(r'(https?://\S+|\b\w+\.(com|net|org|in|io)\b)', t)
            if re.search(r'\b(?:open|launch|khol[oa]?|kholo|browser|chrome|edge)\b', t):
                return 'open_incognito', url_match.group(1) if url_match else None

        # New tab/window
        if re.search(r'\b(?:new tab|naya tab|nayi tab)\b', t):
            return 'new_tab', None
        m = re.search(r'^(?:open|launch)\s+(?:new window)(?:\s+(.*))?$', t)
        if m:
            target = m.group(1).strip() if m.group(1) else None
            return 'new_window', target

        # Pattern-based intents first (specific before generic)
        if t.startswith(('open website ', 'visit ', 'go to ')):
            return 'open_website', t.split(' ', 2)[-1].strip()
        if t.startswith(('open ', 'khol ', 'kholo ', 'launch ')):
            remainder = t.split(' ', 1)[1].strip()
            if re.search(r'\b(?:incognito|private|gopniya|niji)\b', remainder):
                url_match2 = re.search(r'(https?://\S+|\b\w+\.(com|net|org|in|io)\b)', remainder)
                return 'open_incognito', url_match2.group(1) if url_match2 else None
            return 'open_app', remainder

        # Open chat by name for WhatsApp/Instagram
        m = re.search(r'^(?:open|khol[oa]?)\s+chat\s+(?:of|with)\s+(.+?)(?:\s+(?:in|on)\s+(whatsapp|instagram))?$', t)
        if m:
            name = m.group(1).strip()
            app = m.group(2).strip() if m.group(2) else None
            return ('open_chat_app' if app else 'open_chat'), (name, app)

        # Typing commands
        m = re.search(r'^type\s+(.+?)\s+(?:to|for)\s+(.+?)\s+(?:on|in)\s+(whatsapp|instagram)$', t)
        if m:
            msg = m.group(1).strip()
            name = m.group(2).strip()
            app = m.group(3).strip()
            return 'type_message_app', (app, name, msg)
        m = re.search(r'^type\s+(.+?)\s+in\s+notepad$', t)
        if m:
            return 'type_in_notepad', m.group(1).strip()
        m = re.search(r'^type\s+(.+)$', t)
        if m:
            return 'type_text', m.group(1).strip()

        # Open nth chat (WhatsApp/Instagram)
        m = re.search(r'^(?:open|khol[oa]?)\s+(first|second|third|fourth)\s+chat(?:\s+(?:in|on)\s+(whatsapp|instagram))?$', t)
        if m:
            ord_word = m.group(1).strip()
            app = m.group(2).strip() if m.group(2) else None
            idx_map = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4}
            return 'open_nth_chat', (idx_map.get(ord_word, 1), app)

        # Click/open nth search result or link
        m = re.search(r'^(?:click|open)(?:\s+on)?\s+(first|second|third|fourth)\s+(?:link|result)$', t)
        if m:
            ord_word = m.group(1).strip()
            idx_map = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4}
            return 'open_nth_result', idx_map.get(ord_word, 1)
        m = re.search(r'^(?:click|open)(?:\s+on)?\s+(\d+)(?:st|nd|rd|th)?\s+(?:link|result)$', t)
        if m:
            return 'open_nth_result', int(m.group(1))
        
        # YouTube: click/open Nth video in search results
        m = re.search(r'^(?:click|open)(?:\s+on)?\s+(first|second|third|fourth)\s+video$', t)
        if m:
            ord_word = m.group(1).strip()
            idx_map = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4}
            return 'click_nth_video', idx_map.get(ord_word, 1)
        m = re.search(r'^(?:click|open)(?:\s+on)?\s+(\d+)(?:st|nd|rd|th)?\s+video$', t)
        if m:
            return 'click_nth_video', int(m.group(1))
            
        # Click on link with specific text
        m = re.search(r'^(?:click|open)(?:\s+on)?\s+(?:the\s+)?(?:link|button)(?:\s+that\s+says)?\s+(.+)$', t)
        if m:
            link_text = m.group(1).strip()
            return 'click_link', link_text
        # Click on any link
        if re.search(r'^(?:click|open)(?:\s+on)?\s+(?:a\s+)?(?:link|button)$', t):
            return 'click_link', None

        # Send message (press Enter)
        if re.search(r'^(send|send message|press enter)$', t):
            return 'send_message', None

        # Emoji typing
        m = re.search(r'^(?:emoji|insert emoji|type emoji)\s+(.+)$', t)
        if m:
            return 'insert_emoji', m.group(1).strip()
        m = re.search(r'^(?:write|insert|type)\s+(.+)\s+emoji$', t)
        if m:
            return 'insert_emoji', m.group(1).strip()

        # Screen reading intents
        if re.search(r'^(read\s+(?:my|the)?\s*screen)$', t):
            return 'read_screen', None
        m = re.search(r'^read\s+(?:the\s+)?(left|right)\s+side(?:\s+of)?(?:\s+the)?\s+screen$', t)
        if m:
            return 'read_screen_region', m.group(1).strip()
        if re.search(r'^read\s+(?:my\s+)?highlighted(?:\s+text)?$', t):
            return 'read_highlighted', None

        # Scrolling - improved with left/right support
        m = re.search(r'^scroll\s+(up|down|left|right)(?:\s+by\s+(\d+))?$', t)
        if m:
            direction = m.group(1).strip()
            amount = int(m.group(2)) if m.group(2) else None
            return 'scroll', (direction, amount)
        if re.search(r'^(upar)$', t):
            return 'scroll', ('up', None)
        if re.search(r'^(neeche)$', t):
            return 'scroll', ('down', None)
            
        # Play music on YouTube
        m = re.search(r'^play(?:\s+song)?\s+(.+)$', t)
        if m:
            song_name = m.group(1).strip()
            return 'play_youtube_song', song_name
        if re.search(r'^play\s+(?:any|random|some)\s+(?:song|music)$', t):
            return 'play_random_song', None

        # Close all windows
        if re.search(r'^(close all|close all windows|close windows|close everything)$', t):
            return 'close_all_windows', None

        # Delete file
        m = re.search(r'^(delete file)\s+(.+)$', t)
        if m:
            return 'delete_file', m.group(2).strip()

        # Profile management intents
        if re.search(r'^(?:what is my name|who am i|my name)$', t):
            return 'get_profile', 'name'
        if re.search(r'^(?:what is my email|my email)$', t):
            return 'get_profile', 'email'
        if re.search(r'^(?:what is my phone|my phone|my number)$', t):
            return 'get_profile', 'phone'
        if re.search(r'^(?:what is my age|my age|how old am i)$', t):
            return 'get_profile', 'age'
        if re.search(r'^(?:what is my address|my address|where do i live)$', t):
            return 'get_profile', 'address'
        
        m = re.search(r'^(?:my name is|set my name to|remember my name is)\s+(.+)$', t)
        if m:
            return 'set_profile', ('name', m.group(1).strip())
        m = re.search(r'^(?:my email is|set my email to|remember my email is)\s+(.+)$', t)
        if m:
            return 'set_profile', ('email', m.group(1).strip())
        m = re.search(r'^(?:my phone is|my number is|set my phone to|remember my phone is)\s+(.+)$', t)
        if m:
            return 'set_profile', ('phone', m.group(1).strip())
        m = re.search(r'^(?:my age is|i am|set my age to|remember my age is)\s+(\d+)(?:\s+years?\s+old)?$', t)
        if m:
            return 'set_profile', ('age', int(m.group(1)))
        m = re.search(r'^(?:my address is|i live at|set my address to|remember my address is)\s+(.+)$', t)
        if m:
            return 'set_profile', ('address', m.group(1).strip())

        # First-word Google search only
        if t.startswith('search for '):
            return 'search', t.replace('search for ', '').strip()
        if t.startswith('search '):
            return 'search', t.replace('search ', '').strip()

        # App-specific search when 'search' occurs mid-sentence
        m = re.search(r'\bsearch\b\s+(?:for\s+)?(.+?)\s+(?:in|on)\s+(whatsapp|youtube|gmail|chrome|edge)\b', t)
        if m and not t.startswith('search '):
            query = m.group(1).strip()
            app = m.group(2).strip()
            return 'search_app', (app, query)
        m2 = re.search(r'\b(?:open|launch)\s+(whatsapp|youtube|gmail)\b.*?\bsearch\b\s+(?:for\s+)?(.+)$', t)
        if m2:
            app = m2.group(1).strip()
            query = m2.group(2).strip()
            return 'search_app', (app, query)

        # URLs or domains inside text -> open_website
        url_match = re.search(r'(https?://\S+|\b\w+\.(com|net|org|in|io)\b)', t)
        if url_match and ('open' in t or 'visit' in t or 'go to' in t or 'website' in t):
            return 'open_website', url_match.group(1)

        # File operations
        m = re.search(r'^create folder\s+(.+)$', t)
        if m:
            return 'create_folder', m.group(1).strip()
        m = re.search(r'^(write a note|write note|note down)\s+(.+)$', t)
        if m:
            return 'write_note', m.group(2).strip()
        m = re.search(r'^download\s+(\S+)(?:\s+to\s+(.+))?$', t)
        if m:
            url = m.group(1).strip()
            dest = m.group(2).strip() if m.group(2) else None
            return 'download_file', (url, dest)
        m = re.search(r'^move file\s+(.+?)\s+to\s+(.+)$', t)
        if m:
            return 'move_file', (m.group(1).strip(), m.group(2).strip())
        m = re.search(r'^rename file\s+(.+?)\s+to\s+(.+)$', t)
        if m:
            return 'rename_file', (m.group(1).strip(), m.group(2).strip())
        m = re.search(r'^copy file\s+(.+?)\s+to\s+(.+)$', t)
        if m:
            return 'copy_file', (m.group(1).strip(), m.group(2).strip())
        m = re.search(r'^read file\s+(.+)$', t)
        if m:
            return 'read_file', m.group(1).strip()

        # Run shell command
        m = re.search(r'^(run command|execute)\s+(.+)$', t)
        if m:
            return 'run_shell', m.group(2).strip()

        # Set timer
        m = re.search(r'^(set timer|timer|alarm|reminder)(?:\s+for\s+(.+))?$', t)
        if m:
            dur = self.parse_duration(m.group(2) or '')
            if dur:
                return 'set_timer', dur
            # If duration not provided, still return intent for fallback
            return 'set_timer', None

        # Brightness controls
        m = re.search(r'\b(set brightness(?: to)?|brightness)\s*(\d{1,3})\s*(?:%|percent)?\b', t)
        if m:
            return 'brightness_set', int(m.group(2))
        m = re.search(r'\b(increase brightness|brightness up|raise brightness|brighter|boost brightness|increase screen brightness)\b(?:.*?by\s*(\d+))?', t)
        if m:
            step = int(m.group(2)) if m.group(2) else 10
            return 'brightness_up', step
        m = re.search(r'\b(decrease brightness|brightness down|lower brightness|dim|reduce brightness|decrease screen brightness)\b(?:.*?by\s*(\d+))?', t)
        if m:
            step = int(m.group(2)) if m.group(2) else 10
            return 'brightness_down', step

        # Camera controls
        if re.search(r'\b(open camera|start camera|launch camera)\b', t):
            return 'camera_open', None
        if re.search(r'\b(flip camera|switch camera|change camera|toggle camera)\b', t):
            return 'camera_flip', None
        if re.search(r'\b(take (?:a )?picture|click picture|capture photo|snap photo)\b', t):
            m = re.search(r'\b(?:after|in)\s+(\d+)\s*(?:sec|secs|second|seconds|s)?\b', t)
            if m:
                return 'camera_click_after', int(m.group(1))
            return 'camera_click', None

        # Screenshot
        if re.search(r'\b(screenshot|screen ?shot|take screenshot|capture screen)\b', t):
            return 'screenshot', None

        # Close current window
        if re.search(r'\b(close (?:the )?window|close current window|band window)\b', t):
            return 'close_window', None

        # Snap window left/right
        m = re.search(r'^snap\s+(left|right)\b', t)
        if m:
            return 'snap_window', m.group(1).strip()
        m = re.search(r'^snap window\s+(left|right)\b', t)
        if m:
            return 'snap_window', m.group(1).strip()

        # Media controls
        if re.search(r'\b(play pause|toggle (?:play|pause)|play/pause)\b', t):
            return 'media_play_pause', None
        if re.search(r'\b(next (?:song|track)|skip (?:song|track)|aage gaana)\b', t):
            return 'media_next', None
        if re.search(r'\b(previous (?:song|track)|last (?:song|track)|peeche gaana)\b', t):
            return 'media_prev', None
        if re.search(r'\b(restart (?:song|track)|start over (?:song|track))\b', t):
            return 'media_restart', None
        if re.search(r'\b(stop (?:song|track|music|playback)|stop music|music stop|stop audio)\b', t):
            return 'media_stop', None
        # Explicit pause/play without specifying a song name
        if re.search(r'^(?:pause|hold)(?:\s+(?:song|track|music|video))?$', t):
            return 'media_pause', None
        if re.search(r'^(?:play|resume|continue)(?:\s+(?:song|track|music|video))?$', t):
            return 'media_play', None
            
        # Spotify or YouTube play (context-aware)
        m = re.search(r'^play\s+(?:song|track)?\s*(.+?)\s+(?:on\s+spotify|in\s+spotify)$', t)
        if m:
            return 'play_spotify_song', m.group(1).strip()
        m = re.search(r'^play\s+(.+?)(?:\s+song|\s+track)?$', t)
        if m:
            return 'play_spotify_song', m.group(1).strip()
        
        # Play random video/song
        if re.search(r'^play\s+(?:any|random|some)\s+video$', t):
            return 'play_random_video', None
        if re.search(r'^play\s+(?:any|random|some)\s+(?:song|track|music)$', t):
            return 'play_random_song', None

        # Read selected text
        if re.search(r'\b(read (?:this|selection|selected|highlighted))\b', t):
            return 'read_selection', None

        # Calculation
        m = re.search(r'^calculate\s+(.+)$', t)
        if m:
            return 'calculate', m.group(1).strip()

        # Reminders
        m = re.search(r'^remind me to\s+(.+?)\s+(?:in|after)\s+(.+)$', t)
        if m:
            msg = m.group(1).strip()
            dur = self.parse_duration(m.group(2).strip())
            return 'remind', (msg, dur)

        # Memory
        m = re.search(r'^remember(?: that)?\s+(.+)$', t)
        if m:
            return 'remember', m.group(1).strip()
        if re.search(r'\b(what (?:did|do) you remember|list memories|show memories|recall memories)\b', t):
            return 'recall_memories', None

        # System lock/sleep
        if re.search(r'\b(lock (?:computer|screen|pc))\b', t):
            return 'lock_system', None
        if re.search(r'\b(go to sleep|sleep (?:computer|pc)|hibernate)\b', t):
            return 'sleep_system', None

        # Dictation mode
        if re.search(r'\b(dictation (?:on|start)|start dictation|type what i say|enable dictation|dictate)\b', t):
            return 'dictation_start', None
        if re.search(r'\b(dictation (?:off|stop)|stop dictation|disable dictation|exit dictation)\b', t):
            return 'dictation_stop', None

        # Open folders
        m = re.search(r'^(?:open|show)\s+(documents|downloads|pictures|photos|images|music|videos|desktop|notes|jarvis notes|temp|home)\b', t)
        if m:
            return 'open_folder', m.group(1).strip()
        m2 = re.search(r'^(?:open|show)\s+folder\s+(.+)$', t)
        if m2:
            return 'open_folder', m2.group(1).strip()

        # Clipboard actions
        if re.fullmatch(r'(copy|copy that|copy selection|ctrl\+c)', t):
            return 'clipboard_copy', None
        if re.fullmatch(r'(cut|cut selection|ctrl\+x)', t):
            return 'clipboard_cut', None
        if re.fullmatch(r'(paste|paste that|ctrl\+v)', t):
            return 'clipboard_paste', None
        if re.fullmatch(r'(select all|ctrl\+a)', t):
            return 'select_all', None

        # Window management
        if re.search(r'\b(maximize (?:window|this)|go full screen)\b', t):
            return 'window_maximize', None
        if re.search(r'\b(restore (?:window|this)|unmaximize)\b', t):
            return 'window_restore', None
        if re.search(r'\b(switch window|next window)\b', t):
            return 'switch_window_next', None
        if re.search(r'\b(previous window|last window|prev window)\b', t):
            return 'switch_window_prev', None

        # Settings pages
        m3 = re.search(r'^(?:open|show)\s+(?:system\s+)?settings$', t)
        if m3:
            return 'open_settings', 'settings'
        m4 = re.search(r'^(?:open|show)\s+(.+?)\s+settings$', t)
        if m4:
            return 'open_settings', m4.group(1).strip()

        # Wi‑Fi toggles
        if re.search(r'\b(wifi (?:on|enable)|turn on wifi)\b', t):
            return 'wifi_on', None
        if re.search(r'\b(wifi (?:off|disable)|turn off wifi)\b', t):
            return 'wifi_off', None
        if re.search(r'\b(toggle wifi)\b', t):
            return 'wifi_toggle', None

        # Volume controls with amount
        m = re.search(r'\b(volume up|increase volume|raise volume|awaz badhao)\b(?:.*?by\s*(\d+))?', t)
        if m:
            amount = int(m.group(2)) if m.group(2) else 1
            return 'volume_up_amount', amount
        m = re.search(r'\b(volume down|decrease volume|lower volume|awaz kam karo)\b(?:.*?by\s*(\d+))?', t)
        if m:
            amount = int(m.group(2)) if m.group(2) else 1
            return 'volume_down_amount', amount

        # Synonym-based intents
        for intent, keywords in self.intent_synonyms.items():
            for k in keywords:
                if k in t:
                    return intent, None
        return 'unknown', t

    def split_commands(self, text):
        """Split chained commands by connectors like 'and', 'then', 'aur', 'phir'."""
        parts = [p.strip() for p in re.split(r'\s+(?:and|then|aur|phir|fir)\s+', text, flags=re.IGNORECASE) if p.strip()]
        return parts if parts else [text]

    def resolve_app_alias(self, name):
        """Map common app names to executable names (Windows)."""
        t = (name or '').lower().strip()
        aliases = {
            'google chrome': 'chrome',
            'chrome': 'chrome',
            'browser': 'chrome',
            'edge': 'msedge',
            'microsoft edge': 'msedge',
            'notepad': 'notepad',
            'calculator': 'calc',
            'calc': 'calc',
            'cmd': 'cmd',
            'powershell': 'powershell',
            'explorer': 'explorer',
            'file explorer': 'explorer',
            'whatsapp': 'whatsapp',
            'youtube': 'chrome',
            'gmail': 'chrome',
            'spotify': 'spotify',
            'instagram': 'instagram',
            'task manager': 'taskmgr',
            'control panel': 'control',
            'snipping tool': 'snippingtool',
            'screen snip': 'snippingtool',
            'screen clipping': 'snippingtool',
            'settings': 'ms-settings:',
            'system settings': 'ms-settings:',
        }
        for k, exe in aliases.items():
            if k in t:
                return exe
        return name

    def launch_app_windows(self, app_name):
        """Robust Windows app launcher with path, URI, and AppsFolder fallbacks."""
        t = (app_name or '').lower().strip()
        app = self.resolve_app_alias(t)

        # Fast-path for common executables in PATH
        if app in ('chrome','msedge','notepad','calc','cmd','powershell','explorer'):
            return self.execute_command(f'start "" {app}')
        if app in ('taskmgr','control'):
            return self.execute_command(f'start "" {app}')
        if app == 'ms-settings:':
            return self.execute_command('start "" ms-settings:')
        if app == 'snippingtool':
            # Try modern screen clipping first
            if self.execute_command('start "" ms-screenclip:'):
                return True
            # Fallback to SnippingTool.exe if available
            candidates = [
                os.path.join(os.environ.get('WINDIR','C:\\Windows'), 'System32','SnippingTool.exe'),
                os.path.join(os.environ.get('WINDIR','C:\\Windows'), 'SysWOW64','SnippingTool.exe'),
            ]
            for p in candidates:
                if p and os.path.exists(p):
                    return self.execute_command(f'start "" "{p}"')

        # WhatsApp
        if app == 'whatsapp':
            candidates = [
                os.path.join(os.environ.get('LOCALAPPDATA',''), 'WhatsApp', 'WhatsApp.exe'),
                os.path.join('C:\\', 'Program Files', 'WhatsApp', 'WhatsApp.exe'),
                os.path.join(os.environ.get('LOCALAPPDATA',''), 'Microsoft','WindowsApps','WhatsApp.exe'),
            ]
            for p in candidates:
                if p and os.path.exists(p):
                    return self.execute_command(f'start "" "{p}"')
            # URI scheme fallback
            if self.execute_command('start "" "whatsapp:"'):
                return True
            # AppsFolder via PowerShell
            ps = ("powershell -c \"$app = Get-StartApps | Where-Object {$_.Name -like '*WhatsApp*'}; "
                  "if ($app) { Start-Process 'explorer.exe' ('shell:AppsFolder\\' + $app.AppID) }\"")
            if self.execute_command(ps):
                return True
            return False

        # Spotify
        if app == 'spotify':
            candidates = [
                os.path.join(os.environ.get('APPDATA',''), 'Spotify', 'Spotify.exe'),
                os.path.join(os.environ.get('LOCALAPPDATA',''), 'Microsoft','WindowsApps','Spotify.exe'),
            ]
            for p in candidates:
                if p and os.path.exists(p):
                    return self.execute_command(f'start "" "{p}"')
            # URI scheme
            if self.execute_command('start "" "spotify:"'):
                return True
            return self.execute_command('start "" spotify')

        # Instagram
        if app == 'instagram':
            # Try URI scheme or AppsFolder
            if self.execute_command('start "" "instagram:"'):
                return True
            ps = ("powershell -c \"$app = Get-StartApps | Where-Object {$_.Name -like '*Instagram*'}; "
                  "if ($app) { Start-Process 'explorer.exe' ('shell:AppsFolder\\' + $app.AppID) }\"")
            if self.execute_command(ps):
                return True
            return False

        # Default
        return self.execute_command(f'start "" {app}')

    def escape_sendkeys_text(self, s):
        mapping = {
            '^': '{^}',
            '+': '{+}',
            '%': '{%}',
            '~': '{~}',
            '{': '{{}',
            '}': '{}}',
        }
        return ''.join(mapping.get(ch, ch) for ch in s)

    def open_whatsapp_chat(self, name):
        # Ensure WhatsApp is open and focused, then open chat via New Chat overlay
        self.launch_app_windows('whatsapp')
        time.sleep(1.2)
        # Focus WhatsApp via AppActivate to avoid misdirected keystrokes
        self.execute_command(
            "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
            " $p = Get-Process -Name 'WhatsApp' -ErrorAction SilentlyContinue | Select-Object -First 1;"
            " if ($p) { $ws.AppActivate($p.Id) } else { $ws.AppActivate('WhatsApp') };\""
        )
        time.sleep(0.3)
        try:
            pyautogui.FAILSAFE = False
            pyautogui.PAUSE = 0
            # Open New Chat overlay so the search box is always focused
            pyautogui.hotkey('ctrl', 'n')
            time.sleep(0.25)
            pyperclip.copy(name)
            time.sleep(0.05)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(0.25)
            # In the results, select the first match and open
            pyautogui.press('enter')
            time.sleep(0.1)
            # Some versions require an extra confirm
            pyautogui.press('enter')
        except Exception as e:
            print(f"open_whatsapp_chat error: {e}")
            # Fallback: use Ctrl+F to search within chat list
            try:
                pyautogui.hotkey('ctrl', 'f')
                time.sleep(0.2)
                pyautogui.hotkey('ctrl', 'v')
                time.sleep(0.2)
                pyautogui.press('down')
                time.sleep(0.05)
                pyautogui.press('enter')
            except Exception as e2:
                print(f"open_whatsapp_chat fallback error: {e2}")

    def open_whatsapp_nth_chat(self, index):
        # Open the Nth chat using WhatsApp's quick switch overlay for reliability
        self.launch_app_windows('whatsapp')
        time.sleep(1.5)  # Increased wait time for app to fully load
        # Focus WhatsApp with more robust approach
        self.execute_command(
            "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
            " $p = Get-Process -Name 'WhatsApp' -ErrorAction SilentlyContinue | Select-Object -First 1;"
            " if ($p) { $ws.AppActivate($p.Id) } else { $ws.AppActivate('WhatsApp') };\""
        )
        time.sleep(0.5)  # Increased wait time after focus
        
        # More robust implementation with multiple fallback strategies
        try:
            # Ensure automation settings
            pyautogui.FAILSAFE = False
            pyautogui.PAUSE = 0.1  # Slightly increased pause between actions
            
            # First approach: Use direct chat list navigation
            # Press Escape to clear any overlays
            pyautogui.press('esc')
            time.sleep(0.2)
            
            # Make sure we're in the chat list by clicking on the left panel
            screen_width, screen_height = pyautogui.size()
            pyautogui.click(screen_width * 0.15, screen_height * 0.3)  # Click in chat list area
            time.sleep(0.2)
            
            # Move to top of chat list with Home key
            pyautogui.press('home')
            time.sleep(0.2)
            
            # Navigate to the nth chat
            steps = max(0, int(index) - 1)
            for _ in range(steps):
                pyautogui.press('down')
                time.sleep(0.1)  # Increased delay between keypresses
            
            # Open the selected chat
            pyautogui.press('enter')
            return True
            
        except Exception as e:
            print(f"open_whatsapp_nth_chat primary method error: {e}")
            # Fallback: try New Chat overlay with slower navigation
            try:
                pyautogui.hotkey('ctrl', 'n')
                time.sleep(0.4)
                pyautogui.press('tab')
                time.sleep(0.12)
                steps = max(0, int(index) - 1)
                for _ in range(steps):
                    pyautogui.press('down')
                    time.sleep(0.1)
                pyautogui.press('enter')
            except Exception as e2:
                print(f"open_whatsapp_nth_chat fallback error: {e2}")

    def send_enter_active_window(self):
        try:
            time.sleep(0.1)
            pyautogui.press('enter')
            time.sleep(0.05)
        except Exception as e:
            print(f"send_enter_active_window error: {e}")
            # Fallback to PowerShell if needed
            ps = (
                "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
                " $ws.SendKeys('{ENTER}')\""
            )
            self.execute_command(ps)

    def open_nth_search_result(self, query, index=1):
        # Open the Nth search result using DuckDuckGo HTML results to avoid UI automation
        try:
            import urllib.parse, urllib.request, re
            q = urllib.parse.quote_plus(query or '')
            url = f'https://duckduckgo.com/html/?q={q}'
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            html = urllib.request.urlopen(req, timeout=6).read().decode('utf-8', 'ignore')
            # Extract DDG result links; they are of the form /l/?kh=-1&uddg=<encoded>
            rel_links = re.findall(r'href=\"(\\/l\\/\?[^\"]*uddg=[^\"]+)\"', html)
            if not rel_links:
                raise RuntimeError('No results parsed')
            idx = max(1, int(index) if isinstance(index, (int, str)) else 1)
            rel = rel_links[idx - 1] if (idx - 1) < len(rel_links) else rel_links[0]
            full = 'https://duckduckgo.com' + rel
            parsed = urllib.parse.urlparse(full)
            qs = urllib.parse.parse_qs(parsed.query)
            target = qs.get('uddg', [None])[0]
            if target:
                self.execute_command(f'start "" "{target}"')
                return True
        except Exception as e:
            print(f"open_nth_search_result error: {e}")
            try:
                # Fallback: open first result via !ducky
                import urllib.parse
                q = urllib.parse.quote_plus(query or '')
                ducky = f'https://duckduckgo.com/?q=!ducky+{q}'
                self.execute_command(f'start "" "{ducky}"')
                return True
            except Exception as e2:
                print(f"open_nth_search_result fallback error: {e2}")
                return False

    def open_nth_search_result_ddg(self, query, index=1):
        try:
            import urllib.parse, urllib.request, re
            q = urllib.parse.quote_plus(query or '')
            url = f'https://duckduckgo.com/html/?q={q}&ia=web'
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            html = urllib.request.urlopen(req, timeout=8).read().decode('utf-8', 'ignore')
            class_links = re.findall(r'<a[^>]*class=\"result__a\"[^>]*href=\"([^\"]+)\"', html)
            rel_links = class_links or re.findall(r'href=\"(\\/l\\/\?[^\"]*uddg=[^\"]+)\"', html)
            if not rel_links:
                raise RuntimeError('No results parsed')
            idx = max(1, int(index) if isinstance(index, (int, str)) else 1)
            if idx > len(rel_links):
                print(f"Requested index {idx} but only {len(rel_links)} results parsed")
                return False
            rel = rel_links[idx - 1]
            full = rel if rel.startswith('http') else ('https://duckduckgo.com' + rel)
            parsed = urllib.parse.urlparse(full)
            qs = urllib.parse.parse_qs(parsed.query)
            target = qs.get('uddg', [None])[0] if 'uddg' in qs else full
            if target:
                self.execute_command(f'start \"\" \"{target}\"')
                return True
            return False
        except Exception as e:
            print(f"open_nth_search_result_ddg error: {e}")
            return False

    def open_nth_search_result_ui(self, index=1):
        try:
            idx = max(1, int(index) if isinstance(index, (int, str)) else 1)
            # Try to bring a browser with Google results to foreground
            for title in ('Google', 'Google Chrome', 'Chrome', 'Microsoft Edge', 'Edge'):
                try:
                    self.execute_command(f"powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('{title}');\"")
                    time.sleep(0.3)
                    break
                except Exception:
                    pass
            pyautogui.hotkey('ctrl', 'home')
            time.sleep(0.2)
            # Heuristic: Tab into the first search result title, then offset by index
            base_tabs = 10
            per_result_tabs = 6
            total_tabs = base_tabs + (idx - 1) * per_result_tabs
            for _ in range(total_tabs):
                pyautogui.press('tab')
                time.sleep(0.035)
            pyautogui.press('enter')
            return True
        except Exception as e:
            print(f"open_nth_search_result_ui error: {e}")
            return False

    def click_youtube_nth_video(self, index=1):
        try:
            idx = max(1, int(index) if isinstance(index, (int, str)) else 1)
            # Try to bring YouTube to foreground
            try:
                self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('YouTube');\"")
                time.sleep(0.3)
            except Exception:
                # Fallback: activate browser window
                self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('Chrome');\"")
                time.sleep(0.3)
            # Strategy A: tab to video titles
            pyautogui.hotkey('ctrl', 'home')
            time.sleep(0.2)
            base_tabs = 8
            step_tabs = 6
            presses = base_tabs + (idx - 1) * step_tabs
            pyautogui.press('tab', presses=presses, interval=0.08)
            time.sleep(0.1)
            pyautogui.press('enter')
            return True
        except Exception as e:
            print(f"click_youtube_nth_video tab strategy error: {e}")
            try:
                # Strategy B: mouse heuristic click roughly where list items appear
                screen_w, screen_h = pyautogui.size()
                x = int(screen_w * 0.30)
                y_start = int(screen_h * 0.28)
                y_step = int(screen_h * 0.18)
                y = y_start + (max(0, idx - 1) * y_step)
                pyautogui.scroll(2000)
                time.sleep(0.2)
                pyautogui.moveTo(x, y, duration=0.15)
                pyautogui.click()
                return True
            except Exception as e2:
                print(f"click_youtube_nth_video mouse strategy error: {e2}")
                return False

    def scroll_active_window(self, direction='down', amount=600):
        try:
            amt = abs(int(amount)) if amount else 600
            
            # Enhanced scrolling with multiple methods for better reliability
            if direction.lower() in ('up', 'down'):
                # Vertical scrolling
                scroll_amt = amt if direction.lower() == 'up' else -amt
                
                # Method 1: PyAutoGUI scroll
                pyautogui.scroll(scroll_amt)
                
                # Method 2: Keyboard arrow keys as backup
                key = 'up' if direction.lower() == 'up' else 'down'
                for _ in range(min(10, amt // 60)):  # Limit to reasonable number of presses
                    pyautogui.press(key)
                    time.sleep(0.05)
                    
            elif direction.lower() in ('left', 'right'):
                # Horizontal scrolling
                key = 'left' if direction.lower() == 'left' else 'right'
                
                # Method 1: Keyboard with shift for horizontal scroll
                for _ in range(min(10, amt // 60)):  # Limit to reasonable number of presses
                    pyautogui.hotkey('shift', key)
                    time.sleep(0.05)
                
                # Method 2: Arrow keys with horizontal scroll modifier
                ps = (
                    f"powershell -c \"$ws = New-Object -ComObject WScript.Shell; "
                    f"for ($i=0; $i -lt {min(10, amt // 60)}; $i++) {{ "
                    f"$ws.SendKeys('{{{key}}}'); Start-Sleep -Milliseconds 50; }}\""
                )
                self.execute_command(ps)
                
            return True
        except Exception as e:
            print(f"Scroll error: {e}")
            # Fallback using PowerShell
            try:
                key = ''
                if direction.lower() == 'up': key = '{UP}'
                elif direction.lower() == 'down': key = '{DOWN}'
                elif direction.lower() == 'left': key = '{LEFT}'
                elif direction.lower() == 'right': key = '{RIGHT}'
                
                if key:
                    ps = (
                        f"powershell -c \"$ws = New-Object -ComObject WScript.Shell; "
                        f"for ($i=0; $i -lt 10; $i++) {{ "
                        f"$ws.SendKeys('{key}'); Start-Sleep -Milliseconds 50; }}\""
                    )
                    self.execute_command(ps)
                    return True
            except Exception as e2:
                print(f"Scroll fallback error: {e2}")
            return False
            
    def click_link(self, link_text=None):
        """Click on a link with the given text or the first visible link if none specified"""
        try:
            # First try to find link by pressing Tab to cycle through clickable elements
            if not link_text:
                # Press Tab a few times to find clickable elements
                for _ in range(5):
                    pyautogui.press('tab')
                    time.sleep(0.2)
                pyautogui.press('enter')
                return True
                
            # If link text is provided, try to find it using browser's find functionality
            pyautogui.hotkey('ctrl', 'f')  # Open find dialog
            time.sleep(0.2)
            pyperclip.copy(link_text)
            pyautogui.hotkey('ctrl', 'v')  # Paste search text
            time.sleep(0.3)
            pyautogui.press('escape')  # Close find dialog
            time.sleep(0.1)
            pyautogui.press('enter')  # Click on the highlighted link
            
            return True
        except Exception as e:
            print(f"Click link error: {e}")
            return False

    def close_all_windows(self):
        ps = (
            "powershell -c \"$procs = Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.ProcessName -notin @('explorer','ShellExperienceHost','SearchUI') };"
            " foreach ($p in $procs) { try { $null = $p.CloseMainWindow() } catch {} }\""
        )
        self.execute_command(ps)

    def close_current_window(self):
        try:
            pyautogui.hotkey('alt', 'f4')
        except Exception as e:
            print(f"close_current_window error: {e}")
            ps = ("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $ws.SendKeys('%{F4}')\"")
            self.execute_command(ps)

    def snap_window(self, side='left'):
        try:
            if side.lower() == 'right':
                pyautogui.hotkey('win', 'right')
            else:
                pyautogui.hotkey('win', 'left')
            return True
        except Exception as e:
            print(f"snap_window error: {e}")
            return False

    def take_screenshot(self):
        ts = time.strftime('%Y%m%d-%H%M%S')
        pictures_dir = os.path.join(self.home_dir, 'Pictures')
        try:
            os.makedirs(pictures_dir, exist_ok=True)
        except Exception:
            pictures_dir = self.downloads_dir
        file_path = os.path.join(pictures_dir, f'jarvis-screenshot-{ts}.png')
        try:
            img = pyautogui.screenshot()
            img.save(file_path)
            return file_path
        except Exception as e:
            print(f"screenshot error: {e}")
            return None

    def send_media_key(self, vk_code):
        try:
            KEYEVENTF_KEYUP = 0x0002
            user32 = ctypes.windll.user32
            user32.keybd_event(vk_code, 0, 0, 0)
            time.sleep(0.05)
            user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
            return True
        except Exception as e:
            print(f"media key error: {e}")
            return False

    def send_appcommand(self, appcommand):
        try:
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            WM_APPCOMMAND = 0x0319
            user32.SendMessageW(hwnd, WM_APPCOMMAND, 0, appcommand << 16)
            return True
        except Exception as e:
            print(f"appcommand error: {e}")
            return False

    def media_play_pause(self):
        return self.send_media_key(0xB3)  # VK_MEDIA_PLAY_PAUSE

    def media_next_track(self):
        return self.send_media_key(0xB0)  # VK_MEDIA_NEXT_TRACK

    def media_prev_track(self):
        return self.send_media_key(0xB1)  # VK_MEDIA_PREV_TRACK

    def media_stop(self):
        return self.send_media_key(0xB2)  # VK_MEDIA_STOP

    def media_play(self):
        # Try explicit play via WM_APPCOMMAND; fallback to VK toggle
        return self.send_appcommand(46) or self.send_media_key(0xB3)

    def media_pause(self):
        # Try explicit pause via WM_APPCOMMAND; fallback to VK toggle
        return self.send_appcommand(47) or self.send_media_key(0xB3)

    def media_restart(self):
        try:
            # Try double-prev then next to ensure restart across players
            self.send_media_key(0xB1)  # prev
            time.sleep(0.15)
            self.send_media_key(0xB1)  # prev again
            time.sleep(0.15)
            self.send_media_key(0xB0)  # next
            return True
        except Exception as e:
            print(f"media_restart error: {e}")
            # Fallback: single prev
            self.send_media_key(0xB1)
            return True

    def volume_up(self):
        return self.send_media_key(0xAF)  # VK_VOLUME_UP

    def volume_down(self):
        return self.send_media_key(0xAE)  # VK_VOLUME_DOWN

    def volume_mute(self):
        return self.send_media_key(0xAD)  # VK_VOLUME_MUTE

    def volume_up_amount(self, amount=1):
        """Increase volume by specified amount via repeated key presses"""
        for _ in range(amount):
            self.send_media_key(0xAF)  # VK_VOLUME_UP
            time.sleep(0.05)  # Small delay between key presses
        return True

    def volume_down_amount(self, amount=1):
        """Decrease volume by specified amount via repeated key presses"""
        for _ in range(amount):
            self.send_media_key(0xAE)  # VK_VOLUME_DOWN
            time.sleep(0.05)  # Small delay between key presses
        return True

    def read_selection(self):
        try:
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.1)
            text = pyperclip.paste() or ''
            return text.strip()
        except Exception as e:
            print(f"read_selection error: {e}")
            return ''

    def insert_emoji(self, name):
        try:
            key = (name or '').strip().lower()
            synonyms = {
                'smile': ['smile','smiley','happy'],
                'grin': ['grin','big smile'],
                'wink': ['wink'],
                'laugh': ['laugh','lol'],
                'cry': ['cry','tears'],
                'sad': ['sad','frown'],
                'heart': ['heart','love'],
                'thumbs_up': ['thumbs up','like','good'],
                'thumbs_down': ['thumbs down','dislike','bad'],
                'fire': ['fire','lit'],
                'star': ['star'],
                'check': ['check','tick'],
                'cross': ['cross','x','wrong'],
                'party': ['party','tada','celebrate'],
                'clap': ['clap','applause'],
                'pray': ['pray','namaste','thanks'],
                'rocket': ['rocket'],
                'muscle': ['muscle','biceps','strong'],
                'ok': ['ok','okay'],
                'kiss': ['kiss'],
                'poop': ['poop'],
                '100': ['100','hundred'],
                'eyes': ['eyes','look'],
                'thinking': ['thinking','hmm']
            }
            for k, vals in synonyms.items():
                if key in vals:
                    key = k
                    break
            emoji_map = {
                'smile': '🙂',
                'grin': '😁',
                'wink': '😉',
                'laugh': '😂',
                'cry': '😢',
                'sad': '☹️',
                'heart': '❤️',
                'thumbs_up': '👍',
                'thumbs_down': '👎',
                'fire': '🔥',
                'star': '⭐',
                'check': '✔️',
                'cross': '❌',
                'party': '🎉',
                'clap': '👏',
                'pray': '🙏',
                'rocket': '🚀',
                'muscle': '💪',
                'ok': '👌',
                'kiss': '😘',
                'poop': '💩',
                '100': '💯',
                'eyes': '👀',
                'thinking': '🤔'
            }
            emoji_char = emoji_map.get(key)
            if not emoji_char:
                # Try direct if user said actual emoji name
                emoji_char = emoji_map.get(key.replace(' ','_'))
            if not emoji_char:
                self.speak("I couldn't find that emoji.")
                return False
            pyperclip.copy(emoji_char)
            time.sleep(0.1)
            pyautogui.hotkey('ctrl', 'v')
            return True
        except Exception as e:
            print(f"insert_emoji error: {e}")
            return False

    def start_dictation(self):
        try:
            if self.dictating:
                self.speak("Dictation is already on.")
                return
            self.dictation_stop_event = threading.Event()
            self.dictating = True
            self.dictation_thread = threading.Thread(target=self.dictation_loop, daemon=True)
            self.dictation_thread.start()
            self.speak("Dictation started. I will type what you say.")
        except Exception as e:
            print(f"start_dictation error: {e}")

    def stop_dictation(self):
        try:
            if not self.dictating:
                self.speak("Dictation is not running.")
                return
            if self.dictation_stop_event:
                self.dictation_stop_event.set()
            self.dictating = False
            if self.dictation_thread and self.dictation_thread.is_alive():
                self.dictation_thread.join(timeout=0.1)
            self.speak("Dictation stopped.")
        except Exception as e:
            print(f"stop_dictation error: {e}")

    def dictation_loop(self):
        punctuation = {
            'comma': ',',
            'period': '.',
            'full stop': '.',
            'question mark': '?',
            'exclamation point': '!',
            'exclamation mark': '!',
            'colon': ':',
            'semicolon': ';',
            'dash': '-',
            'hyphen': '-',
            'ellipsis': '...',
            'quote': '"',
            'double quote': '"',
            'single quote': "'"
        }
        stop_phrases = [
            'stop dictation', 'dictation off', 'exit dictation', 'disable dictation',
            'quit dictation'
        ]
        while self.dictating and self.dictation_stop_event and not self.dictation_stop_event.is_set():
            text = self.listen()
            if not text:
                continue
            t = text.strip().lower()
            if t in stop_phrases or re.search(r'\b(stop dictation|dictation off|exit dictation)\b', t):
                self.dictating = False
                self.speak("Stopping dictation.")
                break
            if re.search(r'\b(new line|newline|line break|press enter)\b', t):
                try:
                    self.send_enter_active_window()
                except Exception as e:
                    print(f"dictation enter error: {e}")
                continue
            typed = text
            for k, v in punctuation.items():
                try:
                    typed = re.sub(rf'\\b{re.escape(k)}\\b', v, typed, flags=re.IGNORECASE)
                except Exception:
                    pass
            try:
                self.type_in_active_window(typed + ' ')
            except Exception as e:
                print(f"dictation type error: {e}")
                try:
                    pyperclip.copy(typed + ' ')
                    pyautogui.hotkey('ctrl', 'v')
                except Exception as ex:
                    print(f"dictation paste fallback error: {ex}")
            time.sleep(0.1)
        self.dictating = False

    def open_settings_page(self, page: str | None) -> bool:
        mapping = {
            'settings': 'ms-settings:',
            'system': 'ms-settings:about',
            'display': 'ms-settings:display',
            'sound': 'ms-settings:sound',
            'notifications': 'ms-settings:notifications',
            'power': 'ms-settings:powersleep',
            'battery': 'ms-settings:batterysaver',
            'network': 'ms-settings:network',
            'wifi': 'ms-settings:network-wifi',
            'bluetooth': 'ms-settings:bluetooth',
            'storage': 'ms-settings:storagesense',
            'privacy': 'ms-settings:privacy',
            'update': 'ms-settings:windowsupdate',
            'apps': 'ms-settings:appsfeatures',
            'personalization': 'ms-settings:personalization',
            'language': 'ms-settings:regionlanguage',
            'region': 'ms-settings:regionlanguage',
            'taskbar': 'ms-settings:taskbar'
        }
        uri = 'ms-settings:'
        try:
            key = (page or '').lower().strip()
            for k in mapping:
                if k in key:
                    uri = mapping[k]
                    break
            self.execute_command(f'start "" {uri}')
            return True
        except Exception as e:
            print(f"open_settings_page error: {e}")
            return False

    def open_folder(self, name: str) -> bool:
        try:
            path = self.resolve_path(name)
            if not path:
                return False
            if not os.path.exists(path):
                try:
                    os.makedirs(path, exist_ok=True)
                except Exception:
                    pass
            self.execute_command(f'start "" "{path}"')
            return True
        except Exception as e:
            print(f"open_folder error: {e}")
            return False

    def copy_selection(self) -> bool:
        try:
            pyautogui.hotkey('ctrl', 'c')
            return True
        except Exception as e:
            print(f"copy_selection error: {e}")
            return False

    def cut_selection(self) -> bool:
        try:
            pyautogui.hotkey('ctrl', 'x')
            return True
        except Exception as e:
            print(f"cut_selection error: {e}")
            return False

    def paste_clipboard(self) -> bool:
        try:
            pyautogui.hotkey('ctrl', 'v')
            return True
        except Exception as e:
            print(f"paste_clipboard error: {e}")
            return False

    def select_all(self) -> bool:
        try:
            pyautogui.hotkey('ctrl', 'a')
            return True
        except Exception as e:
            print(f"select_all error: {e}")
            return False

    def window_maximize(self) -> bool:
        try:
            pyautogui.hotkey('win', 'up')
            return True
        except Exception as e:
            print(f"window_maximize error: {e}")
            return False

    def window_restore(self) -> bool:
        try:
            # restore from maximized
            pyautogui.hotkey('win', 'down')
            time.sleep(0.05)
            return True
        except Exception as e:
            print(f"window_restore error: {e}")
            return False

    def switch_window_next(self) -> bool:
        try:
            pyautogui.hotkey('alt', 'tab')
            return True
        except Exception as e:
            print(f"switch_window_next error: {e}")
            return False

    def switch_window_prev(self) -> bool:
        try:
            pyautogui.hotkey('alt', 'shift', 'tab')
            return True
        except Exception as e:
            print(f"switch_window_prev error: {e}")
            return False

    def wifi_toggle(self, enable: bool | None) -> bool:
        try:
            if not self.is_admin():
                # Without elevation, open Wi‑Fi settings so user can toggle manually.
                self.execute_command('start "" ms-settings:network-wifi')
                self.speak("Opening Wi‑Fi settings. I need admin rights to toggle.")
                return False
            if enable is None:
                # Try disabling then enabling quickly as a toggle; if fails, open settings.
                cmd_disable = 'powershell -c "$adapters = Get-NetAdapter | Where-Object { $_.Name -match \"Wi-Fi|WLAN|Wireless\" -or $_.InterfaceDescription -match \"Wi-Fi|Wireless\" }; foreach ($a in $adapters) { try { Disable-NetAdapter -Name $a.Name -Confirm:$false } catch {} }"'
                cmd_enable = 'powershell -c "$adapters = Get-NetAdapter | Where-Object { $_.Name -match \"Wi-Fi|WLAN|Wireless\" -or $_.InterfaceDescription -match \"Wi-Fi|Wireless\" }; foreach ($a in $adapters) { try { Enable-NetAdapter -Name $a.Name -Confirm:$false } catch {} }"'
                ok1 = self.run_as_admin(cmd_disable)
                time.sleep(0.5)
                ok2 = self.run_as_admin(cmd_enable)
                return bool(ok1 and ok2)
            elif enable:
                cmd = 'powershell -c "$adapters = Get-NetAdapter | Where-Object { $_.Name -match \"Wi-Fi|WLAN|Wireless\" -or $_.InterfaceDescription -match \"Wi-Fi|Wireless\" }; foreach ($a in $adapters) { try { Enable-NetAdapter -Name $a.Name -Confirm:$false } catch {} }"'
                ok = self.run_as_admin(cmd)
                if not ok:
                    ok = self.run_as_admin('netsh interface set interface name=\"Wi-Fi\" admin=enabled')
                return bool(ok)
            else:
                cmd = 'powershell -c "$adapters = Get-NetAdapter | Where-Object { $_.Name -match \"Wi-Fi|WLAN|Wireless\" -or $_.InterfaceDescription -match \"Wi-Fi|Wireless\" }; foreach ($a in $adapters) { try { Disable-NetAdapter -Name $a.Name -Confirm:$false } catch {} }"'
                ok = self.run_as_admin(cmd)
                if not ok:
                    ok = self.run_as_admin('netsh interface set interface name=\"Wi-Fi\" admin=disabled')
                return bool(ok)
        except Exception as e:
            print(f"wifi_toggle error: {e}")
            try:
                self.execute_command('start "" ms-settings:network-wifi')
            except Exception:
                pass
            return False

    def calculate_expr(self, expr):
        try:
            safe = re.sub(r"[^0-9\+\-\*/\(\)\.\^%\s]", "", expr)
            safe = safe.replace('^', '**')
            result = eval(safe, {"__builtins__": None}, {})
            return result
        except Exception as e:
            print(f"calculate error: {e}")
            return None

    def remember(self, text):
        try:
            mem_file = os.path.join(self.home_dir, 'Documents', 'jarvis-memory.txt')
            os.makedirs(os.path.dirname(mem_file), exist_ok=True)
            with open(mem_file, 'a', encoding='utf-8') as f:
                ts = time.strftime('%Y-%m-%d %H:%M:%S')
                f.write(f"[{ts}] {text}\n")
            return mem_file
        except Exception as e:
            print(f"remember error: {e}")
            return None

    def recall_memories(self, count=5):
        mem_file = os.path.join(self.home_dir, 'Documents', 'jarvis-memory.txt')
        try:
            if not os.path.exists(mem_file):
                return []
            with open(mem_file, 'r', encoding='utf-8') as f:
                lines = [ln.strip() for ln in f.readlines() if ln.strip()]
            return lines[-count:]
        except Exception as e:
            print(f"recall error: {e}")
            return []

    # ---- Personal Profile Helpers ----
    def infer_full_name(self):
        try:
            # Prefer the user directory name as display name (e.g., 'Jayant Tyagi')
            base = os.path.basename(self.home_dir).strip()
            if base:
                return base
            import getpass
            return getpass.getuser()
        except Exception:
            return os.environ.get('UserName') or ''

    def load_profile(self):
        try:
            if os.path.exists(self.profile_path):
                with open(self.profile_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"load_profile error: {e}")
        # Default profile
        prof = {
            'name': self.infer_full_name(),
            'username': os.environ.get('UserName') or '',
            'email': None,
            'phone': None,
            'age': None,
            'address': None
        }
        # Try to persist immediately
        try:
            with open(self.profile_path, 'w', encoding='utf-8') as f:
                json.dump(prof, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"save default profile error: {e}")
        return prof

    def save_profile(self):
        try:
            with open(self.profile_path, 'w', encoding='utf-8') as f:
                json.dump(self.profile, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"save_profile error: {e}")
            return False

    def load_openai_config(self):
        """Load OpenAI API key from profile.json if available."""
        try:
            profile_path = getattr(self, 'profile_path', os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json"))
            if os.path.exists(profile_path):
                with open(profile_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    key = data.get('openai_api_key')
                    if key:
                        self.openai_api_key = key
                        return True
        except Exception as e:
            print(f"load_openai_config error: {e}")
        return False

    def get_profile_value(self, key):
        return (self.profile or {}).get(key)

    def set_profile_value(self, key, value):
        if not isinstance(key, str):
            return False
        self.profile[key] = value
        return self.save_profile()

    def type_in_active_window(self, text):
        try:
            pyperclip.copy(text)
            time.sleep(0.05)
            pyautogui.PAUSE = 0
            pyautogui.hotkey('ctrl', 'v')
        except Exception as e:
            print(f"type_in_active_window error: {e}")
            # Fallback to PowerShell clipboard + paste
            safe = text.replace("'", "''")
            ps = (
                "powershell -c \""
                f"Set-Clipboard -Value '{safe}';"
                " $ws = New-Object -ComObject WScript.Shell;"
                " Start-Sleep -Milliseconds 100; $ws.SendKeys('^v')\""
            )
            self.execute_command(ps)

    def type_in_notepad(self, text):
        self.launch_app_windows('notepad')
        time.sleep(0.8)
        # Focus Notepad
        self.execute_command(
            "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
            " $p = Get-Process -Name 'notepad' -ErrorAction SilentlyContinue | Select-Object -First 1;"
            " if ($p) { $ws.AppActivate($p.Id) } else { $ws.AppActivate('Notepad') };\""
        )
        try:
            pyperclip.copy(text)
            time.sleep(0.05)
            pyautogui.hotkey('ctrl', 'v')
        except Exception as e:
            print(f"type_in_notepad error: {e}")
            safe = text.replace("'", "''")
            ps = (
                "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
                " Start-Sleep -Milliseconds 100;"
                f" Set-Clipboard -Value '{safe}'; Start-Sleep -Milliseconds 80; $ws.SendKeys('^v')\""
            )
            self.execute_command(ps)

    def open_instagram_dm(self, name=None):
        # Prefer web inbox for reliability; requires logged-in browser
        url = 'https://www.instagram.com/direct/inbox/'
        try:
            self.execute_command(f'start "" "{url}"')
        except Exception:
            pass
        if name:
            safe_name = self.escape_sendkeys_text(name).replace("'", "''")
            ps = (
                "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
                " $null = $ws.AppActivate('Chrome'); Start-Sleep -Milliseconds 1200;"
                " $ws.SendKeys('^f'); Start-Sleep -Milliseconds 300;"
                f" $ws.SendKeys('{safe_name}');\""
            )
            self.execute_command(ps)

    def open_camera_app(self):
        try:
            self.execute_command('start "" microsoft.windows.camera:')
            time.sleep(0.8)
            # Try to focus Camera window
            self.execute_command(
                "powershell -c \"$ws = New-Object -ComObject WScript.Shell; $ws.AppActivate('Camera');\""
            )
        except Exception as e:
            print(f"open_camera_app error: {e}")

    def start_camera_preview(self):
        # Start a simple preview window using OpenCV if available; else open Camera app
        if not self.cv2_available:
            self.open_camera_app()
            return True
        if self.camera_running:
            return True
        self.camera_running = True
        def cam_loop():
            current_index = self.camera_index
            cap = cv2.VideoCapture(current_index, cv2.CAP_DSHOW)
            if not cap.isOpened():
                print('Camera open failed')
                self.camera_running = False
                return
            while self.camera_running:
                ret, frame = cap.read()
                if not ret:
                    break
                self.last_frame = frame
                try:
                    cv2.imshow('Jarvis Camera', frame)
                except Exception as e:
                    print(f'cv2 imshow error: {e}')
                _ = cv2.waitKey(1) & 0xFF
                if self.camera_index != current_index:
                    cap.release()
                    current_index = self.camera_index
                    cap = cv2.VideoCapture(current_index, cv2.CAP_DSHOW)
                    if not cap.isOpened():
                        break
            cap.release()
            try:
                cv2.destroyAllWindows()
            except Exception:
                pass
            self.camera_running = False
        self.camera_thread = threading.Thread(target=cam_loop, daemon=True)
        self.camera_thread.start()
        return True

    def stop_camera_preview(self):
        self.camera_running = False
        time.sleep(0.2)
        if self.cv2_available:
            try:
                cv2.destroyAllWindows()
            except Exception:
                pass

    def flip_camera(self):
        # Toggle between camera indices when preview is running; fallback to Camera app
        if self.cv2_available and self.camera_running:
            self.camera_index = 1 if self.camera_index == 0 else 0
            return True
        # Fallback: attempt switching camera in Camera app UI
        self.open_camera_app()
        time.sleep(0.6)
        try:
            pyautogui.press('tab', presses=5, interval=0.15)
            pyautogui.press('enter')
            return True
        except Exception as e:
            print(f'flip_camera fallback error: {e}')
            return False

    def take_picture(self):
        ts = time.strftime('%Y%m%d-%H%M%S')
        pictures_dir = os.path.join(self.home_dir, 'Pictures')
        try:
            os.makedirs(pictures_dir, exist_ok=True)
        except Exception:
            pictures_dir = self.downloads_dir
        file_path = os.path.join(pictures_dir, f'jarvis-photo-{ts}.jpg')
        if self.cv2_available and self.camera_running and self.last_frame is not None:
            try:
                cv2.imwrite(file_path, self.last_frame)
                return file_path
            except Exception as e:
                print(f'cv2 write error: {e}')
        # Fallback: use Camera app and press space to capture
        self.open_camera_app()
        time.sleep(1.0)
        try:
            pyautogui.press('space')
        except Exception as e:
            print(f'camera app capture error: {e}')
        return file_path

    def take_picture_after(self, seconds):
        def delayed():
            try:
                wait_s = max(0, int(seconds))
            except Exception:
                wait_s = 0
            time.sleep(wait_s)
            p = self.take_picture()
            if p:
                print(f'Photo saved: {p}')
        threading.Thread(target=delayed, daemon=True).start()
        return True

    def increase_brightness(self, step=10):
        ps = ("powershell -c \"$b = (Get-WmiObject -Namespace root\\wmi -Class WmiMonitorBrightness).CurrentBrightness;"
              " $m = Get-WmiObject -Namespace root\\wmi -Class WmiMonitorBrightnessMethods;"
              f" $new=[Math]::Min(100, $b + {int(step)}); $m.WmiSetBrightness(1, $new)\"")
        self.execute_command(ps)

    def decrease_brightness(self, step=10):
        ps = ("powershell -c \"$b = (Get-WmiObject -Namespace root\\wmi -Class WmiMonitorBrightness).CurrentBrightness;"
              " $m = Get-WmiObject -Namespace root\\wmi -Class WmiMonitorBrightnessMethods;"
              f" $new=[Math]::Max(0, $b - {int(step)}); $m.WmiSetBrightness(1, $new)\"")
        self.execute_command(ps)

    def set_brightness(self, level):
        try:
            level = max(0, min(100, int(level)))
        except Exception:
            return False
        ps = ("powershell -c \"$m = Get-WmiObject -Namespace root\\wmi -Class WmiMonitorBrightnessMethods;"
              f" $m.WmiSetBrightness(1, {int(level)})\"")
        return self.execute_command(ps)

    def process_command(self, command):
        """Process voice commands with intents, support chained segments."""
        # Add command to history
        self.command_history.append(command)
        
        segments = self.split_commands(command)
        try:
            for segment in segments:
                intent, arg = self.parse_intent(segment)
                
                if intent == 'deactivate':
                    self.speak("Deactivating Jarvis. Goodbye.")
                    print("Deactivating Jarvis...")
                    time.sleep(1)
                    sys.exit(0)  # Exit the program cleanly
                elif intent == 'greet':
                    self.speak("At your service. How may I assist?")
                elif intent == 'time':
                    current_time = time.strftime("%I:%M %p")
                    self.speak(f"The current time is {current_time}")
                elif intent == 'date':
                    current_date = time.strftime("%B %d, %Y")
                    self.speak(f"Today is {current_date}")
                elif intent == 'shutdown':
                    self.speak("Initiating system shutdown in 60 seconds. Say 'cancel shutdown' to abort.")
                    self.execute_command("shutdown /s /t 60")
                elif intent == 'restart':
                    self.speak("Initiating system restart in 60 seconds. Say 'cancel shutdown' to abort.")
                    self.execute_command("shutdown /r /t 60")
                elif intent == 'cancel_shutdown':
                    self.speak("Cancelling scheduled shutdown")
                    self.execute_command("shutdown /a")
                elif intent == 'open_app' and arg:
                    target = arg
                    self.speak(f"Opening {target}")
                    ok = self.launch_app_windows(target)
                    if not ok:
                        self.speak("I couldn't open it. It may not be installed.")
                elif intent == 'read_screen' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        self.screen_reader.read_screen()
                    else:
                        self.speak("Screen reading is not available")
                elif intent == 'read_screen_region' and arg and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        self.screen_reader.read_screen(region=arg)
                    else:
                        self.speak("Screen reading is not available")
                elif intent == 'read_highlighted' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        self.screen_reader.read_highlighted()
                    else:
                        self.speak("Screen reading is not available")
                elif intent == 'answer_question' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        loc = arg if arg else 'screen'
                        self.screen_reader.answer_question(location=loc)
                    else:
                        self.speak("Screen reading is not available")
                elif intent == 'code_solution' and arg and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        self.screen_reader.code_solution(language=arg)
                    else:
                        self.speak("Code generation is not available")
                elif intent == 'memorize_selection' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        if self.gui:
                            self.gui.signals.command_processed.emit("Memorizing selected text...")
                        self.screen_reader.capture_and_memorize_selection()
                    else:
                        self.speak("Selection memorization is not available")
                elif intent == 'type_memorized' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        if self.gui:
                            self.gui.signals.command_processed.emit("Typing memorized content...")
                        self.screen_reader.type_memorized_text(delay_between_lines=0.3)
                    else:
                        self.speak("Text typing is not available")
                elif intent == 'type_memorized_fast' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        if self.gui:
                            self.gui.signals.command_processed.emit("Typing memorized content (fast)...")
                        self.screen_reader.type_memorized_text(delay_between_lines=0.1)
                    else:
                        self.speak("Text typing is not available")
                elif intent == 'type_memorized_slow' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        if self.gui:
                            self.gui.signals.command_processed.emit("Typing memorized content (slow)...")
                        self.screen_reader.type_memorized_text(delay_between_lines=0.7)
                    else:
                        self.speak("Text typing is not available")
                elif intent == 'memory_status' and SCREEN_READING_ENABLED:
                    if self.screen_reader:
                        self.screen_reader.get_memory_status()
                    else:
                        self.speak("Memory status is not available")
                elif intent == 'open_chat_app' and arg:
                    name, app = arg
                    app = (app or '').lower()
                    if app == 'whatsapp':
                        self.speak(f"Opening WhatsApp chat with {name}")
                        self.open_whatsapp_chat(name)
                    elif app == 'instagram':
                        self.speak(f"Opening Instagram DM with {name}")
                        self.open_instagram_dm(name)
                    else:
                        self.speak("I can't open chat in that app yet.")
                elif intent == 'open_chat' and arg:
                    name, app = arg
                    used_app = (app or 'whatsapp').lower()
                    if used_app == 'whatsapp':
                        self.speak(f"Opening WhatsApp chat with {name}")
                        self.open_whatsapp_chat(name)
                    elif used_app == 'instagram':
                        self.speak(f"Opening Instagram DM with {name}")
                        self.open_instagram_dm(name)
                    else:
                        self.speak("I can't open chat in that app yet.")
                elif intent == 'type_message_app' and arg:
                    app, name, msg = arg
                    app = (app or '').lower()
                    if app == 'whatsapp':
                        self.speak(f"Typing your message to {name} in WhatsApp")
                        self.open_whatsapp_chat(name)
                        time.sleep(0.6)
                        self.type_in_active_window(msg)
                    elif app == 'instagram':
                        self.speak(f"Typing your message to {name} in Instagram")
                        self.open_instagram_dm(name)
                        time.sleep(1.0)
                        self.type_in_active_window(msg)
                    else:
                        self.speak("I can't type in that app yet.")
                elif intent == 'type_in_notepad' and arg:
                    self.speak("Typing in Notepad")
                    self.type_in_notepad(arg)
                elif intent == 'type_text' and arg:
                    self.speak("Typing it")
                    self.type_in_active_window(arg)
                elif intent == 'send_message':
                    self.speak("Sending")
                    self.send_enter_active_window()
                elif intent == 'open_nth_chat' and arg:
                    idx, app = arg
                    if not app or app == 'whatsapp':
                        ord_names = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth'}
                        self.speak(f"Opening {ord_names.get(idx, str(idx)+'th')} chat in WhatsApp")
                        self.open_whatsapp_nth_chat(idx)
                    elif app == 'instagram':
                        self.speak("Opening a specific chat in Instagram is limited. I'll try to open DMs.")
                        self.open_instagram_dm()
                elif intent == 'scroll' and arg:
                    direction, amount = arg
                    if self.scroll_active_window(direction, amount or 600):
                        self.speak(f"Scrolling {direction}")
                    else:
                        self.speak("I couldn't scroll the window")
                elif intent == 'close_all_windows':
                    self.speak("Closing all windows")
                    self.close_all_windows()
                elif intent == 'delete_file' and arg:
                    path = self.resolve_path(arg)
                    try:
                        os.remove(path)
                        self.speak("File deleted")
                    except Exception as e:
                        print(f"Delete error: {e}")
                        self.speak("I couldn't delete the file")
                elif intent == 'open_incognito':
                    url = arg
                    self.speak("Opening Chrome in incognito mode")
                    try:
                        if url:
                            if not re.match(r'^https?://', url):
                                url = 'https://' + url
                            self.execute_command(f'start "" chrome --incognito "{url}"')
                        else:
                            self.execute_command('start "" chrome --incognito')
                    except Exception as e:
                        print(f"Error opening incognito: {e}")
                        self.speak("I couldn't open incognito mode")
                elif intent == 'new_tab':
                    self.speak("Opening a new tab in Chrome")
                    try:
                        self.execute_command('start "" chrome "about:blank"')
                    except Exception as e:
                        print(f"Error opening new tab: {e}")
                        self.speak("I couldn't open a new tab")
                elif intent == 'new_window':
                    target = arg
                    self.speak("Opening a new Chrome window")
                    try:
                        if target:
                            if not re.match(r'^https?://', target) and re.search(r'\b\w+\.(com|net|org|in|io)\b', target):
                                target = 'https://' + target
                            if target.startswith('http'):
                                self.execute_command(f'start "" chrome --new-window "{target}"')
                            else:
                                self.execute_command('start "" chrome --new-window')
                        else:
                            self.execute_command('start "" chrome --new-window')
                    except Exception as e:
                        print(f"Error opening new window: {e}")
                        self.speak("I couldn't open a new window")
                elif intent == 'open_website' and arg:
                    url = arg
                    # Ensure scheme
                    if not re.match(r'^https?://', url):
                        url = 'https://' + url
                    self.speak(f"Opening {url}")
                    try:
                        webbrowser.open(url)
                    except Exception:
                        self.execute_command(f'start "" "{url}"')
                elif intent == 'open_nth_result' and arg:
                    idx = int(arg) if isinstance(arg, (int, str)) else 1
                    # Prefer visible page interaction
                    ok = self.open_nth_search_result_ui(idx)
                    if ok:
                        self.speak(f"Opening result {idx}")
                    else:
                        q = getattr(self, 'last_search_query', None)
                        if q:
                            ok2 = self.open_nth_search_result_ddg(q, idx)
                            if ok2:
                                self.speak(f"Opening result {idx}")
                            else:
                                self.speak("I couldn't open that result")
                        else:
                            self.speak("I need a search query first. Say 'search <query>' then 'open first result'.")
                elif intent == 'click_nth_video' and arg:
                    idx = int(arg) if isinstance(arg, (int, str)) else 1
                    success = self.click_youtube_nth_video(idx)
                    if success:
                        self.speak(f"Clicking video {idx}")
                    else:
                        self.speak("I couldn't click that video")
                elif intent == 'click_link':
                    link_text = arg
                    if link_text:
                        self.speak(f"Clicking on link {link_text}")
                    else:
                        self.speak("Clicking on link")
                    self.click_link(link_text)
                elif intent == 'file_explorer':
                    self.speak("Opening file explorer")
                    self.execute_command("explorer")
                elif intent == 'browser':
                    self.speak("Opening web browser")
                    # Prefer default browser
                    try:
                        webbrowser.open('https://www.google.com')
                    except Exception:
                        self.execute_command("start chrome")
                elif intent == 'search_app' and arg:
                    app, query = arg
                    app = (app or '').lower()
                    query_enc = query.replace('"', '')
                    if app == 'whatsapp':
                        self.speak(f"Searching '{query}' in WhatsApp")
                        # Try opening WhatsApp, then activate and use Ctrl+F to search
                        self.execute_command("start whatsapp")
                        ps = (
                            "powershell -c \"$ws = New-Object -ComObject WScript.Shell;"
                            " $null = $ws.AppActivate('WhatsApp'); Start-Sleep -Milliseconds 600;"
                            " $ws.SendKeys('^f'); Start-Sleep -Milliseconds 300;"
                            f" $ws.SendKeys('{query_enc}'); Start-Sleep -Milliseconds 300; $ws.SendKeys('{{ENTER}}')\""
                        )
                        self.execute_command(ps)
                    elif app == 'youtube':
                        self.speak(f"Searching {query} on YouTube")
                        self.execute_command(f'start "" "https://www.youtube.com/results?search_query={query_enc}"')
                    elif app == 'gmail':
                        self.speak(f"Searching mail for {query}")
                        self.execute_command(f'start "" "https://mail.google.com/mail/u/0/#search/{query_enc}"')
                    elif app in ('chrome', 'edge'):
                        self.speak(f"Searching {query} in {app}")
                        browser_exe = 'chrome' if app == 'chrome' else 'msedge'
                        self.last_search_query = query
                        self.execute_command(f'start "" {browser_exe} "https://www.google.com/search?q={query_enc}"')
                    else:
                        self.speak(f"I can't control {app} search yet, opening the app.")
                        self.launch_app_windows(app)
                elif intent == 'search' and arg:
                    query = arg
                    self.speak(f"Searching for {query}")
                    self.last_search_query = query
                    self.execute_command(f'start "" "https://www.google.com/search?q={query}"')
                elif intent == 'minimize_window':
                    self.speak("On it — showing the desktop")
                    self.execute_command('powershell -c "(New-Object -ComObject Shell.Application).MinimizeAll()"')
                elif intent == 'persona_on':
                    self.persona_mode = True
                    self.speak("Friend mode on. I'm here for you.")
                elif intent == 'persona_off':
                    self.persona_mode = False
                    self.speak("Serious mode activated. I’ll keep it crisp.")
                elif intent == 'mute_on':
                    self.muted = True
                    print("Jarvis is now quiet (muted).")
                elif intent == 'mute_off':
                    self.muted = False
                    self.speak("Back on. I’ll keep it friendly.")
                elif intent == 'tell_joke':
                    self.speak(self.get_joke())
                elif intent == 'motivate_me':
                    self.speak(self.get_motivation())
                elif intent == 'comfort_me':
                    self.speak(self.get_comfort())
                elif intent == 'celebrate':
                    self.speak(self.get_celebration())
                elif intent == 'get_profile' and arg:
                    key = arg
                    value = self.get_profile_value(key)
                    if value:
                        if key == 'name':
                            self.speak(f"Your name is {value}")
                        elif key == 'email':
                            self.speak(f"Your email is {value}")
                        elif key == 'phone':
                            self.speak(f"Your phone number is {value}")
                        elif key == 'age':
                            self.speak(f"You are {value} years old")
                        elif key == 'address':
                            self.speak(f"Your address is {value}")
                        else:
                            self.speak(f"Your {key} is {value}")
                    else:
                        self.speak(f"I don't have your {key} on file. You can tell me by saying 'my {key} is...'")
                elif intent == 'set_profile' and arg:
                    key, value = arg
                    if self.set_profile_value(key, value):
                        if key == 'name':
                            self.speak(f"Got it, I'll remember your name is {value}")
                        elif key == 'email':
                            self.speak(f"Saved your email as {value}")
                        elif key == 'phone':
                            self.speak(f"Saved your phone number as {value}")
                        elif key == 'age':
                            self.speak(f"Noted, you are {value} years old")
                        elif key == 'address':
                            self.speak(f"Saved your address as {value}")
                        else:
                            self.speak(f"Saved your {key} as {value}")
                    else:
                        self.speak("I couldn't save that information. Please try again.")
                elif intent == 'stop_listening':
                    self.speak("Deactivating voice recognition")
                    self.stop_listening()
                elif intent == 'volume_up':
                    self.volume_up()
                elif intent == 'volume_down':
                    self.volume_down()
                elif intent == 'volume_up_amount' and arg:
                    amount = int(arg) if isinstance(arg, (int, str)) else 1
                    self.volume_up_amount(amount)
                    self.speak(f"Volume increased by {amount}")
                elif intent == 'volume_down_amount' and arg:
                    amount = int(arg) if isinstance(arg, (int, str)) else 1
                    self.volume_down_amount(amount)
                    self.speak(f"Volume decreased by {amount}")
                elif intent == 'mute':
                    self.volume_mute()
                elif intent == 'brightness_up':
                    step = arg if isinstance(arg, int) else 10
                    self.speak(f"Increasing brightness by {step}")
                    self.increase_brightness(step)
                elif intent == 'brightness_down':
                    step = arg if isinstance(arg, int) else 10
                    self.speak(f"Decreasing brightness by {step}")
                    self.decrease_brightness(step)
                elif intent == 'brightness_set':
                    level = arg if isinstance(arg, int) else None
                    if level is not None:
                        self.speak(f"Setting brightness to {level} percent")
                        ok = self.set_brightness(level)
                        if not ok:
                            self.speak("Brightness control may not be supported on this device.")
                    else:
                        self.speak("Please say a brightness percentage like 70 percent")
                elif intent == 'camera_open':
                    self.speak("Opening camera")
                    self.start_camera_preview()
                elif intent == 'camera_flip':
                    self.speak("Switching camera")
                    self.flip_camera()
                elif intent == 'camera_click':
                    self.speak("Capturing photo")
                    p = self.take_picture()
                    if p:
                        print(f"Saved: {p}")
                elif intent == 'camera_click_after' and arg:
                    secs = int(arg) if isinstance(arg, int) else 3
                    self.speak(f"Will capture in {secs} seconds")
                    self.take_picture_after(secs)

                # Screenshot
                elif intent == 'screenshot':
                    path = self.take_screenshot()
                    if path:
                        self.speak(f"Screenshot saved to {path}.")
                    else:
                        self.speak("Sorry, I couldn't take a screenshot.")

                # Close current window
                elif intent == 'close_window':
                    self.close_current_window()
                    self.speak("Closing the current window.")

                # Snap window
                elif intent == 'snap_window':
                    side = (arg or 'left').lower()
                    ok = self.snap_window(side)
                    if ok:
                        self.speak(f"Snapped window to the {side}.")
                    else:
                        self.speak("Couldn't snap the window.")

                # Media controls
                elif intent == 'media_play_pause':
                    self.media_play_pause()
                elif intent == 'media_pause':
                    self.media_pause()
                    self.speak("Paused.")
                elif intent == 'media_play':
                    self.media_play()
                    self.speak("Playing.")
                elif intent == 'media_next':
                    self.media_next_track()
                elif intent == 'media_prev':
                    # Double press to go to previous track (avoid just restart)
                    self.media_prev_track()
                    time.sleep(0.15)
                    self.media_prev_track()
                    self.speak("Went to the previous track.")

                elif intent == 'media_stop':
                    self.media_stop()
                    self.speak("Stopped playback.")

                elif intent == 'media_restart':
                    # Restart current track (robust)
                    self.media_restart()
                    self.speak("Restarted the current track.")
                elif intent == 'play_youtube_song' and arg:
                    song_name = arg
                    # Always play on YouTube per user preference
                    self.speak(f"Playing {song_name} on YouTube")
                    # Open YouTube using the shortcut provided
                    youtube_shortcut = r"C:\Users\Jayant Tyagi\Desktop\(479) YouTube (jayant).lnk"
                    try:
                        self.execute_command(f'start "" "{youtube_shortcut}"')
                        time.sleep(3)  # Wait for YouTube to load
                    except Exception as e:
                        print(f"Error opening YouTube shortcut: {e}")
                        # Fallback to direct YouTube URL
                        self.execute_command(f'start "" "https://www.youtube.com"')
                        time.sleep(2)
                    
                    # Bring YouTube/Chrome to foreground
                    try:
                        self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('YouTube');\"")
                    except:
                        try:
                            self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('Chrome');\"")
                        except:
                            pass
                    
                    time.sleep(0.5)
                    
                    try:
                        # Click on YouTube search box (top of page)
                        # YouTube search box is typically in the upper middle area
                        screen_w, screen_h = pyautogui.size()
                        search_box_x = int(screen_w * 0.5)  # Center horizontally
                        search_box_y = int(screen_h * 0.08)  # Near top of page
                        pyautogui.click(search_box_x, search_box_y)
                        time.sleep(0.3)
                        
                        # Type the song name
                        if song_name.isascii():
                            pyautogui.typewrite(song_name, interval=0.03)
                        else:
                            pyperclip.copy(song_name)
                            pyautogui.hotkey('ctrl', 'v')
                        
                        time.sleep(0.5)
                        # Press Enter to search
                        pyautogui.press('enter')
                        time.sleep(3)  # Wait for results to load
                        
                        # Click on first video result
                        pyautogui.press('tab')
                        time.sleep(0.3)
                        pyautogui.press('enter')
                        
                    except Exception as e:
                        print(f"YouTube search error: {e}")
                        try:
                            # Fallback: use keyboard navigation
                            pyautogui.press('escape')
                            time.sleep(0.2)
                            pyautogui.hotkey('ctrl', 'l')  # Focus address bar
                            time.sleep(0.3)
                            # Navigate to search and type
                            search_url = f"https://www.youtube.com/results?search_query={song_name.replace(' ', '+')}"
                            pyperclip.copy(search_url)
                            pyautogui.hotkey('ctrl', 'a')
                            pyautogui.hotkey('ctrl', 'v')
                            pyautogui.press('enter')
                            time.sleep(3)
                            # Click first video
                            pyautogui.press('tab')
                            time.sleep(0.2)
                            pyautogui.press('enter')
                        except Exception as e2:
                            print(f"YouTube fallback error: {e2}")
                elif intent == 'play_random_video':
                    self.speak("Playing a random video on YouTube")
                    # Open YouTube using the shortcut
                    youtube_shortcut = r"C:\Users\Jayant Tyagi\Desktop\(479) YouTube (jayant).lnk"
                    try:
                        self.execute_command(f'start "" "{youtube_shortcut}"')
                        time.sleep(3)
                    except Exception as e:
                        print(f"Error opening YouTube shortcut: {e}")
                        self.execute_command('start "" "https://www.youtube.com"')
                        time.sleep(2)
                    
                    # Bring YouTube to foreground
                    try:
                        self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('YouTube');\"")
                    except:
                        try:
                            self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('Chrome');\"")
                        except:
                            pass
                    
                    time.sleep(0.5)
                    
                    # List of trending categories
                    trending_searches = [
                        "trending", "popular videos", "trending now", "viral videos", 
                        "music hits", "today's hits", "new releases"
                    ]
                    search_term = random.choice(trending_searches)
                    
                    try:
                        # Navigate to YouTube trending
                        pyautogui.hotkey('ctrl', 'l')  # Focus address bar
                        time.sleep(0.3)
                        
                        search_url = f"https://www.youtube.com/results?search_query={search_term.replace(' ', '+')}"
                        pyperclip.copy(search_url)
                        pyautogui.hotkey('ctrl', 'a')
                        pyautogui.hotkey('ctrl', 'v')
                        pyautogui.press('enter')
                        time.sleep(3)
                        
                        # Click on first video
                        pyautogui.press('tab')
                        time.sleep(0.2)
                        pyautogui.press('enter')
                        
                    except Exception as e:
                        print(f"YouTube random play error: {e}")
                
                elif intent == 'play_random_song':
                    self.speak("Playing a random song on YouTube")
                    # Open YouTube using the shortcut
                    youtube_shortcut = r"C:\Users\Jayant Tyagi\Desktop\(479) YouTube (jayant).lnk"
                    try:
                        self.execute_command(f'start "" "{youtube_shortcut}"')
                        time.sleep(3)
                    except Exception as e:
                        print(f"Error opening YouTube shortcut: {e}")
                        self.execute_command('start "" "https://www.youtube.com"')
                        time.sleep(2)
                    
                    # Bring YouTube to foreground
                    try:
                        self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('YouTube');\"")
                    except:
                        try:
                            self.execute_command("powershell -c \"$ws = New-Object -ComObject WScript.Shell; $null = $ws.AppActivate('Chrome');\"")
                        except:
                            pass
                    
                    time.sleep(0.5)
                    
                    # List of random songs/playlists to search
                    random_playlists = [
                        "top hits", "pop hits", "today's hits", "viral hits", 
                        "trending music", "new music", "best songs", "hit songs",
                        "billboard hot 100", "music mix", "party songs"
                    ]
                    search_term = random.choice(random_playlists)
                    
                    try:
                        # Navigate to YouTube search
                        pyautogui.hotkey('ctrl', 'l')  # Focus address bar
                        time.sleep(0.3)
                        
                        search_url = f"https://www.youtube.com/results?search_query={search_term.replace(' ', '+')}"
                        pyperclip.copy(search_url)
                        pyautogui.hotkey('ctrl', 'a')
                        pyautogui.hotkey('ctrl', 'v')
                        pyautogui.press('enter')
                        time.sleep(3)
                        
                        # Click on first video
                        pyautogui.press('tab')
                        time.sleep(0.2)
                        pyautogui.press('enter')
                        
                    except Exception as e:
                        print(f"YouTube random song error: {e}")

                # Read selected text aloud
                elif intent == 'read_selection':
                    text = self.read_selection()
                    if text:
                        self.speak(text)
                    else:
                        self.speak("I couldn't read any selected text.")

                # Insert emoji by voice
                elif intent == 'insert_emoji' and arg:
                    ok = self.insert_emoji(arg)
                    if ok:
                        self.speak("Emoji inserted.")
                    else:
                        self.speak("Couldn't insert that emoji.")

                # Calculate expression
                elif intent == 'calculate':
                    expr = arg if isinstance(arg, str) else ''
                    res = self.calculate_expr(expr)
                    if res is not None:
                        self.speak(f"The result is {res}.")
                    else:
                        self.speak("Sorry, I couldn't calculate that.")

                # Reminders
                elif intent == 'remind':
                    msg, secs = arg if isinstance(arg, tuple) else (None, None)
                    if msg and isinstance(secs, (int, float)) and secs > 0:
                        self.speak(f"Okay, I'll remind you in {int(secs)} seconds.")
                        threading.Timer(secs, lambda: self.speak(f"Reminder: {msg}")).start()
                    else:
                        self.speak("Please provide a message and a valid time.")

                # Memory
                elif intent == 'remember':
                    text = arg if isinstance(arg, str) else ''
                    path = self.remember(text)
                    if path:
                        self.speak("Noted. I'll remember that.")
                    else:
                        self.speak("Couldn't save that to memory.")
                elif intent == 'recall_memories':
                    recent = self.recall_memories(5)
                    if recent:
                        for item in recent:
                            self.speak(item)
                    else:
                        self.speak("I don't have any memories yet.")

                # Lock / Sleep
                elif intent == 'lock_system':
                    self.speak("Locking your PC.")
                    self.execute_command("rundll32.exe user32.dll,LockWorkStation")
                elif intent == 'sleep_system':
                    self.speak("Putting your PC to sleep.")
                    self.execute_command("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")

                # Dictation mode
                elif intent == 'dictation_start':
                    self.start_dictation()
                elif intent == 'dictation_stop':
                    self.stop_dictation()

                # Folders
                elif intent == 'open_folder' and arg:
                    if self.open_folder(arg):
                        self.speak(f"Opening {arg} folder")
                    else:
                        self.speak("Couldn't open that folder.")

                # Clipboard
                elif intent == 'clipboard_copy':
                    if self.copy_selection():
                        self.speak("Copied.")
                    else:
                        self.speak("Copy failed.")
                elif intent == 'clipboard_cut':
                    if self.cut_selection():
                        self.speak("Cut.")
                    else:
                        self.speak("Cut failed.")
                elif intent == 'clipboard_paste':
                    if self.paste_clipboard():
                        self.speak("Pasted.")
                    else:
                        self.speak("Paste failed.")
                elif intent == 'select_all':
                    if self.select_all():
                        self.speak("Selected all.")

                # Window management
                elif intent == 'window_maximize':
                    if self.window_maximize():
                        self.speak("Maximizing current window.")
                elif intent == 'window_restore':
                    if self.window_restore():
                        self.speak("Restoring current window.")
                elif intent == 'switch_window_next':
                    if self.switch_window_next():
                        self.speak("Switching to next window.")
                elif intent == 'switch_window_prev':
                    if self.switch_window_prev():
                        self.speak("Switching to previous window.")

                # Settings pages
                elif intent == 'open_settings':
                    if self.open_settings_page(arg):
                        if arg and arg != 'settings':
                            self.speak(f"Opening {arg} settings")
                        else:
                            self.speak("Opening Settings")
                    else:
                        self.speak("Couldn't open Settings.")

                # Wi‑Fi
                elif intent == 'wifi_on':
                    ok = self.wifi_toggle(True)
                    if ok:
                        self.speak("Turning Wi‑Fi on.")
                elif intent == 'wifi_off':
                    ok = self.wifi_toggle(False)
                    if ok:
                        self.speak("Turning Wi‑Fi off.")
                elif intent == 'wifi_toggle':
                    ok = self.wifi_toggle(None)
                    if ok:
                        self.speak("Toggling Wi‑Fi.")

                elif intent == 'hide_ui':
                    self.speak("Going into background mode")
                    if hasattr(self, 'ui'):
                        self.ui.hide_signal.emit()
                elif intent == 'show_ui':
                    if hasattr(self, 'ui'):
                        self.ui.show_signal.emit()
                        self.speak("Showing JARVIS overlay")
                    else:
                        self.speak("UI is not available")
                elif intent == 'write_note' and arg:
                    content = arg
                    ts = time.strftime('%Y%m%d-%H%M%S')
                    note_path = os.path.join(self.default_notes_dir, f'note-{ts}.txt')
                    try:
                        with open(note_path, 'w', encoding='utf-8') as f:
                            f.write(content)
                        self.speak(f"Note saved in Jarvis Notes")
                    except Exception as e:
                        print(f"Error writing note: {e}")
                        self.speak("I couldn't write the note")
                elif intent == 'create_folder' and arg:
                    path = self.resolve_path(arg)
                    try:
                        os.makedirs(path, exist_ok=True)
                        self.speak("Folder created")
                    except Exception as e:
                        print(f"Error creating folder: {e}")
                        self.speak("I couldn't create the folder")
                elif intent == 'download_file' and arg:
                    url, dest = arg
                    dest_dir = self.resolve_path(dest) if dest else self.downloads_dir
                    os.makedirs(dest_dir, exist_ok=True)
                    filename = os.path.basename(url.split('?')[0]) or f'download-{int(time.time())}'
                    filepath = os.path.join(dest_dir, filename)
                    try:
                        urllib.request.urlretrieve(url, filepath)
                        self.speak("Download complete")
                    except Exception as e:
                        print(f"Error downloading file: {e}")
                        self.speak("I couldn't download the file")
                elif intent == 'move_file' and arg:
                    src, dst = arg
                    src_path = self.resolve_path(src)
                    dst_path = self.resolve_path(dst)
                    try:
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        shutil.move(src_path, dst_path)
                        self.speak("File moved")
                    except Exception as e:
                        print(f"Error moving file: {e}")
                        self.speak("I couldn't move the file")
                elif intent == 'rename_file' and arg:
                    src, dst = arg
                    src_path = self.resolve_path(src)
                    dst_path = self.resolve_path(dst)
                    try:
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        os.rename(src_path, dst_path)
                        self.speak("File renamed")
                    except Exception as e:
                        print(f"Error renaming file: {e}")
                        self.speak("I couldn't rename the file")
                elif intent == 'copy_file' and arg:
                    src, dst = arg
                    src_path = self.resolve_path(src)
                    dst_path = self.resolve_path(dst)
                    try:
                        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
                        shutil.copy2(src_path, dst_path)
                        self.speak("File copied")
                    except Exception as e:
                        print(f"Error copying file: {e}")
                        self.speak("I couldn't copy the file")
                elif intent == 'read_file' and arg:
                    path = self.resolve_path(arg)
                    try:
                        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read(400)
                        print(content)
                        self.speak("Here is the start of the file")
                        self.speak(content)
                    except Exception as e:
                        print(f"Error reading file: {e}")
                        self.speak("I couldn't read the file")
                elif intent == 'run_shell' and arg:
                    cmd = arg
                    self.speak("Running your command")
                    self.execute_command(cmd)
                elif intent == 'set_timer':
                    seconds = arg if isinstance(arg, int) else None
                    if seconds:
                        self.speak(f"Timer set for {seconds} seconds")
                        threading.Timer(seconds, lambda: self.speak("Time's up!")).start()
                    else:
                        self.speak("Please specify a duration, like 5 minutes")
                elif intent == 'deactivate':
                    self.deactivate()
                elif intent == 'exit':
                    self.speak("Shutting down JARVIS system")
                    sys.exit()
                else:
                    # Gentle, non-repetitive fallback
                    now = time.time()
                    if now - getattr(self, 'last_fallback_time', 0) > getattr(self, 'fallback_cooldown', 12):
                        self.last_fallback_time = now
                        self.speak("Sorry, I didn't catch that.")
                    else:
                        print("Unknown intent; suppressed repeated help.")
        except Exception as e:
            print(f"Error processing command: {e}")
            self.speak("I encountered an error while processing your command.")
        
        if hasattr(self, 'ui') and self.ui is not None:
            QApplication.processEvents()


class JarvisSphere(QGLWidget):
    def __init__(self, parent=None):
        super(JarvisSphere, self).__init__(parent)
        self.setWindowTitle("JARVIS")
        
        # Set up timer for animation
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.updateGL)
        self.timer.start(16)  # ~60 FPS
        
        # Rotation angles
        self.xRot = 0
        self.yRot = 0
        self.zRot = 0
        
        # Animation parameters
        self.pulse = 0
        self.pulse_direction = 1
        self.rotation_speed = 0.5
        
        # Sphere parameters
        self.radius = 1.8
        self.slices = 48
        self.stacks = 48
        
        # Energy rings
        self.ring_count = 3
        self.ring_width = 0.05
        self.ring_spacing = 0.15
        
        # Particle system
        self.particles = []
        self.particle_count = 50
        self.init_particles()
        
        # Colors (Updated to match reference image)
        self.core_color = (0.9, 0.2, 0.2, 0.7)  # Red core when speaking
        self.ring_color = (0.0, 0.8, 0.2, 0.7)  # Green rings when listening
        self.particle_color = (0.0, 0.8, 0.2, 0.8)  # Green particles by default
        
        # Voice activity indicator
        self.is_speaking = False
        self.is_listening = False
        self.state_lock = threading.Lock()  # Thread safety for state changes
        
        # OpenGL context flag to prevent threading issues
        self.context_initialized = False
        
    def init_particles(self):
        """Initialize particle system for the sphere"""
        for i in range(self.particle_count):
            # Random spherical coordinates
            theta = random.uniform(0, 2 * math.pi)
            phi = random.uniform(0, math.pi)
            radius = self.radius * (1.0 + random.uniform(0, 0.3))
            
            # Convert to Cartesian coordinates
            x = radius * math.sin(phi) * math.cos(theta)
            y = radius * math.sin(phi) * math.sin(theta)
            z = radius * math.cos(phi)
            
            # Random velocity (tangential to sphere)
            speed = random.uniform(0.005, 0.02)
            vx = speed * (-y + random.uniform(-0.1, 0.1))
            vy = speed * (x + random.uniform(-0.1, 0.1))
            vz = speed * random.uniform(-0.1, 0.1)
            
            # Random lifetime and size
            lifetime = random.uniform(50, 150)
            size = random.uniform(1, 3)
            
            self.particles.append({
                'pos': [x, y, z],
                'vel': [vx, vy, vz],
                'size': size,
                'lifetime': lifetime,
                'max_lifetime': lifetime
            })
        
    def initializeGL(self):
        """Initialize OpenGL settings"""
        try:
            glClearColor(0.0, 0.0, 0.0, 0.1)  # Slight opacity for visibility
            glEnable(GL_DEPTH_TEST)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glEnable(GL_POINT_SMOOTH)
            glHint(GL_POINT_SMOOTH_HINT, GL_NICEST)
            self.context_initialized = True
        except Exception as e:
            print(f"Error initializing OpenGL: {e}")
        
    def resizeGL(self, width, height):
        """Handle window resize events"""
        side = min(width, height)
        glViewport((width - side) // 2, (height - side) // 2, side, side)
        
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(-2.5, 2.5, -2.5, 2.5, -10.0, 10.0)
        glMatrixMode(GL_MODELVIEW)
        
    def paintGL(self):
        """Render the JARVIS sphere"""
        if not self.context_initialized:
            return
            
        try:
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            glLoadIdentity()
            
            # Update animation parameters
            self.pulse += 0.02 * self.pulse_direction
            if self.pulse > 1.0 or self.pulse < 0.0:
                self.pulse_direction *= -1
            
            # Rotate the sphere
            self.xRot += 0.1 * self.rotation_speed
            self.yRot += 0.2 * self.rotation_speed
            # Only update if we're on the main thread
            if QThread.currentThread() != QApplication.instance().thread():
                return
            
            glRotatef(self.xRot, 1.0, 0.0, 0.0)
            glRotatef(self.yRot, 0.0, 1.0, 0.0)
            glRotatef(self.zRot, 0.0, 0.0, 1.0)
            
            # Draw the core sphere
            core_alpha = 0.3 + 0.2 * self.pulse
            
            # Change color based on state
            if self.is_speaking:
                core_alpha += 0.2
                core_color = (0.9, 0.3, 0.0, core_alpha)  # Orange when speaking
            elif self.is_listening:
                core_alpha += 0.2
                core_color = (0.0, 0.8, 0.2, core_alpha)  # Green when listening
            else:
                core_color = (self.core_color[0], self.core_color[1], 
                             self.core_color[2], core_alpha)
            
            glColor4f(*core_color)
            self.draw_sphere(self.radius * (0.8 + 0.05 * self.pulse))
            
            # Draw energy rings
            for i in range(self.ring_count):
                ring_radius = self.radius * (1.0 + i * self.ring_spacing)
                ring_alpha = 0.7 - i * 0.2 + 0.1 * self.pulse
                
                # Adjust ring color based on state
                if self.is_speaking:
                    ring_color = (0.9, 0.3, 0.0, ring_alpha)  # Orange when speaking
                elif self.is_listening:
                    ring_color = (0.0, 0.8, 0.2, ring_alpha)  # Green when listening
                else:
                    ring_color = (self.ring_color[0], self.ring_color[1], 
                                 self.ring_color[2], ring_alpha)
                
                glColor4f(*ring_color)
                self.draw_ring(ring_radius, self.ring_width)
            
            # Update and draw particles
            self.update_particles()
            self.draw_particles()
        except Exception as e:
            print(f"Error in OpenGL rendering: {e}")
    
    def draw_sphere(self, radius):
        """Draw a sphere with the given radius"""
        quad = glu.gluNewQuadric()
        glu.gluQuadricDrawStyle(quad, glu.GLU_FILL)
        glu.gluQuadricNormals(quad, glu.GLU_SMOOTH)
        glu.gluQuadricTexture(quad, GL_TRUE)
        glu.gluSphere(quad, radius, self.slices, self.stacks)
        glu.gluDeleteQuadric(quad)
    
    def draw_ring(self, radius, width):
        """Draw a ring with the given radius and width"""
        glPushMatrix()
        
        # Rotate the ring to a different orientation for each ring
        glRotatef(90, 1.0, 0.0, 0.0)
        glRotatef(self.pulse * 30, 0.0, 0.0, 1.0)  # Slow rotation
        
        glBegin(GL_QUAD_STRIP)
        for i in range(65):
            angle = (i / 64.0) * 2 * math.pi
            
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            
            x_outer = (radius + width) * math.cos(angle)
            y_outer = (radius + width) * math.sin(angle)
            
            glVertex3f(x, y, 0.0)
            glVertex3f(x_outer, y_outer, 0.0)
        
        glEnd()
        glPopMatrix()
    
    def update_particles(self):
        """Update particle positions and lifetimes"""
        for particle in self.particles:
            # Update position
            particle['pos'][0] += particle['vel'][0]
            particle['pos'][1] += particle['vel'][1]
            particle['pos'][2] += particle['vel'][2]
            
            # Decrease lifetime
            particle['lifetime'] -= 1
            
            # Reset dead particles
            if particle['lifetime'] <= 0:
                # Random spherical coordinates for new position
                theta = random.uniform(0, 2 * math.pi)
                phi = random.uniform(0, math.pi)
                radius = self.radius * (1.0 + random.uniform(0, 0.3))
                
                # Convert to Cartesian coordinates
                particle['pos'][0] = radius * math.sin(phi) * math.cos(theta)
                particle['pos'][1] = radius * math.sin(phi) * math.sin(theta)
                particle['pos'][2] = radius * math.cos(phi)
                
                # Random velocity (tangential to sphere)
                speed = random.uniform(0.005, 0.02)
                particle['vel'][0] = speed * (-particle['pos'][1] + random.uniform(-0.1, 0.1))
                particle['vel'][1] = speed * (particle['pos'][0] + random.uniform(-0.1, 0.1))
                particle['vel'][2] = speed * random.uniform(-0.1, 0.1)
                
                # Reset lifetime
                particle['lifetime'] = particle['max_lifetime']
    
    def draw_particles(self):
        """Draw all particles"""
        glPointSize(3.0)
        glBegin(GL_POINTS)
        
        for particle in self.particles:
            # Calculate alpha based on lifetime
            alpha = particle['lifetime'] / particle['max_lifetime'] * 0.8
            
            # Adjust particle color based on state
            if self.is_speaking:
                particle_color = (0.9, 0.3, 0.0, alpha)  # Orange when speaking
            elif self.is_listening:
                particle_color = (0.0, 0.8, 0.2, alpha)  # Green when listening
            else:
                particle_color = (self.particle_color[0], self.particle_color[1], 
                                 self.particle_color[2], alpha)
            
            glColor4f(*particle_color)
            glVertex3f(*particle['pos'])
        
        glEnd()
    
    def set_speaking(self, speaking):
        """Set the speaking state for visual feedback"""
        with self.state_lock:  # Thread safety
            self.is_speaking = speaking
            if speaking:
                # Red when speaking
                self.core_color = (0.9, 0.2, 0.2, 0.7)
                self.ring_color = (0.9, 0.2, 0.2, 0.7)
                self.particle_color = (0.9, 0.2, 0.2, 0.8)
            else:
                # Reset to default if not listening
                if not self.is_listening:
                    self.core_color = (0.0, 0.8, 0.2, 0.7)
                    self.ring_color = (0.0, 0.8, 0.2, 0.7)
                    self.particle_color = (0.0, 0.8, 0.2, 0.8)
        
        # Only update if we're on the main thread
        if QThread.currentThread() == QApplication.instance().thread():
            self.updateGL()
    
    def set_listening(self, listening):
        """Set the listening state for visual feedback"""
        with self.state_lock:  # Thread safety
            self.is_listening = listening
            if listening and not self.is_speaking:
                # Green when listening
                self.core_color = (0.0, 0.8, 0.2, 0.7)
                self.ring_color = (0.0, 0.8, 0.2, 0.7)
                self.particle_color = (0.0, 0.8, 0.2, 0.8)
            elif not listening and not self.is_speaking:
                # Dimmer green when idle
                self.core_color = (0.0, 0.6, 0.2, 0.5)
                self.ring_color = (0.0, 0.6, 0.2, 0.5)
                self.particle_color = (0.0, 0.6, 0.2, 0.6)
        
        # Only update if we're on the main thread
        if QThread.currentThread() == QApplication.instance().thread():
            self.updateGL()


class JarvisUI(QMainWindow):
    speak_signal = pyqtSignal(str)
    speaking_state_signal = pyqtSignal(bool)
    listening_state_signal = pyqtSignal(bool)
    show_signal = pyqtSignal()
    hide_signal = pyqtSignal()
    def __init__(self, jarvis_core):
        super(JarvisUI, self).__init__()
        
        # Set JARVIS core
        self.jarvis = jarvis_core
        self.jarvis.ui = self
        
        # Set up the UI
        self.setWindowTitle("JARVIS")
        self.setMinimumSize(400, 400)
        
        # Set window to be frameless and transparent
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create layout
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)  # No margins for overlay
        
        # Create OpenGL widget for the JARVIS sphere
        self.sphere = JarvisSphere()
        layout.addWidget(self.sphere)
        
        # Connect thread-safe signals
        self.speak_signal.connect(self.ui_speak)
        self.speaking_state_signal.connect(self.sphere.set_speaking)
        self.listening_state_signal.connect(self.sphere.set_listening)
        self.show_signal.connect(self.show)
        self.hide_signal.connect(self.hide)
        
        # Keep original speak and override with threadsafe emitter
        self.original_speak = self.jarvis.speak
        self.jarvis.speak = self.ui_threadsafe_speak
        
        # Set up keyboard shortcuts
        self.setup_shortcuts()
        
        # Show UI by default so the sphere is visible
        # Position top-right by default
        screen = QDesktopWidget().screenGeometry()
        self.move(screen.width() - self.width() - 50, 50)
        self.show()
        
        # Start listening thread
        self.jarvis.start_listening()
        
        # Start enrollment process if needed
        if not self.jarvis.is_enrolled:
            self.start_enrollment()
    
    def start_enrollment(self):
        """Start the voice enrollment process"""
        # Show the UI during enrollment
        self.show()
        # Position in center of screen
        screen = QDesktopWidget().screenGeometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)
        
        # Create a timer to check enrollment progress
        self.enrollment_timer = QTimer(self)
        self.enrollment_timer.timeout.connect(self.check_enrollment_progress)
        self.enrollment_timer.start(1000)  # Check every second
        
        # Show enrollment instructions
        QMessageBox.information(self, "Voice Enrollment", 
                               "Welcome to JARVIS! I need to learn your voice.\n\n"
                               "Please speak naturally when prompted.\n"
                               "I'll need 5 voice samples to complete enrollment.")
    
    def check_enrollment_progress(self):
        """Check the progress of voice enrollment"""
        # If enrollment is complete, stop the timer and hide UI
        if self.jarvis.is_enrolled:
            self.enrollment_timer.stop()
            self.hide()
            return
            
        # Try to complete enrollment if we have enough samples
        if len(self.jarvis.voice_samples) >= 5:
            if self.jarvis.enroll_voice():
                self.enrollment_timer.stop()
                QMessageBox.information(self, "Enrollment Complete", 
                                       "Voice enrollment complete!\n\n"
                                       "JARVIS will now respond only to your voice.\n"
                                       f"Say '{self.jarvis.wake_command}' to activate JARVIS.")
                self.hide()
    
    def setup_shortcuts(self):
        """Set up keyboard shortcuts"""
        # Escape key to hide the UI
        self.escape_shortcut = QShortcut(QKeySequence(Qt.Key_Escape), self)
        self.escape_shortcut.activated.connect(self.hide)
        
        # Ctrl+J to show/hide the UI
        self.toggle_shortcut = QShortcut(QKeySequence("Ctrl+J"), self)
        self.toggle_shortcut.activated.connect(self.toggle_visibility)
        
        # Register global hotkey for Ctrl+J
        self.global_toggle = QShortcut(QKeySequence("Ctrl+J"), self)
        self.global_toggle.activated.connect(self.toggle_visibility)
    
    def ui_threadsafe_speak(self, text):
        """Emit speak signal to perform TTS and UI updates on main thread"""
        self.speak_signal.emit(text)
    
    def ui_speak(self, text):
        """Speak and update UI safely on the main thread"""
        # Show speaking state
        self.speaking_state_signal.emit(True)
        
        def _run_tts():
            try:
                self.original_speak(text)
            finally:
                # Reset speaking state
                self.speaking_state_signal.emit(False)
        threading.Thread(target=_run_tts, daemon=True).start()
    
    def toggle_visibility(self):
        """Toggle the visibility of the UI"""
        if self.isVisible():
            self.hide()
        else:
            # Position in the center of the screen
            screen = QDesktopWidget().screenGeometry()
            self.move(screen.width() - self.width() - 50, 50)  # Top right corner
            self.show()
    
    def closeEvent(self, event):
        """Handle window close event"""
        self.jarvis.stop_listening()
        event.accept()


def main():
    # Check for admin privileges
    if not ctypes.windll.shell32.IsUserAnAdmin():
        print("JARVIS works best with administrator privileges.")
    
    # Create application
    app = QApplication(sys.argv)
    
    # Create JARVIS core
    jarvis_core = JarvisCore()
    
    # Create UI
    ui = JarvisUI(jarvis_core)
    
    # Start listening thread
    jarvis_core.start_listening()
    
    # Run application
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
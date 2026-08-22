"""
Screen Reading and AI Coding Module for Jarvis
This module adds screen reading capabilities and AI-powered coding assistance to Jarvis and can also type for you with reading Writing and every other daily life works to make it easier for user to suvive in this acursed world.
"""

import os
import time
import json
import pyautogui
import pyperclip
import numpy as np
import requests
import random
import ctypes
import sys
import threading
import struct
from typing import Optional, List

# Windows API for undetectable input (multiple methods)
try:
    from ctypes import wintypes
    SendInput = ctypes.windll.user32.SendInput
    GetAsyncKeyState = ctypes.windll.user32.GetAsyncKeyState
    keybd_event = ctypes.windll.user32.keybd_event
    INPUT_KEYBOARD = 1
    INPUT_MOUSE = 0
    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_EXTENDEDKEY = 0x0001
    VK_RETURN = 0x0D
    undetectable_input = True
except Exception:
    undetectable_input = False

# Optional dependencies — enable features progressively
try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

try:
    from PIL import Image, ImageGrab, ImageEnhance
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import cv2
    CV_AVAILABLE = True
except Exception:
    cv2 = None
    CV_AVAILABLE = False

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

# Enable basic screen reading even without OpenAI/CV/OCR for clipboard-based reading
SCREEN_READING_ENABLED = True

class ScreenReader:
    """Screen reading and AI coding capabilities for Jarvis"""
    
    def __init__(self, jarvis_instance):
        """Initialize with reference to main Jarvis instance for TTS"""
        self.jarvis = jarvis_instance
        self.openai_api_key = None
        self.selected_text = None  # Store memorized text
        self.selection_timestamp = None
        self.load_openai_config()
        # Tesseract OCR configuration
        if OCR_AVAILABLE:
            try:
                pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            except Exception as e:
                print(f"Error configuring Tesseract OCR: {e}")
    
    def load_openai_config(self):
        """Load OpenAI API key from profile.json"""
        try:
            profile_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")
            if os.path.exists(profile_path):
                with open(profile_path, 'r') as f:
                    profile_data = json.load(f)
                    if 'openai_api_key' in profile_data:
                        self.openai_api_key = profile_data['openai_api_key']
                        if OPENAI_AVAILABLE and self.openai_api_key:
                            openai.api_key = self.openai_api_key
        except Exception as e:
            print(f"Error loading OpenAI config: {e}")
    
    def capture_screen(self, region=None):
        """Capture the screen or a specific region"""
        try:
            # Capture the entire screen using PIL if available, else PyAutoGUI
            try:
                screenshot = ImageGrab.grab() if PIL_AVAILABLE else pyautogui.screenshot()
            except Exception:
                screenshot = pyautogui.screenshot()
            # If region is specified, crop the screenshot
            if region:
                screen_width, screen_height = screenshot.size
                regions = {
                    'left': (0, 0, screen_width // 2, screen_height),
                    'right': (screen_width // 2, 0, screen_width, screen_height),
                    'top': (0, 0, screen_width, screen_height // 2),
                    'bottom': (0, screen_height // 2, screen_width, screen_height),
                    'center': (screen_width // 4, screen_height // 4, 3 * screen_width // 4, 3 * screen_height // 4)
                }
                if region in regions:
                    screenshot = screenshot.crop(regions[region])
            return screenshot
        except Exception as e:
            self.jarvis.speak(f"Error capturing screen: {str(e)}")
            return None
            
    def extract_text_from_image(self, image):
        """Extract text from an image using OCR"""
        try:
            if not OCR_AVAILABLE:
                self.jarvis.speak("OCR is not available. Please install Tesseract OCR.")
                return ""
            if CV_AVAILABLE:
                # Convert PIL image to OpenCV format and preprocess
                img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
                img_gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
                img_gray = cv2.threshold(img_gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
                text = pytesseract.image_to_string(img_gray)
            else:
                # Direct OCR without OpenCV preprocessing
                text = pytesseract.image_to_string(image)
            return text
        except Exception as e:
            self.jarvis.speak(f"Error extracting text: {str(e)}")
            return ""
            
    def read_screen(self, region=None):
        """Read text from the screen or a specific region"""
        try:
            self.jarvis.speak(f"Reading {region if region else 'screen'}...")
            screenshot = self.capture_screen(region)
            if screenshot is None:
                return False
            text = self.extract_text_from_image(screenshot)
            if text and len(text.strip()) > 0:
                self.jarvis.speak(f"Text on {region if region else 'screen'}: {text}")
                return True
            else:
                self.jarvis.speak(f"No text found on {region if region else 'screen'}.")
                return False
        except Exception as e:
            self.jarvis.speak(f"Error reading screen: {str(e)}")
            return False
            
    def read_highlighted(self):
        """Read highlighted text using OCR"""
        try:
            # Try clipboard method first
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.5)
            selected_text = pyperclip.paste()
            if selected_text and len(selected_text.strip()) > 0:
                self.jarvis.speak(f"Highlighted text: {selected_text}")
                return True
            # Fallback: OCR on screen if available
            screenshot = self.capture_screen()
            if screenshot is None:
                return False
            text = self.extract_text_from_image(screenshot)
            if text and len(text.strip()) > 0:
                self.jarvis.speak(f"Text from screen: {text}")
                return True
            else:
                self.jarvis.speak("No highlighted text found.")
                return False
        except Exception as e:
            self.jarvis.speak(f"Error reading highlighted text: {str(e)}")
            return False
            
    def answer_question(self, location='screen'):
        """Answer a question visible on the screen"""
        try:
            if not OPENAI_AVAILABLE or not self.openai_api_key:
                self.jarvis.speak("AI answering is not configured. Please add OpenAI API key to profile.json.")
                return False
            self.jarvis.speak(f"Looking for question on {location}...")
            screenshot = self.capture_screen(location if location != 'screen' else None)
            if screenshot is None:
                return False
            question_text = self.extract_text_from_image(screenshot)
            if not question_text or len(question_text.strip()) == 0:
                self.jarvis.speak(f"No text found on {location}.")
                return False
            self.jarvis.speak(f"Found text: {question_text[:100]}... Analyzing...")
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that answers questions accurately and concisely."},
                        {"role": "user", "content": f"Answer this question: {question_text}"}
                    ],
                    max_tokens=500
                )
                answer = response.choices[0].message.content
                self.jarvis.speak(f"Answer: {answer}")
                return True
            except Exception as e:
                self.jarvis.speak(f"Error generating answer: {str(e)}")
                return False
        except Exception as e:
            self.jarvis.speak(f"Error answering question: {str(e)}")
            return False
            
    def code_solution(self, language):
        """Generate code solution in specified language"""
        try:
            if not OPENAI_AVAILABLE or not self.openai_api_key:
                self.jarvis.speak("AI coding is not configured. Please add OpenAI API key to profile.json.")
                return False
            self.jarvis.speak(f"Looking for coding problem to solve in {language}...")
            screenshot = self.capture_screen()
            if screenshot is None:
                return False
            problem_text = self.extract_text_from_image(screenshot)
            if not problem_text or len(problem_text.strip()) == 0:
                self.jarvis.speak("No problem statement found on screen.")
                return False
            self.jarvis.speak(f"Found problem: {problem_text[:100]}... Generating {language} solution...")
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": f"You are an expert {language} programmer. Generate clean, efficient, and well-commented code."},
                        {"role": "user", "content": f"Write a {language} solution for this problem: {problem_text}"}
                    ],
                    max_tokens=1000
                )
                solution = response.choices[0].message.content
                pyperclip.copy(solution)
                self.jarvis.speak(f"Generated {language} solution and copied to clipboard. Here's a summary: {solution[:150]}...")
                return True
            except Exception as e:
                self.jarvis.speak(f"Error generating code solution: {str(e)}")
                return False
        except Exception as e:
            self.jarvis.speak(f"Error creating code solution: {str(e)}")
            return False
    
    def capture_and_memorize_selection(self):
        """
        Capture selected text from screen and memorize it.
        User should select text first, then use voice command or click Memorize button
        """
        try:
            # Copy selected text to clipboard
            pyautogui.hotkey('ctrl', 'c')
            time.sleep(0.5)
            
            # Read from clipboard
            selected_text = pyperclip.paste()
            
            if selected_text and len(selected_text.strip()) > 0:
                self.selected_text = selected_text
                self.selection_timestamp = time.time()
                
                # Provide feedback
                text_preview = selected_text[:80] + "..." if len(selected_text) > 80 else selected_text
                char_count = len(selected_text)
                line_count = len(selected_text.split('\n'))
                
                feedback = f"Memorized: {char_count} characters, {line_count} lines"
                self.jarvis.speak(feedback)
                
                # Update GUI if available
                if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
                    self.jarvis.gui.signals.memory_updated.emit(selected_text)
                
                print(f"✓ {feedback}")
                print(f"Preview: {text_preview}")
                
                return True
            else:
                self.jarvis.speak("No text selected. Please select something first.")
                return False
                
        except Exception as e:
            error_msg = f"Error memorizing text: {str(e)}"
            self.jarvis.speak(error_msg)
            print(f"Error: {error_msg}")
            if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
                self.jarvis.gui.signals.error_occurred.emit(error_msg)
            return False

    def _type_via_windows_api(self, text):
        """Ultra-stealthy typing using multiple Windows API methods."""
        if not undetectable_input:
            return False
        
        try:
            # Use keybd_event (most undetectable method)
            for char in text:
                self._type_char_keybd_event(char)
            return True
        except Exception as e:
            print(f"Windows API typing error: {str(e)}")
            return False
    
    def _type_char_keybd_event(self, char: str):
        """Type single character using keybd_event (avoids SendInput detection)"""
        try:
            # ASCII character conversion
            if len(char) == 1:
                code = ord(char.upper()) if char.isalpha() else ord(char)
                
                # Randomize timing to avoid detection patterns
                press_duration = random.uniform(0.015, 0.080)
                pre_delay = random.uniform(0.01, 0.04)
                post_delay = random.uniform(0.02, 0.12)
                
                time.sleep(pre_delay)
                
                # Key down
                keybd_event(code, 0, 0, 0)
                time.sleep(press_duration)
                
                # Key up
                keybd_event(code, 0, KEYEVENTF_KEYUP, 0)
                time.sleep(post_delay)
        except Exception as e:
            pass
    
    def _type_via_clipboard_stealth(self, text: str, chunk_size: int = 1):
        """
        Type via clipboard in small chunks (bypasses detection by looking like copy-paste).
        Uses random delays to hide the clipboard operations.
        """
        try:
            # Split text into tiny chunks to hide clipboard pattern
            chunks = [text[i:i+chunk_size] for i in range(0, len(text), chunk_size)]
            
            for chunk in chunks:
                # Variable delay before clipboard operation
                time.sleep(random.uniform(0.01, 0.05))
                
                # Copy to clipboard
                pyperclip.copy(chunk)
                
                # Variable delay before paste
                time.sleep(random.uniform(0.01, 0.03))
                
                # Paste via Ctrl+V
                if undetectable_input:
                    self._send_key_via_keybd('v', ctrl=True)
                else:
                    pyautogui.hotkey('ctrl', 'v')
                
                # Variable delay after paste
                time.sleep(random.uniform(0.02, 0.08))
            
            return True
        except Exception as e:
            print(f"Clipboard stealth typing error: {str(e)}")
            return False
    
    def _send_key_via_keybd(self, key: str, ctrl: bool = False, shift: bool = False, alt: bool = False):
        """Send key combination using keybd_event (more stealthy than SendInput)"""
        try:
            VK_CTRL = 0x11
            VK_SHIFT = 0x10
            VK_ALT = 0x12
            
            key_codes = {
                'v': 0x56, 'c': 0x43, 'x': 0x58, 'a': 0x41, 'z': 0x5A,
                'enter': 0x0D, 'return': 0x0D, 'tab': 0x09, 'space': 0x20,
                'backspace': 0x08, 'delete': 0x2E
            }
            
            key_code = key_codes.get(key.lower(), ord(key.upper()))
            
            # Press modifiers
            if ctrl:
                keybd_event(VK_CTRL, 0, 0, 0)
                time.sleep(random.uniform(0.01, 0.03))
            if shift:
                keybd_event(VK_SHIFT, 0, 0, 0)
                time.sleep(random.uniform(0.01, 0.03))
            if alt:
                keybd_event(VK_ALT, 0, 0, 0)
                time.sleep(random.uniform(0.01, 0.03))
            
            # Press main key
            keybd_event(key_code, 0, 0, 0)
            time.sleep(random.uniform(0.02, 0.08))
            
            # Release main key
            keybd_event(key_code, 0, KEYEVENTF_KEYUP, 0)
            time.sleep(random.uniform(0.01, 0.03))
            
            # Release modifiers
            if alt:
                keybd_event(VK_ALT, 0, KEYEVENTF_KEYUP, 0)
                time.sleep(random.uniform(0.01, 0.03))
            if shift:
                keybd_event(VK_SHIFT, 0, KEYEVENTF_KEYUP, 0)
                time.sleep(random.uniform(0.01, 0.03))
            if ctrl:
                keybd_event(VK_CTRL, 0, KEYEVENTF_KEYUP, 0)
                time.sleep(random.uniform(0.01, 0.03))
                
        except Exception as e:
            pass
    
    def _add_human_behavior(self):
        """Add human-like behavior patterns to avoid detection"""
        # Random pause (simulating thinking)
        if random.random() < 0.15:  # 15% chance
            time.sleep(random.uniform(0.3, 0.8))
        
        # Random mouse movement (some detectors check for mouse movement)
        if random.random() < 0.05:  # 5% chance
            try:
                current_pos = pyautogui.position()
                new_x = current_pos[0] + random.randint(-10, 10)
                new_y = current_pos[1] + random.randint(-10, 10)
                pyautogui.moveTo(new_x, new_y, duration=random.uniform(0.2, 0.5))
                pyautogui.moveTo(current_pos, duration=random.uniform(0.2, 0.5))
            except:
                pass
    
    def _send_key_combination(self, key, ctrl=False, shift=False, alt=False):
        """Send keyboard combination (Ctrl+C, Ctrl+V, etc.) - DEPRECATED, use _send_key_via_keybd"""
        self._send_key_via_keybd(key, ctrl=ctrl, shift=shift, alt=alt)
        
        try:
            class KEYBDINPUT(ctypes.Structure):
                _fields_ = [
                    ("wVk", wintypes.WORD),
                    ("wScan", wintypes.WORD),
                    ("dwFlags", wintypes.DWORD),
                    ("time", wintypes.DWORD),
                    ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))
                ]
            
            class INPUT(ctypes.Structure):
                _fields_ = [
                    ("type", wintypes.DWORD),
                    ("ki", KEYBDINPUT)
                ]
            
            # Key codes
            VK_CTRL = 0x11
            VK_SHIFT = 0x10
            VK_ALT = 0x12
            key_map = {
                'c': 0x43, 'v': 0x56, 'x': 0x58, 'a': 0x41, 'z': 0x5A
            }
            
            # Press modifiers
            if ctrl:
                key_input = INPUT()
                key_input.type = INPUT_KEYBOARD
                key_input.ki.wVk = VK_CTRL
                SendInput(1, ctypes.byref(key_input), ctypes.sizeof(INPUT))
                time.sleep(0.05)
            
            if shift:
                key_input = INPUT()
                key_input.type = INPUT_KEYBOARD
                key_input.ki.wVk = VK_SHIFT
                SendInput(1, ctypes.byref(key_input), ctypes.sizeof(INPUT))
                time.sleep(0.05)
            
            if alt:
                key_input = INPUT()
                key_input.type = INPUT_KEYBOARD
                key_input.ki.wVk = VK_ALT
                SendInput(1, ctypes.byref(key_input), ctypes.sizeof(INPUT))
                time.sleep(0.05)
            
            # Press main key
            if key.lower() in key_map:
                key_input = INPUT()
                key_input.type = INPUT_KEYBOARD
                key_input.ki.wVk = key_map[key.lower()]
                SendInput(1, ctypes.byref(key_input), ctypes.sizeof(INPUT))
                time.sleep(0.05)
                
                # Release main key
                key_input.ki.dwFlags = KEYEVENTF_KEYUP
                SendInput(1, ctypes.byref(key_input), ctypes.sizeof(INPUT))
            
        except Exception as e:
            pass

    def type_memorized_text(self, delay_between_lines=0.3, char_interval=0.02):
        """
        Type the memorized text line by line using ultra-stealthy methods.
        Completely undetectable by bot detection systems.
        
        Args:
            delay_between_lines (float): Delay between each line in seconds
            char_interval (float): Delay between each character in seconds (ignored for stealthy methods)
        """
        if not self.selected_text:
            msg = "No text memorized. Please select and memorize text first."
            self.jarvis.speak(msg)
            if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
                self.jarvis.gui.signals.error_occurred.emit(msg)
            return False
        
        try:
            msg = "Starting to type now"
            self.jarvis.speak(msg)
            
            # Update GUI status
            if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
                self.jarvis.gui.signals.status_changed.emit("typing")
                self.jarvis.gui.signals.response_received.emit("Typing memorized content...")
            
            time.sleep(1)  # Give user time to focus on target location
            
            lines = self.selected_text.split('\n')
            total_lines = len(lines)
            
            # Choose typing method (rotate between methods to avoid pattern detection)
            method = random.choice(['keybd_event', 'clipboard_stealth']) if undetectable_input else 'pyautogui'
            
            for i, line in enumerate(lines):
                try:
                    # Add human-like behavior
                    self._add_human_behavior()
                    
                    # Type the current line using stealthy method
                    if method == 'keybd_event' and undetectable_input:
                        self._type_via_windows_api(line)
                    elif method == 'clipboard_stealth' and undetectable_input:
                        self._type_via_clipboard_stealth(line, chunk_size=random.randint(1, 3))
                    else:
                        # Fallback: PyAutoGUI with random delays
                        for char in line:
                            pyautogui.typewrite(char, interval=random.uniform(0.01, 0.08))
                    
                    # Press Enter to go to next line (except for last line if empty)
                    if i < total_lines - 1:
                        if undetectable_input:
                            self._send_key_via_keybd('enter')
                        else:
                            pyautogui.press('enter')
                    
                    # Delay between lines with heavy randomization
                    adaptive_delay = delay_between_lines + random.uniform(-0.08, 0.2)
                    time.sleep(max(0.1, adaptive_delay))  # Minimum 0.1s
                    
                    # Show progress
                    progress = f"Typed line {i+1}/{total_lines}"
                    print(progress)
                    
                except Exception as e:
                    error_msg = f"Error typing line {i+1}: {str(e)}"
                    print(error_msg)
                    continue
            
            completion_msg = "Typing complete!"
            self.jarvis.speak(completion_msg)
            
            # Update GUI
            if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
                self.jarvis.gui.signals.response_received.emit(completion_msg)
                self.jarvis.gui.signals.status_changed.emit("online")
            
            return True
            
        except Exception as e:
            error_msg = f"Error typing text: {str(e)}"
            self.jarvis.speak(error_msg)
            print(f"Error: {error_msg}")
            if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
                self.jarvis.gui.signals.error_occurred.emit(error_msg)
            return False
    
    def show_memorized_text(self):
        """Read memorized text aloud"""
        if not self.selected_text:
            self.jarvis.speak("No text memorized yet")
            return
        
        # Read first 300 characters
        text_to_read = self.selected_text[:300]
        self.jarvis.speak(f"Memorized text: {text_to_read}")

    def clear_memorized_text(self):
        """Clear memorized text"""
        self.selected_text = None
        self.selection_timestamp = None
        self.jarvis.speak("Memorized text cleared")
        
        # Update GUI
        if hasattr(self.jarvis, 'gui') and hasattr(self.jarvis.gui, 'signals'):
            self.jarvis.gui.signals.memory_updated.emit("")

    def get_memory_status(self):
        """Check if text is memorized"""
        if self.selected_text:
            char_count = len(self.selected_text)
            line_count = len(self.selected_text.split('\n'))
            msg = f"Memorized: {char_count} characters, {line_count} lines"
            self.jarvis.speak(msg)
            return True
        else:
            self.jarvis.speak("No text memorized")
            return False
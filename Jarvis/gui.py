import sys
import threading
import time
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QTextEdit, 
                             QProgressBar, QFrame)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtGui import QFont, QColor

class JarvisSignals(QObject):
    """Signals for thread communication"""
    status_changed = pyqtSignal(str)
    listening_started = pyqtSignal()
    listening_stopped = pyqtSignal()
    speaking_started = pyqtSignal(str)
    speaking_stopped = pyqtSignal()
    command_processed = pyqtSignal(str)
    response_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    memory_updated = pyqtSignal(str)


class JarvisGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.signals = JarvisSignals()
        self.is_listening = False
        self.is_speaking = False
        self.animation_counter = 0
        self.init_ui()
        self.setup_signals()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("JARVIS - AI Desktop Assistant")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet(self.get_stylesheet())
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # ===== HEADER SECTION =====
        header_layout = QHBoxLayout()
        
        title_label = QLabel("🤖 JARVIS AI ASSISTANT")
        title_font = QFont("Arial", 24, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #00D4FF;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        self.status_dot = QLabel("●")
        self.status_dot.setFont(QFont("Arial", 20))
        self.status_dot.setStyleSheet("color: #FF0000;")
        header_layout.addWidget(self.status_dot)
        
        self.status_label = QLabel("Offline")
        self.status_label.setFont(QFont("Arial", 12, QFont.Bold))
        header_layout.addWidget(self.status_label)
        
        main_layout.addLayout(header_layout)
        
        # ===== LISTENING SECTION =====
        listening_frame = self.create_frame("🎤 Listening Status")
        listening_layout = listening_frame.layout()
        
        self.listening_indicator = QLabel("Not Listening")
        self.listening_indicator.setFont(QFont("Arial", 13, QFont.Bold))
        self.listening_indicator.setAlignment(Qt.AlignCenter)
        self.listening_indicator.setMinimumHeight(40)
        listening_layout.addWidget(self.listening_indicator)
        
        listening_layout.addWidget(QLabel("Audio Level:"))
        self.audio_level_bar = QProgressBar()
        self.audio_level_bar.setMinimum(0)
        self.audio_level_bar.setMaximum(100)
        self.audio_level_bar.setValue(0)
        self.audio_level_bar.setStyleSheet(self.get_progressbar_style())
        listening_layout.addWidget(self.audio_level_bar)
        
        main_layout.addWidget(listening_frame)
        
        # ===== MEMORY SECTION =====
        memory_frame = self.create_frame("💾 Memory Status")
        memory_layout = memory_frame.layout()
        
        self.memory_display = QLabel("No text memorized yet")
        self.memory_display.setFont(QFont("Arial", 11))
        self.memory_display.setStyleSheet("color: #FFD700;")
        memory_layout.addWidget(self.memory_display)
        
        main_layout.addWidget(memory_frame)
        
        # ===== COMMAND DISPLAY SECTION =====
        command_frame = self.create_frame("📝 Last Command")
        command_layout = command_frame.layout()
        
        self.command_display = QTextEdit()
        self.command_display.setReadOnly(True)
        self.command_display.setMaximumHeight(70)
        self.command_display.setStyleSheet(self.get_textedit_style())
        self.command_display.setText("Waiting for commands...")
        command_layout.addWidget(self.command_display)
        
        main_layout.addWidget(command_frame)
        
        # ===== RESPONSE SECTION =====
        response_frame = self.create_frame("🔊 Response & Feedback")
        response_layout = response_frame.layout()
        
        self.response_display = QTextEdit()
        self.response_display.setReadOnly(True)
        self.response_display.setStyleSheet(self.get_textedit_style())
        self.response_display.setText("Responses will appear here...")
        response_layout.addWidget(self.response_display)
        
        main_layout.addWidget(response_frame)
        
        # ===== CONTROL BUTTONS =====
        button_layout = QHBoxLayout()
        
        self.activate_btn = QPushButton("🎤 Activate")
        self.activate_btn.setFont(QFont("Arial", 11, QFont.Bold))
        self.activate_btn.setStyleSheet(self.get_button_style("#00D4FF", "#FFFFFF"))
        self.activate_btn.setMinimumHeight(45)
        self.activate_btn.clicked.connect(self.activate_listening)
        button_layout.addWidget(self.activate_btn)
        
        self.deactivate_btn = QPushButton("⏹️ Deactivate")
        self.deactivate_btn.setFont(QFont("Arial", 11, QFont.Bold))
        self.deactivate_btn.setStyleSheet(self.get_button_style("#FF0000", "#FFFFFF"))
        self.deactivate_btn.setMinimumHeight(45)
        self.deactivate_btn.clicked.connect(self.deactivate_listening)
        button_layout.addWidget(self.deactivate_btn)
        
        self.memory_btn = QPushButton("💾 Memorize")
        self.memory_btn.setFont(QFont("Arial", 11, QFont.Bold))
        self.memory_btn.setStyleSheet(self.get_button_style("#FFD700", "#000000"))
        self.memory_btn.setMinimumHeight(45)
        self.memory_btn.clicked.connect(self.memorize_selection)
        button_layout.addWidget(self.memory_btn)
        
        self.type_btn = QPushButton("⌨️ Type Now")
        self.type_btn.setFont(QFont("Arial", 11, QFont.Bold))
        self.type_btn.setStyleSheet(self.get_button_style("#00FF00", "#000000"))
        self.type_btn.setMinimumHeight(45)
        self.type_btn.clicked.connect(self.type_memorized)
        button_layout.addWidget(self.type_btn)
        
        self.clear_btn = QPushButton("🗑️ Clear")
        self.clear_btn.setFont(QFont("Arial", 11, QFont.Bold))
        self.clear_btn.setStyleSheet(self.get_button_style("#8800FF", "#FFFFFF"))
        self.clear_btn.setMinimumHeight(45)
        self.clear_btn.clicked.connect(self.clear_logs)
        button_layout.addWidget(self.clear_btn)
        
        main_layout.addLayout(button_layout)
        
        # ===== FOOTER =====
        footer_label = QLabel("✨ Say 'Activate' or click Activate • Select text and Memorize • Click Type Now to type")
        footer_label.setFont(QFont("Arial", 9))
        footer_label.setStyleSheet("color: #888888;")
        footer_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(footer_label)
        
        # Setup animation timer
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.update_listening_animation)
        
    def create_frame(self, title):
        """Create a styled frame with title"""
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: #1a1a2e;
                border: 2px solid #16213e;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        layout = QVBoxLayout(frame)
        
        title_label = QLabel(title)
        title_label.setFont(QFont("Arial", 13, QFont.Bold))
        title_label.setStyleSheet("color: #00D4FF;")
        layout.addWidget(title_label)
        layout.setContentsMargins(15, 15, 15, 15)
        
        return frame
    
    def setup_signals(self):
        """Connect signal handlers"""
        self.signals.status_changed.connect(self.on_status_changed)
        self.signals.listening_started.connect(self.on_listening_started)
        self.signals.listening_stopped.connect(self.on_listening_stopped)
        self.signals.speaking_started.connect(self.on_speaking_started)
        self.signals.speaking_stopped.connect(self.on_speaking_stopped)
        self.signals.command_processed.connect(self.on_command_processed)
        self.signals.response_received.connect(self.on_response_received)
        self.signals.error_occurred.connect(self.on_error_occurred)
        self.signals.memory_updated.connect(self.on_memory_updated)
    
    def on_status_changed(self, status):
        """Update status indicator"""
        if status == "online":
            self.status_dot.setStyleSheet("color: #00FF00;")
            self.status_label.setText("Online")
        elif status == "listening":
            self.status_dot.setStyleSheet("color: #FFD700;")
            self.status_label.setText("Listening...")
        elif status == "processing":
            self.status_dot.setStyleSheet("color: #00D4FF;")
            self.status_label.setText("Processing...")
        elif status == "speaking":
            self.status_dot.setStyleSheet("color: #FF00FF;")
            self.status_label.setText("Speaking...")
        elif status == "typing":
            self.status_dot.setStyleSheet("color: #00FF00;")
            self.status_label.setText("Typing...")
        else:
            self.status_dot.setStyleSheet("color: #FF0000;")
            self.status_label.setText("Offline")
    
    def on_listening_started(self):
        """Handle listening start"""
        self.is_listening = True
        self.signals.status_changed.emit("listening")
        self.animation_timer.start(200)
        self.listening_indicator.setText("🎤 Listening... Say something!")
    
    def on_listening_stopped(self):
        """Handle listening stop"""
        self.is_listening = False
        self.animation_timer.stop()
        self.listening_indicator.setText("Not Listening")
        self.audio_level_bar.setValue(0)
        self.signals.status_changed.emit("online")
    
    def on_speaking_started(self, text):
        """Handle speaking start"""
        self.is_speaking = True
        self.signals.status_changed.emit("speaking")
        preview = text[:60] + "..." if len(text) > 60 else text
        self.listening_indicator.setText(f"🔊 Speaking: {preview}")
    
    def on_speaking_stopped(self):
        """Handle speaking stop"""
        self.is_speaking = False
        self.listening_indicator.setText("Not Speaking")
        self.signals.status_changed.emit("online")
    
    def on_command_processed(self, command):
        """Display processed command"""
        timestamp = time.strftime('%H:%M:%S')
        self.command_display.setText(f"[{timestamp}] {command}")
        self.signals.status_changed.emit("processing")
    
    def on_response_received(self, response):
        """Display response"""
        current_text = self.response_display.toPlainText()
        timestamp = time.strftime('%H:%M:%S')
        new_text = f"[{timestamp}] {response}\n\n" + current_text
        
        # Limit to last 5 responses
        lines = new_text.split('\n\n')[:5]
        self.response_display.setText('\n\n'.join(lines))
        self.signals.status_changed.emit("online")
    
    def on_error_occurred(self, error):
        """Display error"""
        timestamp = time.strftime('%H:%M:%S')
        current_text = self.response_display.toPlainText()
        new_text = f"[{timestamp}] ❌ ERROR: {error}\n\n" + current_text
        self.response_display.setText(new_text)
        self.signals.status_changed.emit("online")
    
    def on_memory_updated(self, text):
        """Update memory display"""
        preview = text[:80] + "..." if len(text) > 80 else text
        char_count = len(text)
        line_count = len(text.split('\n'))
        self.memory_display.setText(
            f"✓ Memorized: {char_count} chars, {line_count} lines\n"
            f"Preview: {preview}"
        )
    
    def update_listening_animation(self):
        """Animate listening indicator"""
        if self.is_listening:
            animation_frames = ["🎤 Listening |", "🎤 Listening /", "🎤 Listening —", "🎤 Listening \\"]
            self.listening_indicator.setText(animation_frames[self.animation_counter % 4])
            self.animation_counter += 1
            
            import random
            level = random.randint(20, 100)
            self.audio_level_bar.setValue(level)
    
    def activate_listening(self):
        """Activate listening"""
        self.signals.listening_started.emit()
    
    def deactivate_listening(self):
        """Deactivate listening"""
        self.signals.listening_stopped.emit()
    
    def memorize_selection(self):
        """Memorize selected text"""
        if hasattr(self, 'jarvis_core'):
            self.jarvis_core.screen_reader.capture_and_memorize_selection()
    
    def type_memorized(self):
        """Type memorized text"""
        if hasattr(self, 'jarvis_core'):
            self.signals.status_changed.emit("typing")
            self.jarvis_core.screen_reader.type_memorized_text()
    
    def clear_logs(self):
        """Clear log displays"""
        self.command_display.setText("Waiting for commands...")
        self.response_display.setText("Responses will appear here...")
        self.audio_level_bar.setValue(0)
        self.memory_display.setText("No text memorized yet")
    
    @staticmethod
    def get_stylesheet():
        """Return dark theme stylesheet"""
        return """
            QMainWindow {
                background-color: #0f0f1e;
            }
            QWidget {
                background-color: #0f0f1e;
                color: #FFFFFF;
            }
            QLabel {
                color: #FFFFFF;
            }
            QTextEdit {
                background-color: #0f3460;
                color: #FFFFFF;
                border: 1px solid #00D4FF;
                border-radius: 5px;
                padding: 8px;
            }
            QPushButton {
                border-radius: 5px;
                font-weight: bold;
                cursor: pointer;
            }
            QPushButton:hover {
                opacity: 0.85;
            }
            QPushButton:pressed {
                opacity: 0.7;
            }
        """
    
    @staticmethod
    def get_textedit_style():
        """Get text edit style"""
        return """
            QTextEdit {
                background-color: #0f3460;
                color: #FFFFFF;
                border: 1px solid #00D4FF;
                border-radius: 5px;
                padding: 8px;
                font-size: 11px;
            }
        """
    
    @staticmethod
    def get_progressbar_style():
        """Get progress bar style"""
        return """
            QProgressBar {
                background-color: #0f3460;
                border: 1px solid #00D4FF;
                border-radius: 5px;
                height: 20px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00D4FF, stop:1 #0099FF);
                border-radius: 5px;
            }
        """
    
    @staticmethod
    def get_button_style(bg_color, text_color):
        """Generate button style"""
        return f"""
            QPushButton {{
                background-color: {bg_color};
                color: {text_color};
                border: none;
                border-radius: 5px;
                font-weight: bold;
                padding: 10px;
            }}
            QPushButton:hover {{
                background-color: {bg_color}CC;
            }}
            QPushButton:pressed {{
                background-color: {bg_color}88;
            }}
        """

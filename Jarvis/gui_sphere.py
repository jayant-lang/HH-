"""
Advanced Holographic Energy Sphere - JARVIS Style
Interactive sound wave animations for speaking and listening
"""

import sys
import math
import numpy as np
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtOpenGL import QGLWidget
from OpenGL.GL import *
from OpenGL.GLU import *
import random

class SphereSignals(QObject):
    """Signals for sphere GUI communication"""
    status_changed = pyqtSignal(str)
    listening_started = pyqtSignal()
    listening_stopped = pyqtSignal()
    speaking_started = pyqtSignal(str)
    speaking_stopped = pyqtSignal()
    command_processed = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    memory_updated = pyqtSignal(str)
    response_received = pyqtSignal(str)


class SoundWave:
    """Sound wave ring animation"""
    def __init__(self, color, radius, wave_type='listening'):
        self.base_color = list(color)
        self.radius = radius
        self.age = 0
        self.lifetime = 1.5
        self.wave_type = wave_type
        self.segments = 64
    
    def update(self, dt):
        """Update wave age"""
        self.age += dt
    
    def is_alive(self):
        """Check if wave still visible"""
        return self.age < self.lifetime
    
    def render(self):
        """Render sound wave"""
        # Calculate expansion and fade
        progress = self.age / self.lifetime
        expansion = progress * 0.6
        alpha = (1 - progress) * self.base_color[3]
        
        # Draw wave ring
        radius = self.radius * (1 + expansion)
        
        glLineWidth(2.0)
        glBegin(GL_LINE_LOOP)
        
        color = self.base_color.copy()
        color[3] = alpha
        glColor4f(*color)
        
        for i in range(self.segments):
            angle = (2 * math.pi * i) / self.segments
            
            # Wave undulation
            wave_height = 0.1 * math.sin(angle * 3 + self.age * 5)
            
            x = (radius + wave_height) * math.cos(angle)
            z = (radius + wave_height) * math.sin(angle)
            y = 0.05 * math.sin(self.age * 3)
            
            glVertex3f(x, y, z)
        
        glEnd()
        glLineWidth(1.0)


class EnhancedRedCore:
    """Enhanced red core with sound wave ribbons"""
    def __init__(self):
        self.sound_waves = []
        self.ribbon_offset = 0
        self.ribbons_count = 4
    
    def add_sound_wave(self, wave_type='listening'):
        """Add a sound wave emanating from core"""
        color_listening = [0.0, 1.0, 0.7, 0.8]
        color_speaking = [1.0, 0.3, 0.1, 0.8]
        
        color = color_speaking if wave_type == 'speaking' else color_listening
        wave = SoundWave(color, 0.25, wave_type)
        self.sound_waves.append(wave)
    
    def update(self, dt):
        """Update sound waves"""
        for wave in self.sound_waves:
            wave.update(dt)
        
        # Remove dead waves
        self.sound_waves = [w for w in self.sound_waves if w.is_alive()]
        
        self.ribbon_offset += dt * 2
    
    def render(self, time_elapsed, is_speaking):
        """Render enhanced core with ribbons and waves"""
        # Soft pulsing effect
        pulse = 0.6 + 0.4 * math.sin(time_elapsed * 2.5)
        
        if is_speaking:
            pulse = 0.8 + 0.3 * math.sin(time_elapsed * 3.5)
        
        # Main core glow point
        glColor4f(1.0, 0.15, 0.05, 0.95 * pulse)
        glPointSize(35.0 * pulse)
        glBegin(GL_POINTS)
        glVertex3f(0, 0, 0)
        glEnd()
        
        # Inner bright core
        glColor4f(1.0, 0.4, 0.1, 0.85 * pulse)
        glPointSize(18.0 * pulse)
        glBegin(GL_POINTS)
        glVertex3f(0, 0, 0)
        glEnd()
        
        # Core sphere glow
        glColor4f(1.0, 0.2, 0.05, 0.35 * pulse)
        quad = gluNewQuadric()
        gluQuadricDrawStyle(quad, GLU_FILL)
        gluSphere(quad, 0.25 * (0.8 + 0.3 * pulse), 24, 24)
        
        # Draw red spiral ribbons around core
        self.render_core_ribbons(time_elapsed, pulse, is_speaking)
        
        # Render sound waves
        for wave in self.sound_waves:
            wave.render()
    
    def render_core_ribbons(self, time_elapsed, pulse, is_speaking):
        """Render flowing ribbons around core"""
        for ribbon_idx in range(self.ribbons_count):
            phase = (ribbon_idx / self.ribbons_count) * 2 * math.pi
            
            glLineWidth(1.5)
            glBegin(GL_LINE_STRIP)
            
            intensity = 0.7 if is_speaking else 0.5
            glColor4f(1.0, 0.3, 0.1, intensity * pulse)
            
            segments = 80
            for i in range(segments):
                angle = (2 * math.pi * i) / segments
                
                # Spiral around core
                height = 0.15 * math.sin(angle * 2 + time_elapsed + phase)
                radius = 0.25 + 0.1 * math.sin(angle + phase)
                
                x = radius * math.cos(angle)
                y = height
                z = radius * math.sin(angle)
                
                glVertex3f(x, y, z)
            
            glEnd()


class InteractiveHolographicSphere(QGLWidget):
    """Enhanced interactive holographic sphere with sound waves"""
    
    def __init__(self, signals):
        super().__init__()
        self.signals = signals
        
        self.is_listening = False
        self.is_speaking = False
        self.time_elapsed = 0
        
        # Core parameters
        self.shell_radius = 1.1
        self.enhanced_core = EnhancedRedCore()
        
        # Rotation
        self.rot_x = 0
        self.rot_y = 0
        self.rot_z = 0
        
        # Audio activity
        self.sound_wave_cooldown = 0
        self.sound_wave_interval = 0.3  # seconds between waves
        
        self.setGeometry(0, 0, 1400, 900)
        self.setWindowTitle("JARVIS")
        self.setStyleSheet("background-color: #000000;")
        
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.animate)
        self.animation_timer.start(16)
        
        self.signals.listening_started.connect(self.on_listening_started)
        self.signals.listening_stopped.connect(self.on_listening_stopped)
        self.signals.speaking_started.connect(self.on_speaking_started)
        self.signals.speaking_stopped.connect(self.on_speaking_stopped)
    
    def initializeGL(self):
        """Initialize OpenGL"""
        glClearColor(0.0, 0.0, 0.0, 1.0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glEnable(GL_POINT_SMOOTH)
        glHint(GL_POINT_SMOOTH_HINT, GL_NICEST)
        glEnable(GL_LINE_SMOOTH)
        glHint(GL_LINE_SMOOTH_HINT, GL_NICEST)
    
    def resizeGL(self, w, h):
        """Handle resize"""
        if h == 0:
            h = 1
        glViewport(0, 0, w, h)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45, w / h, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
    
    def paintGL(self):
        """Render the interactive holographic sphere"""
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glLoadIdentity()
        glTranslatef(0, 0, -4)
        
        glRotatef(self.rot_x, 1, 0, 0)
        glRotatef(self.rot_y, 0, 1, 0)
        glRotatef(self.rot_z, 0, 0, 1)
        
        glDisable(GL_LIGHTING)
        
        # Render outer shell
        self.render_outer_shell()
        
        # Render enhanced core with sound waves
        self.enhanced_core.render(self.time_elapsed, self.is_speaking)
    
    def render_outer_shell(self):
        """Render green outer shell with enhanced visuals"""
        # Draw multiple concentric rings
        num_rings = 4
        
        for ring_idx in range(num_rings):
            ring_radius = self.shell_radius * (0.85 + ring_idx * 0.05)
            segments = 120
            
            glLineWidth(1.5 + ring_idx * 0.3)
            glBegin(GL_LINE_LOOP)
            
            intensity = 0.8 - ring_idx * 0.15
            
            if self.is_listening:
                # Cyan when listening
                glColor4f(0.0, 1.0, 0.7, intensity)
            else:
                # Green when idle/speaking
                glColor4f(0.2, 0.95, 0.5, intensity * 0.8)
            
            for i in range(segments):
                angle = (2 * math.pi * i) / segments
                
                # Undulating wave pattern
                wave_height = 0.12 * math.sin(angle * 3 + self.time_elapsed * 1.5)
                
                x = (ring_radius + wave_height * 0.1) * math.cos(angle)
                z = (ring_radius + wave_height * 0.1) * math.sin(angle)
                y = wave_height * 0.15
                
                glVertex3f(x, y, z)
            
            glEnd()
        
        # Draw spiral ribbons around outer shell
        num_spirals = 3
        for spiral_idx in range(num_spirals):
            phase_offset = (spiral_idx / num_spirals) * 2 * math.pi
            
            glLineWidth(1.2)
            glBegin(GL_LINE_STRIP)
            
            if self.is_listening:
                glColor4f(0.0, 1.0, 0.7, 0.6)
            else:
                glColor4f(0.2, 0.95, 0.5, 0.5)
            
            segments = 200
            for i in range(segments):
                t = (i / segments) * 4 * math.pi
                angle = t + phase_offset
                
                # Spiral with wave modulation
                radius = self.shell_radius + 0.08 * math.sin(t * 2 + self.time_elapsed)
                height = 0.15 * math.sin(t + self.time_elapsed * 1.2)
                
                x = radius * math.cos(angle)
                y = height
                z = radius * math.sin(angle)
                
                glVertex3f(x, y, z)
            
            glEnd()
    
    def animate(self):
        """Update animation"""
        dt = 0.016
        self.time_elapsed += dt
        self.sound_wave_cooldown -= dt
        
        # Update core
        self.enhanced_core.update(dt)
        
        # Emit sound waves
        if self.sound_wave_cooldown <= 0:
            if self.is_listening:
                self.enhanced_core.add_sound_wave('listening')
                self.sound_wave_cooldown = self.sound_wave_interval
            elif self.is_speaking:
                self.enhanced_core.add_sound_wave('speaking')
                self.sound_wave_cooldown = self.sound_wave_interval * 0.7
        
        # Update rotation
        if self.is_listening:
            self.rot_x += 0.5
            self.rot_y += 0.9
            self.rot_z += 0.3
        elif self.is_speaking:
            self.rot_x += 0.7
            self.rot_y += 1.2
            self.rot_z += 0.5
        else:
            self.rot_x += 0.15
            self.rot_y += 0.35
            self.rot_z += 0.1
        
        self.update()
    
    def on_listening_started(self):
        """Listening started - emit listening waves"""
        self.is_listening = True
        self.is_speaking = False
        self.sound_wave_cooldown = 0
    
    def on_listening_stopped(self):
        """Listening stopped"""
        self.is_listening = False
    
    def on_speaking_started(self, text):
        """Speaking started - emit speaking waves"""
        self.is_speaking = True
        self.is_listening = False
        self.sound_wave_cooldown = 0
    
    def on_speaking_stopped(self):
        """Speaking stopped"""
        self.is_speaking = False
    
    def keyPressEvent(self, event):
        """Handle key press"""
        if event.key() == Qt.Key_Escape:
            self.close()


class JarvisSpherGUI(QMainWindow):
    """Main JARVIS window"""
    
    def __init__(self, jarvis_core=None):
        super().__init__()
        self.jarvis_core = jarvis_core
        self.signals = SphereSignals()
        
        self.sphere_gl = InteractiveHolographicSphere(self.signals)
        
        self.setWindowTitle("JARVIS - AI Desktop Assistant")
        self.setGeometry(0, 0, 1400, 900)
        self.setStyleSheet("background-color: #000000;")
        self.setCentralWidget(self.sphere_gl)
        
        self.monitor_timer = QTimer()
        self.monitor_timer.timeout.connect(self.check_state)
        self.monitor_timer.start(100)
    
    def check_state(self):
        """Monitor Jarvis state"""
        if not self.jarvis_core:
            return
        
        try:
            if hasattr(self.jarvis_core, 'is_active'):
                if self.jarvis_core.is_active:
                    if not self.sphere_gl.is_listening:
                        self.signals.listening_started.emit()
                else:
                    if self.sphere_gl.is_listening:
                        self.signals.listening_stopped.emit()
        except:
            pass
    
    def closeEvent(self, event):
        """Close event"""
        if self.jarvis_core:
            self.jarvis_core.is_active = False
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    gui = JarvisSpherGUI()
    gui.show()
    sys.exit(app.exec_())

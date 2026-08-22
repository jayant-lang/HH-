#!/usr/bin/env python3
"""
JARVIS - AI Desktop Assistant with Interactive 3D Sphere GUI
Start the complete system with OpenGL sphere visualization
"""

import sys
import os
from PyQt5.QtWidgets import QApplication
from jarvis import JarvisCore
from gui_sphere import JarvisSpherGUI

def main():
    """Main entry point"""
    print("=" * 60)
    print("🤖 JARVIS - AI Desktop Assistant (Sphere Edition)")
    print("=" * 60)
    print("\n✓ Initializing PyQt5 Application...")
    
    # Create Qt application
    app = QApplication(sys.argv)
    
    print("✓ Initializing Jarvis Core System...")
    
    # Initialize Jarvis
    jarvis = JarvisCore()
    
    print("✓ Loading Interactive Sphere GUI...")
    
    # Create and show sphere GUI
    gui = JarvisSpherGUI(jarvis_core=jarvis)
    gui.show()
    
    print("\n✓ Starting listening thread...")
    
    # Start the listening thread
    jarvis.start_listening()
    
    print("✓ System Ready!")
    print("\nInteractive Sphere Controls:")
    print("  • Mouse drag: Rotate sphere")
    print("  • Mouse wheel: Zoom in/out")
    print("  • Cyan glow: Listening mode")
    print("  • Red glow: Speaking mode")
    print("  • Green idle: Ready state")
    print("\nVoice Commands:")
    print("  • 'Activate' - Start listening")
    print("  • 'Memorize' - Capture selected text")
    print("  • 'Type now' - Type with normal speed")
    print("  • 'Type fast' - Type quickly")
    print("  • 'Type slow' - Type slowly (undetectable)")
    print("  • 'Memory status' - Check memorized content")
    print("\n" + "=" * 60 + "\n")
    
    # Run the application
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()

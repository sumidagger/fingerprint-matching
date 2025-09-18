#!/usr/bin/env python3
"""
Start both Backend and Frontend servers
"""

import subprocess
import sys
import time
import threading
import os
from pathlib import Path

def start_backend():
    """Start the backend server"""
    print("🔧 Starting Backend Server...")
    backend_dir = Path(__file__).parent / "backend"
    try:
        subprocess.run([sys.executable, "main.py"], cwd=backend_dir, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Backend server failed: {e}")
    except KeyboardInterrupt:
        print("🛑 Backend server stopped")

def start_frontend():
    """Start the frontend server"""
    print("🎨 Starting Frontend Server...")
    try:
        subprocess.run([sys.executable, "start_frontend.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Frontend server failed: {e}")
    except KeyboardInterrupt:
        print("🛑 Frontend server stopped")

def main():
    """Start both servers"""
    print("🚀 Starting Fingerprint App...")
    print("=" * 50)
    
    # Start backend in a separate thread
    backend_thread = threading.Thread(target=start_backend, daemon=True)
    backend_thread.start()
    
    # Wait a moment for backend to start
    time.sleep(2)
    
    # Start frontend in main thread
    try:
        start_frontend()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down servers...")
        print("✅ Application stopped")

if __name__ == "__main__":
    main()

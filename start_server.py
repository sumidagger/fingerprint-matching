#!/usr/bin/env python3
"""
Quick startup script for the R307 fingerprint system
"""

import subprocess
import sys
import os
import time

def main():
    print("=== Starting R307 Fingerprint System ===")
    
    # Change to backend directory
    backend_dir = os.path.join(os.path.dirname(__file__), 'backend')
    os.chdir(backend_dir)
    
    print(f"Working directory: {os.getcwd()}")
    
    # Start the server
    print("Starting FastAPI server...")
    try:
        subprocess.run([sys.executable, "main.py"], check=True)
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as e:
        print(f"Error starting server: {e}")

if __name__ == "__main__":
    main()

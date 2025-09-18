#!/usr/bin/env python3
"""
Simple HTTP Server for Frontend
Serves the fingerprint app frontend on port 3000
"""

import http.server
import socketserver
import os
import sys
from pathlib import Path

# Configuration
PORT = 3000
FRONTEND_DIR = Path(__file__).parent

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Custom handler to serve files with proper MIME types"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=FRONTEND_DIR, **kwargs)
    
    def end_headers(self):
        # Add CORS headers to allow communication with backend
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()
    
    def do_OPTIONS(self):
        # Handle preflight requests
        self.send_response(200)
        self.end_headers()

def main():
    """Start the frontend server"""
    print(f"🚀 Starting Frontend Server...")
    print(f"📁 Serving files from: {FRONTEND_DIR}")
    print(f"🌐 Frontend URL: http://localhost:{PORT}")
    print(f"🔗 Backend API: http://localhost:8000")
    print(f"📋 Available files:")
    
    # List available HTML files
    html_files = list(FRONTEND_DIR.glob("*.html"))
    for html_file in html_files:
        print(f"   - {html_file.name}")
    
    print(f"\n💡 To access the app:")
    print(f"   - Main app: http://localhost:{PORT}/index.html")
    print(f"   - Alternative: http://localhost:{PORT}/sumi.html")
    print(f"\n⏹️  Press Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        with socketserver.TCPServer(("", PORT), CustomHTTPRequestHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print(f"\n🛑 Server stopped by user")
    except OSError as e:
        if e.errno == 10048:  # Port already in use on Windows
            print(f"❌ Error: Port {PORT} is already in use!")
            print(f"💡 Try a different port or stop the process using port {PORT}")
        else:
            print(f"❌ Error starting server: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

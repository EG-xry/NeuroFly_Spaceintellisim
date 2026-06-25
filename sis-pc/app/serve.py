#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SpaceIntelliSim development server -- forcibly disables caching
Every request returns no-cache headers so the browser always fetches the latest code.
Usage: python3 serve.py then open http://localhost:8000 in the browser
"""
import http.server, socketserver, os, webbrowser, sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
os.chdir(os.path.dirname(os.path.abspath(__file__)))

class ReuseTCPServer(socketserver.TCPServer):
    allow_reuse_address = True # Avoids "Address already in use" on restart

class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Key point: disable all caching
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()
    def log_message(self, fmt, *args):
        pass # Silence logging

with ReuseTCPServer(("", PORT), NoCacheHandler) as httpd:
    url = f"http://localhost:{PORT}/index.html"
    print(f"SpaceIntelliSim development server (caching disabled)")
    print(f" Open: {url}")
    print(f" Every refresh loads the latest code; Ctrl+C to stop")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped")

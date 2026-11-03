#!/usr/bin/env python3
"""
PiSprinter - Main Flask Web Application
Provides real-time API, mobile web dashboard, and detailed DHCP metrics.
"""

import os
import sys
import time
import threading
import subprocess
from flask import Flask, jsonify, render_template_string, request, redirect

from network_detector import get_full_diagnostics, ETH_INTERFACE

app = Flask(__name__, static_folder="../frontend/static", static_url_path="/static")

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_FILE = os.path.join(BASE_DIR, "..", "frontend", "index.html")

def load_template():
    if os.path.exists(HTML_FILE):
        with open(HTML_FILE, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>PiSprinter</h1><p>index.html not found</p>"

@app.route("/")
def index():
    """Main diagnostic dashboard."""
    return render_template_string(load_template())

@app.route("/api/status")
def api_status():
    """Returns current link, LLDP/CDP, and detailed DHCP diagnostic status."""
    return jsonify(get_full_diagnostics())

# --- Clean System Shutdown ---
@app.route("/api/shutdown", methods=["POST"])
def api_shutdown():
    """Triggers a clean system shutdown."""
    def do_shutdown():
        time.sleep(1)
        subprocess.run(["systemctl", "poweroff"])
    
    threading.Thread(target=do_shutdown, daemon=True).start()
    return jsonify({"status": "shutting_down", "message": "Le Raspberry Pi s'éteint..."})

# --- Captive Portal handlers (iOS, Android, Windows) ---
@app.route("/hotspot-detect.html")
@app.route("/generate_204")
@app.route("/gen_204")
@app.route("/ncsi.txt")
@app.route("/connecttest.txt")
@app.route("/canonical.html")
def captive_redirect():
    """Redirects smartphone captive-portal queries to the PiSprinter dashboard."""
    return redirect("/", code=302)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 80))
    app.run(host="0.0.0.0", port=port, debug=False)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MyAnimeList Flask Web Dashboard
Run this script to start the web server.
"""

import sys
import os
import webbrowser
import time
import threading

def open_browser():
    """Open browser after a short delay."""
    time.sleep(2)
    webbrowser.open('http://localhost:5000')

if __name__ == '__main__':
    print("🎌 MyAnimeList Web Dashboard")
    print("=" * 50)
    print("Starting Flask web server...")
    print("Dashboard will be available at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        # Open browser in a separate thread
        browser_thread = threading.Thread(target=open_browser)
        browser_thread.daemon = True
        browser_thread.start()
        
        # Import and run Flask app
        from app import app
        app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("Make sure all required modules are installed:")
        print("  pip install flask requests")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        sys.exit(1)

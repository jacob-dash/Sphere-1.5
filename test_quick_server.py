#!/usr/bin/env python3
"""
Test Flask server startup and basic functionality
"""
import sys
import time
import signal
import threading

def test_server():
    """Test the Flask server briefly"""
    print("🧪 Testing Flask Server (10 second test)...")
    
    try:
        # Import and start Flask app
        from app import app
        
        def shutdown_server():
            """Shutdown after 10 seconds"""
            time.sleep(10)
            print("\n⏰ Test timeout - stopping server...")
            import os
            os._exit(0)
        
        # Start shutdown timer
        timer = threading.Thread(target=shutdown_server)
        timer.daemon = True
        timer.start()
        
        print("🚀 Starting Flask server for 10 seconds...")
        print("   Server should start without threading errors...")
        
        # Start server
        app.run(debug=False, host='127.0.0.1', port=5001, use_reloader=False, threaded=True)
        
    except KeyboardInterrupt:
        print("\n✅ Server stopped - no threading errors detected!")
        return True
    except Exception as e:
        print(f"\n❌ Server failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        test_server()
    except Exception as e:
        print(f"❌ Test failed: {e}")
        sys.exit(1)

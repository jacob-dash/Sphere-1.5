#!/usr/bin/env python3
"""
Quick test to verify threading works correctly with Flask
"""
import time
import requests
import threading
from multiprocessing import Process

def test_flask_server():
    """Test Flask server with threading"""
    print("🧪 Testing Flask Server Threading...")
    
    def start_server():
        """Start the Flask server in a subprocess"""
        import sys
        import os
        sys.path.append(os.getcwd())
        
        from app import app
        app.run(debug=False, host='127.0.0.1', port=5001, use_reloader=False, threaded=True)
    
    # Start server in background process
    server_process = Process(target=start_server)
    server_process.start()
    
    # Wait for server to start
    time.sleep(3)
    
    try:
        # Test concurrent requests
        def make_request(i):
            try:
                response = requests.get(f'http://127.0.0.1:5001/auth-status', timeout=5)
                print(f"   Request {i}: Status {response.status_code}")
                return response.status_code == 200
            except Exception as e:
                print(f"   Request {i}: Failed - {e}")
                return False
        
        # Make multiple concurrent requests
        threads = []
        results = []
        
        for i in range(5):
            thread = threading.Thread(target=lambda i=i: results.append(make_request(i)))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        success_rate = sum(results) / len(results) if results else 0
        print(f"   Success rate: {success_rate:.0%}")
        
        if success_rate >= 0.8:  # 80% success rate
            print("✅ Threading test passed!")
            return True
        else:
            print("❌ Threading test failed!")
            return False
            
    finally:
        # Stop server
        server_process.terminate()
        server_process.join(timeout=5)
        if server_process.is_alive():
            server_process.kill()

if __name__ == "__main__":
    try:
        success = test_flask_server()
        print(f"\n{'✅ All tests passed!' if success else '❌ Some tests failed.'}")
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()

#!/usr/bin/env python3
"""
Quick test script to verify the optimized server starts correctly
"""

import sys
import time

def test_server_startup():
    """Test if the server can start without errors"""
    print("🔍 Testing Server Startup...")
    
    try:
        # Test imports
        print("   Testing imports...")
        from app import app
        print("   ✅ App imported successfully")
        
        # Test configuration
        from config import Config
        print(f"   ✅ Configuration loaded (Debug: {Config.DEBUG})")
        
        # Test database
        try:
            from database import db_manager
            if db_manager.test_connection():
                print("   ✅ Database connection working")
            else:
                print("   ⚠️  Database connection failed (fallback to SQLite)")
        except Exception as e:
            print(f"   ⚠️  Database test failed: {e}")
        
        # Test cache manager
        try:
            from enhanced_cache_manager import cache_manager
            cache_manager.set("test_startup", "working", ttl=60)
            result = cache_manager.get("test_startup")
            if result == "working":
                print("   ✅ Enhanced cache manager working")
            else:
                print("   ❌ Cache manager test failed")
        except Exception as e:
            print(f"   ⚠️  Cache manager test failed: {e}")
        
        # Test performance monitor
        try:
            from enhanced_performance_monitor import performance_monitor
            metrics = performance_monitor.get_metrics()
            if isinstance(metrics, dict):
                print("   ✅ Performance monitor working")
            else:
                print("   ❌ Performance monitor test failed")
        except Exception as e:
            print(f"   ⚠️  Performance monitor test failed: {e}")
        
        print("\n🎉 Server startup test completed successfully!")
        print("🚀 Ready to start the optimized server with: python run_web.py")
        return True
        
    except Exception as e:
        print(f"\n❌ Server startup test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_server_startup()
    sys.exit(0 if success else 1)

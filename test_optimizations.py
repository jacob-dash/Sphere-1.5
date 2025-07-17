#!/usr/bin/env python3
"""
Test script to validate all optimization components are working correctly.
"""
import sys
import time
import json
import traceback
from pathlib import Path

def test_database():
    """Test database connectivity and operations."""
    print("🔍 Testing Database Operations...")
    try:
        from database import db_manager
        
        # Test connection
        if db_manager.test_connection():
            print("✅ Database connection: SUCCESS")
        else:
            print("❌ Database connection: FAILED")
            return False
            
        # Test cache operations
        test_key = "test_optimization"
        test_value = {"message": "optimization test", "timestamp": time.time()}
        
        # Set cache
        db_manager.set_cache(test_key, test_value, ttl=60)
        print("✅ Cache SET operation: SUCCESS")
        
        # Get cache
        retrieved = db_manager.get_cache(test_key)
        if retrieved and retrieved.get("message") == "optimization test":
            print("✅ Cache GET operation: SUCCESS")
        else:
            print("❌ Cache GET operation: FAILED")
            return False
            
        # Test metrics storage
        metrics = {
            "request_count": 1,
            "response_time": 0.123,
            "memory_usage": 45.6,
            "cache_hits": 1
        }
        db_manager.store_performance_metrics(metrics)
        print("✅ Performance metrics storage: SUCCESS")
        
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        traceback.print_exc()
        return False

def test_cache_manager():
    """Test enhanced cache manager."""
    print("\n🔍 Testing Enhanced Cache Manager...")
    try:
        from enhanced_cache_manager import cache_manager
        
        # Test L1 cache
        cache_manager.set("test_l1", {"data": "level1"}, ttl=60)
        result = cache_manager.get("test_l1")
        if result and result.get("data") == "level1":
            print("✅ L1 Memory cache: SUCCESS")
        else:
            print("❌ L1 Memory cache: FAILED")
            return False
            
        # Test cache invalidation
        cache_manager.invalidate_pattern("test_*")
        print("✅ Cache invalidation: SUCCESS")
        
        # Test statistics
        stats = cache_manager.get_statistics()
        if isinstance(stats, dict) and "total_requests" in stats:
            print("✅ Cache statistics: SUCCESS")
        else:
            print("❌ Cache statistics: FAILED")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Cache manager test failed: {e}")
        traceback.print_exc()
        return False

def test_optimization_middleware():
    """Test optimization middleware components."""
    print("\n🔍 Testing Optimization Middleware...")
    try:
        from optimization import CompressionMiddleware, ETagMiddleware, ResponseOptimizer
        
        # Test compression middleware
        compression = CompressionMiddleware()
        print("✅ CompressionMiddleware initialization: SUCCESS")
        
        # Test ETag middleware
        etag = ETagMiddleware()
        print("✅ ETagMiddleware initialization: SUCCESS")
        
        # Test response optimizer
        optimizer = ResponseOptimizer()
        print("✅ ResponseOptimizer initialization: SUCCESS")
        
        return True
        
    except Exception as e:
        print(f"❌ Optimization middleware test failed: {e}")
        traceback.print_exc()
        return False

def test_performance_monitor():
    """Test enhanced performance monitoring."""
    print("\n🔍 Testing Performance Monitor...")
    try:
        from enhanced_performance_monitor import performance_monitor
        
        # Test basic monitoring
        with performance_monitor.monitor_request("/test", "GET"):
            time.sleep(0.1)  # Simulate some work
            
        print("✅ Request monitoring: SUCCESS")
        
        # Test metrics collection
        metrics = performance_monitor.get_metrics()
        if isinstance(metrics, dict) and "total_requests" in metrics:
            print("✅ Metrics collection: SUCCESS")
        else:
            print("❌ Metrics collection: FAILED")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Performance monitor test failed: {e}")
        traceback.print_exc()
        return False

def test_static_files():
    """Test that all static optimization files exist."""
    print("\n🔍 Testing Static Files...")
    try:
        static_files = [
            "static/css/performance.css",
            "static/js/virtual-scroll.js"
        ]
        
        for file_path in static_files:
            full_path = Path(file_path)
            if full_path.exists():
                print(f"✅ {file_path}: EXISTS")
            else:
                print(f"❌ {file_path}: MISSING")
                return False
                
        return True
        
    except Exception as e:
        print(f"❌ Static files test failed: {e}")
        return False

def test_config():
    """Test configuration loading."""
    print("\n🔍 Testing Configuration...")
    try:
        from config import Config
        
        # Test database config
        if hasattr(Config, 'DATABASE_URL') or hasattr(Config, 'SQLITE_PATH'):
            print("✅ Database configuration: SUCCESS")
        else:
            print("❌ Database configuration: MISSING")
            return False
            
        # Test optimization config
        if hasattr(Config, 'ENABLE_COMPRESSION'):
            print("✅ Optimization configuration: SUCCESS")
        else:
            print("❌ Optimization configuration: MISSING")
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        traceback.print_exc()
        return False

def main():
    """Run all optimization tests."""
    print("🚀 Starting Optimization Component Tests...\n")
    
    tests = [
        ("Configuration", test_config),
        ("Database Operations", test_database),
        ("Cache Manager", test_cache_manager),
        ("Optimization Middleware", test_optimization_middleware),
        ("Performance Monitor", test_performance_monitor),
        ("Static Files", test_static_files)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*50)
    print("🎯 OPTIMIZATION TEST SUMMARY")
    print("="*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
        if result:
            passed += 1
    
    print(f"\n📊 Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All optimization components are working correctly!")
        print("🚀 Your application is ready for high-performance operation!")
        return True
    else:
        print("⚠️  Some optimization components need attention.")
        print("💡 Check the failed tests above for details.")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

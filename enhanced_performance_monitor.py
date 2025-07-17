#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced Performance Monitor with Database Backend
Tracks request performance, API calls, and system metrics with database persistence
"""

import time
import threading
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from functools import wraps
from flask import request, g
from dataclasses import dataclass, asdict

from config import Config

# Try to import database manager
try:
    from database import db_manager
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False

@dataclass
class RequestMetric:
    """Request performance metric"""
    endpoint: str
    method: str
    duration: float
    status_code: int
    timestamp: datetime
    user_id: Optional[str] = None
    cache_hit: bool = False
    response_size: int = 0

@dataclass
class APICallMetric:
    """API call performance metric"""
    url: str
    duration: float
    success: bool
    timestamp: datetime
    response_size: int = 0
    status_code: int = 0

class EnhancedPerformanceMonitor:
    """Enhanced performance monitor with database persistence"""
    
    def __init__(self):
        self.use_database = DATABASE_AVAILABLE
        self.metrics_lock = threading.RLock()
        
        # In-memory fallback
        self.request_metrics = []
        self.api_call_metrics = []
        self.system_metrics = {}
        
        # Counters
        self.total_requests = 0
        self.slow_requests = 0
        self.api_calls = 0
        self.api_failures = 0
        
        # Start time
        self.start_time = time.time()
        
        print(f"📊 Performance Monitor initialized with {'Database' if self.use_database else 'Memory'} backend")
    
    def track_request(self, endpoint: str, duration: float, status_code: int = 200,
                     user_id: Optional[str] = None, cache_hit: bool = False,
                     response_size: int = 0):
        """Track request performance"""
        with self.metrics_lock:
            self.total_requests += 1
            
            if duration > Config.SLOW_REQUEST_THRESHOLD:
                self.slow_requests += 1
            
            metric = RequestMetric(
                endpoint=endpoint,
                method=request.method if request else 'GET',
                duration=duration,
                status_code=status_code,
                timestamp=datetime.utcnow(),
                user_id=user_id,
                cache_hit=cache_hit,
                response_size=response_size
            )
            
            # Store in database if available
            if self.use_database:
                db_manager.metrics_add(
                    endpoint=endpoint,
                    duration=duration,
                    status_code=status_code,
                    user_id=user_id,
                    cache_hit=cache_hit
                )
            else:
                # Fallback to memory storage
                self.request_metrics.append(metric)
                # Keep only last 1000 metrics in memory
                if len(self.request_metrics) > 1000:
                    self.request_metrics = self.request_metrics[-1000:]
    
    def track_api_call(self, url: str, duration: float, success: bool = True,
                      response_size: int = 0, status_code: int = 200):
        """Track API call performance"""
        with self.metrics_lock:
            self.api_calls += 1
            
            if not success:
                self.api_failures += 1
            
            metric = APICallMetric(
                url=url,
                duration=duration,
                success=success,
                timestamp=datetime.utcnow(),
                response_size=response_size,
                status_code=status_code
            )
            
            # Store in memory (API calls are not stored in DB to avoid too much data)
            self.api_call_metrics.append(metric)
            # Keep only last 500 API call metrics
            if len(self.api_call_metrics) > 500:
                self.api_call_metrics = self.api_call_metrics[-500:]
    
    def get_request_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get request performance statistics"""
        if self.use_database:
            return db_manager.metrics_get_summary(hours)
        else:
            # Fallback to memory stats
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            recent_metrics = [
                m for m in self.request_metrics
                if m.timestamp >= cutoff
            ]
            
            if not recent_metrics:
                return {
                    'overall': {
                        'total_requests': 0,
                        'avg_duration': 0,
                        'min_duration': 0,
                        'max_duration': 0,
                        'cache_hits': 0
                    },
                    'endpoints': [],
                    'cache_hit_rate': 0
                }
            
            durations = [m.duration for m in recent_metrics]
            cache_hits = sum(1 for m in recent_metrics if m.cache_hit)
            
            # Group by endpoint
            endpoint_stats = {}
            for metric in recent_metrics:
                if metric.endpoint not in endpoint_stats:
                    endpoint_stats[metric.endpoint] = {
                        'requests': 0,
                        'total_duration': 0,
                        'cache_hits': 0
                    }
                
                endpoint_stats[metric.endpoint]['requests'] += 1
                endpoint_stats[metric.endpoint]['total_duration'] += metric.duration
                if metric.cache_hit:
                    endpoint_stats[metric.endpoint]['cache_hits'] += 1
            
            endpoints = [
                {
                    'endpoint': endpoint,
                    'requests': stats['requests'],
                    'avg_duration': stats['total_duration'] / stats['requests'],
                    'cache_hits': stats['cache_hits']
                }
                for endpoint, stats in endpoint_stats.items()
            ]
            endpoints.sort(key=lambda x: x['requests'], reverse=True)
            
            return {
                'overall': {
                    'total_requests': len(recent_metrics),
                    'avg_duration': sum(durations) / len(durations),
                    'min_duration': min(durations),
                    'max_duration': max(durations),
                    'cache_hits': cache_hits
                },
                'endpoints': endpoints,
                'cache_hit_rate': (cache_hits / len(recent_metrics) * 100) if recent_metrics else 0
            }
    
    def get_api_call_stats(self, hours: int = 24) -> Dict[str, Any]:
        """Get API call statistics"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        recent_calls = [
            m for m in self.api_call_metrics
            if m.timestamp >= cutoff
        ]
        
        if not recent_calls:
            return {
                'total_calls': 0,
                'success_rate': 100,
                'avg_duration': 0,
                'total_failures': 0
            }
        
        successful_calls = [m for m in recent_calls if m.success]
        failed_calls = [m for m in recent_calls if not m.success]
        
        return {
            'total_calls': len(recent_calls),
            'successful_calls': len(successful_calls),
            'failed_calls': len(failed_calls),
            'success_rate': (len(successful_calls) / len(recent_calls) * 100),
            'avg_duration': sum(m.duration for m in recent_calls) / len(recent_calls),
            'avg_response_size': sum(m.response_size for m in recent_calls) / len(recent_calls)
        }
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get system performance statistics"""
        uptime = time.time() - self.start_time
        
        # Try to get memory usage
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            cpu_percent = process.cpu_percent()
        except ImportError:
            memory_mb = 0
            cpu_percent = 0
        
        return {
            'uptime_seconds': round(uptime, 2),
            'uptime_formatted': self._format_uptime(uptime),
            'total_requests': self.total_requests,
            'slow_requests': self.slow_requests,
            'slow_request_rate': (self.slow_requests / max(self.total_requests, 1) * 100),
            'api_calls': self.api_calls,
            'api_failures': self.api_failures,
            'api_success_rate': ((self.api_calls - self.api_failures) / max(self.api_calls, 1) * 100),
            'memory_usage_mb': round(memory_mb, 2),
            'cpu_percent': cpu_percent,
            'requests_per_second': round(self.total_requests / max(uptime, 1), 2)
        }
    
    def _format_uptime(self, seconds: float) -> str:
        """Format uptime in human readable format"""
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if days > 0:
            return f"{days}d {hours}h {minutes}m {secs}s"
        elif hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """Get all performance statistics"""
        return {
            'system': self.get_system_stats(),
            'requests': self.get_request_stats(),
            'api_calls': self.get_api_call_stats(),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get basic performance metrics"""
        return {
            'total_requests': self.total_requests,
            'slow_requests': self.slow_requests,
            'api_calls': self.api_calls,
            'api_failures': self.api_failures,
            'uptime_seconds': time.time() - self.start_time,
            'system_stats': self.get_system_stats()
        }

    def monitor_request(self, endpoint: str, method: str = "GET"):
        """Context manager for monitoring requests"""
        return RequestMonitorContext(self, endpoint, method)

class RequestMonitorContext:
    """Context manager for monitoring request performance"""
    
    def __init__(self, monitor: 'EnhancedPerformanceMonitor', endpoint: str, method: str):
        self.monitor = monitor
        self.endpoint = endpoint
        self.method = method
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time
            status_code = 500 if exc_type else 200
            self.monitor.track_request(
                endpoint=self.endpoint,
                duration=duration,
                status_code=status_code
            )

# Global performance monitor instance
performance_monitor = EnhancedPerformanceMonitor()

def monitor_performance(endpoint_name: str = None):
    """Decorator to monitor endpoint performance"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            g.start_time = start_time
            
            try:
                result = func(*args, **kwargs)
                status_code = getattr(result, 'status_code', 200)
                
                # Try to get response size
                response_size = 0
                if hasattr(result, 'data'):
                    response_size = len(result.data) if result.data else 0
                elif hasattr(result, 'response'):
                    response_size = len(str(result.response))
                
                success = True
            except Exception as e:
                status_code = 500
                response_size = 0
                success = False
                raise
            finally:
                duration = time.time() - start_time
                endpoint = endpoint_name or getattr(func, '__name__', 'unknown')
                
                # Get user ID if available
                user_id = getattr(g, 'user_id', None)
                cache_hit = getattr(g, 'cache_hit', False)
                
                performance_monitor.track_request(
                    endpoint=endpoint,
                    duration=duration,
                    status_code=status_code,
                    user_id=user_id,
                    cache_hit=cache_hit,
                    response_size=response_size
                )
            
            return result
        return wrapper
    return decorator

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Monitor for MyAnimeList Dashboard
Tracks request times, cache performance, and system metrics.
"""

import time
import threading
import json
import os
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from functools import wraps

class PerformanceMonitor:
    """Monitor and track application performance metrics."""
    
    def __init__(self, max_history=1000):
        """
        Initialize performance monitor.
        
        Args:
            max_history (int): Maximum number of metrics to keep in memory
        """
        self.max_history = max_history
        self.lock = threading.RLock()
        
        # Request metrics
        self.request_times = deque(maxlen=max_history)
        self.request_counts = defaultdict(int)
        self.slow_requests = deque(maxlen=100)
        
        # API metrics
        self.api_calls = deque(maxlen=max_history)
        self.api_errors = deque(maxlen=max_history)
        self.api_response_times = defaultdict(list)
        
        # Cache metrics (will be updated by cache manager)
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'memory_hits': 0,
            'file_hits': 0
        }
        
        # System metrics
        self.active_threads = 0
        self.peak_threads = 0
        
        # Start time
        self.start_time = time.time()
    
    def track_request(self, endpoint: str, duration: float, status_code: int = 200):
        """Track a request's performance."""
        with self.lock:
            timestamp = time.time()
            
            self.request_times.append({
                'endpoint': endpoint,
                'duration': duration,
                'timestamp': timestamp,
                'status_code': status_code
            })
            
            self.request_counts[endpoint] += 1
            
            # Track slow requests
            if duration > 2.0:  # Configurable threshold
                self.slow_requests.append({
                    'endpoint': endpoint,
                    'duration': duration,
                    'timestamp': timestamp,
                    'status_code': status_code
                })
    
    def track_api_call(self, endpoint: str, duration: float, success: bool = True):
        """Track an API call's performance."""
        with self.lock:
            timestamp = time.time()
            
            call_data = {
                'endpoint': endpoint,
                'duration': duration,
                'timestamp': timestamp,
                'success': success
            }
            
            self.api_calls.append(call_data)
            
            if not success:
                self.api_errors.append(call_data)
            
            # Track response times by endpoint
            self.api_response_times[endpoint].append(duration)
            # Keep only recent response times
            if len(self.api_response_times[endpoint]) > 100:
                self.api_response_times[endpoint] = self.api_response_times[endpoint][-100:]
    
    def update_thread_count(self, count: int):
        """Update active thread count."""
        with self.lock:
            self.active_threads = count
            if count > self.peak_threads:
                self.peak_threads = count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics."""
        with self.lock:
            current_time = time.time()
            uptime = current_time - self.start_time
            
            # Calculate request statistics
            recent_requests = [
                r for r in self.request_times 
                if current_time - r['timestamp'] < 300  # Last 5 minutes
            ]
            
            avg_response_time = 0
            if recent_requests:
                avg_response_time = sum(r['duration'] for r in recent_requests) / len(recent_requests)
            
            # Calculate API statistics
            recent_api_calls = [
                a for a in self.api_calls 
                if current_time - a['timestamp'] < 300  # Last 5 minutes
            ]
            
            api_success_rate = 0
            if recent_api_calls:
                successful_calls = sum(1 for a in recent_api_calls if a['success'])
                api_success_rate = (successful_calls / len(recent_api_calls)) * 100
            
            # Top endpoints by request count
            top_endpoints = sorted(
                self.request_counts.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:10]
            
            # Recent slow requests
            recent_slow = [
                r for r in self.slow_requests 
                if current_time - r['timestamp'] < 3600  # Last hour
            ]
            
            return {
                'uptime_seconds': uptime,
                'uptime_formatted': str(timedelta(seconds=int(uptime))),
                'total_requests': len(self.request_times),
                'requests_last_5min': len(recent_requests),
                'avg_response_time': round(avg_response_time, 3),
                'total_api_calls': len(self.api_calls),
                'api_calls_last_5min': len(recent_api_calls),
                'api_success_rate': round(api_success_rate, 1),
                'total_api_errors': len(self.api_errors),
                'slow_requests_last_hour': len(recent_slow),
                'active_threads': self.active_threads,
                'peak_threads': self.peak_threads,
                'top_endpoints': top_endpoints,
                'cache_stats': self.cache_stats.copy()
            }
    
    def get_detailed_stats(self) -> Dict[str, Any]:
        """Get detailed performance statistics."""
        stats = self.get_stats()
        
        with self.lock:
            current_time = time.time()
            
            # Add endpoint-specific statistics
            endpoint_stats = {}
            for endpoint, times in self.api_response_times.items():
                if times:
                    endpoint_stats[endpoint] = {
                        'calls': len(times),
                        'avg_time': round(sum(times) / len(times), 3),
                        'min_time': round(min(times), 3),
                        'max_time': round(max(times), 3)
                    }
            
            stats['endpoint_stats'] = endpoint_stats
            
            # Add recent slow requests details
            recent_slow = [
                {
                    'endpoint': r['endpoint'],
                    'duration': round(r['duration'], 3),
                    'time': datetime.fromtimestamp(r['timestamp']).strftime('%H:%M:%S'),
                    'status_code': r['status_code']
                }
                for r in self.slow_requests 
                if current_time - r['timestamp'] < 3600
            ]
            stats['recent_slow_requests'] = recent_slow[-10:]  # Last 10
            
            return stats

# Global performance monitor instance
performance_monitor = PerformanceMonitor()

def monitor_performance(endpoint_name: str = None):
    """Decorator to monitor function performance."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            endpoint = endpoint_name or func.__name__
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                performance_monitor.track_request(endpoint, duration, 200)
                return result
            except Exception as e:
                duration = time.time() - start_time
                performance_monitor.track_request(endpoint, duration, 500)
                raise
        
        return wrapper
    return decorator

def monitor_api_call(endpoint_name: str = None):
    """Decorator to monitor API call performance."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            endpoint = endpoint_name or func.__name__
            
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Check if result indicates success (adapt based on your API response structure)
                success = True
                if hasattr(result, 'status_code'):
                    success = 200 <= result.status_code < 400
                
                performance_monitor.track_api_call(endpoint, duration, success)
                return result
            except Exception as e:
                duration = time.time() - start_time
                performance_monitor.track_api_call(endpoint, duration, False)
                raise
        
        return wrapper
    return decorator

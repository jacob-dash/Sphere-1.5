#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Optimization Utilities
Includes compression, caching headers, rate limiting, and response optimization
"""

import gzip
import time
import hashlib
from functools import wraps
from typing import Dict, Any, Optional, Callable
from flask import request, make_response, g, current_app, jsonify
import threading
from datetime import datetime, timedelta
from collections import defaultdict, deque

from config import Config

class CompressionMiddleware:
    """Response compression middleware"""
    
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize compression middleware"""
        app.after_request(self.compress_response)
    
    def compress_response(self, response):
        """Compress response if applicable"""
        if not Config.ENABLE_COMPRESSION:
            return response
        
        # Skip compression for static files and direct passthrough responses
        if (response.headers.get('Content-Encoding') or 
            response.direct_passthrough or
            hasattr(response, 'response') and hasattr(response.response, '__iter__')):
            return response
        
        # Skip static file routes
        if hasattr(request, 'endpoint') and request.endpoint == 'static':
            return response
        
        # Check if response has data and is large enough
        try:
            if not hasattr(response, 'data') or not response.data or len(response.data) < 500:
                return response
        except (AttributeError, RuntimeError):
            # Response is in passthrough mode or doesn't have accessible data
            return response
        
        # Only compress specific content types
        content_type = response.headers.get('Content-Type', '')
        compressible_types = [
            'text/', 'application/json', 'application/javascript',
            'application/xml', 'image/svg+xml'
        ]
        
        if not any(content_type.startswith(ct) for ct in compressible_types):
            return response
        
        # Check if client accepts gzip
        accept_encoding = request.headers.get('Accept-Encoding', '')
        if 'gzip' not in accept_encoding:
            return response
        
        # Compress the response
        try:
            # Safely get response data
            try:
                original_data = response.data
            except (RuntimeError, AttributeError):
                # Response data not accessible (passthrough mode)
                return response
                
            compressed_data = gzip.compress(
                original_data, 
                compresslevel=Config.COMPRESSION_LEVEL
            )
            
            # Only use compression if it actually reduces size
            if len(compressed_data) < len(original_data):
                response.data = compressed_data
                response.headers['Content-Encoding'] = 'gzip'
                response.headers['Content-Length'] = len(compressed_data)
                response.headers['Vary'] = 'Accept-Encoding'
        except Exception as e:
            # If compression fails, return original response
            current_app.logger.warning(f"Compression failed: {e}")
        
        return response

class ETagMiddleware:
    """ETag middleware for caching optimization"""
    
    def __init__(self, app=None):
        self.app = app
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize ETag middleware"""
        app.after_request(self.add_etag)
    
    def add_etag(self, response):
        """Add ETag header for cacheable responses"""
        if not Config.ENABLE_ETAG:
            return response
        
        # Only add ETags to GET requests with 200 status
        if request.method != 'GET' or response.status_code != 200:
            return response
        
        # Don't add ETag if already present or if response is empty
        if response.headers.get('ETag') or not response.data:
            return response
        
        # Generate ETag from response data
        etag = hashlib.md5(response.data).hexdigest()
        response.headers['ETag'] = f'"{etag}"'
        
        # Check if client has matching ETag
        if_none_match = request.headers.get('If-None-Match')
        if if_none_match and f'"{etag}"' in if_none_match:
            # Return 304 Not Modified
            response.status_code = 304
            response.data = b''
        
        return response

class RateLimiter:
    """Rate limiting utility"""
    
    def __init__(self):
        self.requests = defaultdict(deque)
        self.lock = threading.Lock()
        self.window_size = 60  # 1 minute window
        
    def is_allowed(self, identifier: str, limit: int = None) -> bool:
        """Check if request is allowed for identifier"""
        if limit is None:
            limit = Config.API_RATE_LIMIT
        
        with self.lock:
            now = time.time()
            window_start = now - self.window_size
            
            # Clean old requests
            while (self.requests[identifier] and 
                   self.requests[identifier][0] < window_start):
                self.requests[identifier].popleft()
            
            # Check if under limit
            if len(self.requests[identifier]) < limit:
                self.requests[identifier].append(now)
                return True
            
            return False
    
    def get_remaining(self, identifier: str, limit: int = None) -> int:
        """Get remaining requests for identifier"""
        if limit is None:
            limit = Config.API_RATE_LIMIT
        
        with self.lock:
            return max(0, limit - len(self.requests[identifier]))
    
    def reset_time(self, identifier: str) -> int:
        """Get time until rate limit resets"""
        with self.lock:
            if not self.requests[identifier]:
                return 0
            
            oldest_request = self.requests[identifier][0]
            reset_time = oldest_request + self.window_size
            return max(0, int(reset_time - time.time()))

# Global rate limiter instance
rate_limiter = RateLimiter()

def rate_limit(limit: int = None):
    """Rate limiting decorator"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Use IP address as identifier
            identifier = request.remote_addr or 'unknown'
            
            if not rate_limiter.is_allowed(identifier, limit):
                response = jsonify({
                    'error': 'Rate limit exceeded',
                    'retry_after': rate_limiter.reset_time(identifier)
                })
                response.status_code = 429
                response.headers['Retry-After'] = str(rate_limiter.reset_time(identifier))
                return response
            
            return func(*args, **kwargs)
        return wrapper
    return decorator

def cache_headers(max_age: int = None, public: bool = True):
    """Add cache headers decorator"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            response = make_response(func(*args, **kwargs))
            
            if max_age is None:
                # Use default based on endpoint
                if 'static' in request.endpoint or request.endpoint in ['favicon', 'robots']:
                    cache_duration = Config.STATIC_CACHE_DURATION
                else:
                    cache_duration = 300  # 5 minutes for API endpoints
            else:
                cache_duration = max_age
            
            # Add cache headers
            if public:
                response.headers['Cache-Control'] = f'public, max-age={cache_duration}'
            else:
                response.headers['Cache-Control'] = f'private, max-age={cache_duration}'
            
            # Add expiration header
            expires = datetime.utcnow() + timedelta(seconds=cache_duration)
            response.headers['Expires'] = expires.strftime('%a, %d %b %Y %H:%M:%S GMT')
            
            return response
        return wrapper
    return decorator

def optimize_json_response(data: Any, status_code: int = 200) -> tuple:
    """Optimize JSON response with minimal serialization"""
    response = jsonify(data)
    response.status_code = status_code
    
    # Add performance headers
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    return response

class ResponseOptimizer:
    """Response optimization utilities"""
    
    @staticmethod
    def minimize_json(data: Dict[str, Any]) -> Dict[str, Any]:
        """Minimize JSON response by removing null values and empty arrays"""
        if isinstance(data, dict):
            return {
                k: ResponseOptimizer.minimize_json(v)
                for k, v in data.items()
                if v is not None and v != [] and v != {}
            }
        elif isinstance(data, list):
            return [
                ResponseOptimizer.minimize_json(item)
                for item in data
                if item is not None
            ]
        else:
            return data
    
    @staticmethod
    def paginate_response(data: list, page: int = 1, per_page: int = 20) -> Dict[str, Any]:
        """Paginate large responses"""
        total = len(data)
        start = (page - 1) * per_page
        end = start + per_page
        
        return {
            'data': data[start:end],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': total,
                'pages': (total + per_page - 1) // per_page,
                'has_prev': page > 1,
                'has_next': end < total
            }
        }
    
    @staticmethod
    def add_performance_metrics(response_data: Dict[str, Any], 
                              start_time: float) -> Dict[str, Any]:
        """Add performance metrics to response"""
        response_data['_performance'] = {
            'response_time_ms': round((time.time() - start_time) * 1000, 2),
            'timestamp': datetime.utcnow().isoformat()
        }
        return response_data

def performance_headers():
    """Add performance-related headers decorator"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Record start time
            g.start_time = time.time()
            
            response = make_response(func(*args, **kwargs))
            
            # Add performance headers
            duration = time.time() - g.start_time
            response.headers['X-Response-Time'] = f"{duration:.3f}s"
            response.headers['X-Server-Timing'] = f"total;dur={duration*1000:.1f}"
            
            return response
        return wrapper
    return decorator

class MemoryMonitor:
    """Memory usage monitoring utility"""
    
    def __init__(self):
        self.peak_memory = 0
        self.current_memory = 0
    
    def update_memory_usage(self):
        """Update current memory usage"""
        try:
            import psutil
            process = psutil.Process()
            self.current_memory = process.memory_info().rss / 1024 / 1024  # MB
            self.peak_memory = max(self.peak_memory, self.current_memory)
        except ImportError:
            # psutil not available, use basic estimation
            import sys
            self.current_memory = sys.getsizeof(locals()) / 1024 / 1024
    
    def get_stats(self) -> Dict[str, float]:
        """Get memory statistics"""
        self.update_memory_usage()
        return {
            'current_mb': round(self.current_memory, 2),
            'peak_mb': round(self.peak_memory, 2)
        }

# Global memory monitor
memory_monitor = MemoryMonitor()

# Initialize middleware when imported
compression_middleware = CompressionMiddleware()
etag_middleware = ETagMiddleware()

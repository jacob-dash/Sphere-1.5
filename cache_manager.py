#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Advanced Caching Manager for MyAnimeList Dashboard
Provides persistent file-based caching with smart invalidation.
"""

import json
import os
import time
import hashlib
import threading
from datetime import datetime, timedelta
from typing import Any, Optional, Dict

class CacheManager:
    """File-based cache manager with TTL and smart invalidation."""
    
    def __init__(self, cache_dir="cache", default_ttl=300):
        """
        Initialize cache manager.
        
        Args:
            cache_dir (str): Directory to store cache files
            default_ttl (int): Default time-to-live in seconds
        """
        self.cache_dir = cache_dir
        self.default_ttl = default_ttl
        self.lock = threading.RLock()
        
        # Create cache directory if it doesn't exist
        os.makedirs(cache_dir, exist_ok=True)
        
        # In-memory cache for frequently accessed items
        self.memory_cache = {}
        self.memory_cache_timestamps = {}
        self.memory_cache_ttl = 60  # 1 minute for memory cache
        
        # Track cache statistics
        self.stats = {
            'hits': 0,
            'misses': 0,
            'memory_hits': 0,
            'file_hits': 0
        }
    
    def _get_cache_path(self, key: str) -> str:
        """Get file path for cache key."""
        # Hash the key to avoid filesystem issues
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return os.path.join(self.cache_dir, f"{key_hash}.json")
    
    def _is_expired(self, timestamp: float, ttl: int) -> bool:
        """Check if cache entry is expired."""
        return time.time() - timestamp > ttl
    
    def get(self, key: str, default=None) -> Any:
        """
        Get value from cache.
        
        Args:
            key (str): Cache key
            default: Default value if not found
            
        Returns:
            Cached value or default
        """
        with self.lock:
            # Check memory cache first
            if key in self.memory_cache:
                timestamp = self.memory_cache_timestamps.get(key, 0)
                if not self._is_expired(timestamp, self.memory_cache_ttl):
                    self.stats['hits'] += 1
                    self.stats['memory_hits'] += 1
                    return self.memory_cache[key]
                else:
                    # Remove expired memory cache entry
                    del self.memory_cache[key]
                    del self.memory_cache_timestamps[key]
            
            # Check file cache
            cache_path = self._get_cache_path(key)
            if os.path.exists(cache_path):
                try:
                    with open(cache_path, 'r', encoding='utf-8') as f:
                        cache_data = json.load(f)
                    
                    timestamp = cache_data.get('timestamp', 0)
                    ttl = cache_data.get('ttl', self.default_ttl)
                    
                    if not self._is_expired(timestamp, ttl):
                        value = cache_data['value']
                        
                        # Store in memory cache for faster access
                        self.memory_cache[key] = value
                        self.memory_cache_timestamps[key] = time.time()
                        
                        self.stats['hits'] += 1
                        self.stats['file_hits'] += 1
                        return value
                    else:
                        # Remove expired file
                        os.remove(cache_path)
                except (json.JSONDecodeError, KeyError, OSError) as e:
                    print(f"Cache read error for {key}: {e}")
                    try:
                        os.remove(cache_path)
                    except OSError:
                        pass
            
            self.stats['misses'] += 1
            return default
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Set value in cache.
        
        Args:
            key (str): Cache key
            value: Value to cache
            ttl (int, optional): Time-to-live in seconds
        """
        if ttl is None:
            ttl = self.default_ttl
        
        with self.lock:
            timestamp = time.time()
            
            # Store in memory cache
            self.memory_cache[key] = value
            self.memory_cache_timestamps[key] = timestamp
            
            # Store in file cache
            cache_data = {
                'value': value,
                'timestamp': timestamp,
                'ttl': ttl
            }
            
            cache_path = self._get_cache_path(key)
            try:
                with open(cache_path, 'w', encoding='utf-8') as f:
                    json.dump(cache_data, f, indent=2, default=str)
            except (OSError, TypeError) as e:
                print(f"Cache write error for {key}: {e}")
    
    def delete(self, key: str) -> None:
        """Delete entry from cache."""
        with self.lock:
            # Remove from memory cache
            if key in self.memory_cache:
                del self.memory_cache[key]
                del self.memory_cache_timestamps[key]
            
            # Remove from file cache
            cache_path = self._get_cache_path(key)
            try:
                if os.path.exists(cache_path):
                    os.remove(cache_path)
            except OSError as e:
                print(f"Cache delete error for {key}: {e}")
    
    def clear(self) -> None:
        """Clear all cache entries."""
        with self.lock:
            # Clear memory cache
            self.memory_cache.clear()
            self.memory_cache_timestamps.clear()
            
            # Clear file cache
            try:
                for filename in os.listdir(self.cache_dir):
                    if filename.endswith('.json'):
                        os.remove(os.path.join(self.cache_dir, filename))
            except OSError as e:
                print(f"Cache clear error: {e}")
    
    def cleanup_expired(self) -> int:
        """Remove expired cache files. Returns number of files removed."""
        removed_count = 0
        
        with self.lock:
            # Clean memory cache
            expired_keys = []
            for key, timestamp in self.memory_cache_timestamps.items():
                if self._is_expired(timestamp, self.memory_cache_ttl):
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self.memory_cache[key]
                del self.memory_cache_timestamps[key]
            
            # Clean file cache
            try:
                for filename in os.listdir(self.cache_dir):
                    if not filename.endswith('.json'):
                        continue
                    
                    filepath = os.path.join(self.cache_dir, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            cache_data = json.load(f)
                        
                        timestamp = cache_data.get('timestamp', 0)
                        ttl = cache_data.get('ttl', self.default_ttl)
                        
                        if self._is_expired(timestamp, ttl):
                            os.remove(filepath)
                            removed_count += 1
                    except (json.JSONDecodeError, KeyError, OSError):
                        # Remove corrupted cache files
                        try:
                            os.remove(filepath)
                            removed_count += 1
                        except OSError:
                            pass
            except OSError as e:
                print(f"Cache cleanup error: {e}")
        
        return removed_count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.stats['hits'] + self.stats['misses']
        hit_rate = (self.stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            **self.stats,
            'total_requests': total_requests,
            'hit_rate': f"{hit_rate:.1f}%",
            'memory_cache_size': len(self.memory_cache),
            'file_cache_size': self._get_file_cache_size()
        }
    
    def _get_file_cache_size(self) -> int:
        """Get number of files in cache directory."""
        try:
            return len([f for f in os.listdir(self.cache_dir) if f.endswith('.json')])
        except OSError:
            return 0

# Request deduplication decorator
class RequestDeduplicator:
    """Prevents duplicate API requests for the same data."""
    
    def __init__(self):
        self.active_requests = {}
        self.lock = threading.RLock()
    
    def deduplicate(self, key: str):
        """Decorator to deduplicate requests by key."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                with self.lock:
                    # If request is already in progress, wait for it
                    if key in self.active_requests:
                        future = self.active_requests[key]
                        return future.result()
                    
                    # Mark request as active
                    import concurrent.futures
                    future = concurrent.futures.Future()
                    self.active_requests[key] = future
                
                try:
                    # Execute the function
                    result = func(*args, **kwargs)
                    future.set_result(result)
                    return result
                except Exception as e:
                    future.set_exception(e)
                    raise
                finally:
                    # Remove from active requests
                    with self.lock:
                        self.active_requests.pop(key, None)
            
            return wrapper
        return decorator

# Global instances
cache_manager = CacheManager()
request_deduplicator = RequestDeduplicator()

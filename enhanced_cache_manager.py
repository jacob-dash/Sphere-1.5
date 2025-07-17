#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced Cache Manager with Database Backend
Supports PostgreSQL and SQLite with advanced caching strategies
"""

import os
import json
import time
import threading
from datetime import datetime, timedelta
from typing import Any, Optional, Dict, List
from dataclasses import dataclass

from config import Config

# Try to import database manager, fallback to file-based cache
try:
    from database import db_manager
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False

@dataclass
class CacheStats:
    """Cache statistics data class"""
    total_entries: int
    active_entries: int
    expired_entries: int
    hit_rate: float
    average_access_count: float
    memory_usage_mb: float

class EnhancedCacheManager:
    """Enhanced cache manager with database support and advanced features"""
    
    def __init__(self):
        self.use_database = DATABASE_AVAILABLE
        self.memory_cache = {}  # L1 cache - in memory
        self.memory_lock = threading.RLock()
        self.hit_count = 0
        self.miss_count = 0
        self.last_cleanup = time.time()
        self.cleanup_interval = 300  # 5 minutes
        
        if not self.use_database:
            # Fallback to file-based cache
            self.cache_dir = Config.CACHE_DIR
            os.makedirs(self.cache_dir, exist_ok=True)
        
        print(f"🚀 Cache Manager initialized with {'Database' if self.use_database else 'File'} backend")
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache with L1/L2 strategy"""
        # Try L1 cache first (memory)
        with self.memory_lock:
            if key in self.memory_cache:
                entry = self.memory_cache[key]
                if entry['expires_at'] > time.time():
                    self.hit_count += 1
                    entry['access_count'] += 1
                    entry['last_accessed'] = time.time()
                    return entry['value']
                else:
                    # Expired from memory cache
                    del self.memory_cache[key]
        
        # Try L2 cache (database/file)
        if self.use_database:
            value = db_manager.cache_get(key)
            if value is not None:
                # Promote to L1 cache
                self._set_memory_cache(key, value, Config.DEFAULT_CACHE_TTL)
                self.hit_count += 1
                return value
        else:
            value = self._get_file_cache(key)
            if value is not None:
                # Promote to L1 cache
                self._set_memory_cache(key, value, Config.DEFAULT_CACHE_TTL)
                self.hit_count += 1
                return value
        
        self.miss_count += 1
        return None
    
    def set(self, key: str, value: Any, ttl: int = None) -> None:
        """Set value in cache with L1/L2 strategy"""
        if ttl is None:
            ttl = Config.DEFAULT_CACHE_TTL
        
        # Set in L1 cache (memory)
        self._set_memory_cache(key, value, ttl)
        
        # Set in L2 cache (database/file)
        if self.use_database:
            db_manager.cache_set(key, value, ttl)
        else:
            self._set_file_cache(key, value, ttl)
        
        # Cleanup if needed
        self._periodic_cleanup()
    
    def delete(self, key: str) -> None:
        """Delete key from all cache levels"""
        # Remove from L1 cache
        with self.memory_lock:
            self.memory_cache.pop(key, None)
        
        # Remove from L2 cache
        if self.use_database:
            db_manager.cache_delete(key)
        else:
            self._delete_file_cache(key)
    
    def _set_memory_cache(self, key: str, value: Any, ttl: int):
        """Set value in memory cache"""
        with self.memory_lock:
            self.memory_cache[key] = {
                'value': value,
                'expires_at': time.time() + ttl,
                'created_at': time.time(),
                'access_count': 0,
                'last_accessed': time.time()
            }
    
    def _get_file_cache(self, key: str) -> Optional[Any]:
        """Get value from file cache"""
        cache_file = os.path.join(self.cache_dir, f"{self._safe_key(key)}.json")
        if not os.path.exists(cache_file):
            return None
        
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            if cache_data['expires_at'] > time.time():
                return cache_data['value']
            else:
                # Expired, remove file
                os.remove(cache_file)
                return None
        except (json.JSONDecodeError, KeyError, OSError):
            # Corrupted cache file, remove it
            try:
                os.remove(cache_file)
            except OSError:
                pass
            return None
    
    def _set_file_cache(self, key: str, value: Any, ttl: int):
        """Set value in file cache"""
        cache_file = os.path.join(self.cache_dir, f"{self._safe_key(key)}.json")
        cache_data = {
            'value': value,
            'expires_at': time.time() + ttl,
            'created_at': time.time()
        }
        
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, default=str, separators=(',', ':'))
        except OSError as e:
            print(f"Error writing cache file {cache_file}: {e}")
    
    def _delete_file_cache(self, key: str):
        """Delete key from file cache"""
        cache_file = os.path.join(self.cache_dir, f"{self._safe_key(key)}.json")
        try:
            os.remove(cache_file)
        except OSError:
            pass
    
    def _safe_key(self, key: str) -> str:
        """Create a safe filename from cache key"""
        safe_key = "".join(c for c in key if c.isalnum() or c in ('-', '_', '.'))
        if not safe_key:
            safe_key = str(hash(key))
        return safe_key
    
    def cleanup_expired(self) -> int:
        """Clean up expired cache entries"""
        removed_count = 0
        
        # Clean L1 cache (memory)
        with self.memory_lock:
            current_time = time.time()
            expired_keys = [
                key for key, entry in self.memory_cache.items()
                if entry['expires_at'] <= current_time
            ]
            for key in expired_keys:
                del self.memory_cache[key]
                removed_count += 1
        
        # Clean L2 cache
        if self.use_database:
            removed_count += db_manager.cache_cleanup_expired()
        else:
            removed_count += self._cleanup_file_cache()
        
        self.last_cleanup = time.time()
        return removed_count
    
    def _cleanup_file_cache(self) -> int:
        """Clean up expired file cache entries"""
        if not os.path.exists(self.cache_dir):
            return 0
        
        removed_count = 0
        current_time = time.time()
        
        for filename in os.listdir(self.cache_dir):
            if not filename.endswith('.json'):
                continue
            
            cache_file = os.path.join(self.cache_dir, filename)
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                
                if cache_data.get('expires_at', 0) <= current_time:
                    os.remove(cache_file)
                    removed_count += 1
            except (json.JSONDecodeError, KeyError, OSError):
                # Corrupted or unreadable file, remove it
                try:
                    os.remove(cache_file)
                    removed_count += 1
                except OSError:
                    pass
        
        return removed_count
    
    def _periodic_cleanup(self):
        """Perform periodic cleanup if interval has passed"""
        if time.time() - self.last_cleanup > self.cleanup_interval:
            removed = self.cleanup_expired()
            if removed > 0:
                print(f"🧹 Cleaned up {removed} expired cache entries")
    
    def get_stats(self) -> CacheStats:
        """Get comprehensive cache statistics"""
        # Memory cache stats
        with self.memory_lock:
            memory_entries = len(self.memory_cache)
            memory_active = sum(
                1 for entry in self.memory_cache.values()
                if entry['expires_at'] > time.time()
            )
            memory_expired = memory_entries - memory_active
            memory_size = len(str(self.memory_cache).encode('utf-8')) / 1024 / 1024  # MB
        
        # L2 cache stats
        if self.use_database:
            db_stats = db_manager.cache_get_stats()
            total_entries = memory_entries + db_stats['total_entries']
            active_entries = memory_active + db_stats['active_entries']
            expired_entries = memory_expired + db_stats['expired_entries']
            avg_access = db_stats['average_access_count']
        else:
            file_stats = self._get_file_cache_stats()
            total_entries = memory_entries + file_stats['total']
            active_entries = memory_active + file_stats['active']
            expired_entries = memory_expired + file_stats['expired']
            avg_access = 0  # File cache doesn't track access count
        
        # Calculate hit rate
        total_requests = self.hit_count + self.miss_count
        hit_rate = (self.hit_count / total_requests * 100) if total_requests > 0 else 0
        
        return CacheStats(
            total_entries=total_entries,
            active_entries=active_entries,
            expired_entries=expired_entries,
            hit_rate=round(hit_rate, 2),
            average_access_count=avg_access,
            memory_usage_mb=round(memory_size, 2)
        )
    
    def _get_file_cache_stats(self) -> Dict[str, int]:
        """Get file cache statistics"""
        if not os.path.exists(self.cache_dir):
            return {'total': 0, 'active': 0, 'expired': 0}
        
        total = 0
        active = 0
        expired = 0
        current_time = time.time()
        
        for filename in os.listdir(self.cache_dir):
            if not filename.endswith('.json'):
                continue
            
            total += 1
            cache_file = os.path.join(self.cache_dir, filename)
            
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)
                
                if cache_data.get('expires_at', 0) > current_time:
                    active += 1
                else:
                    expired += 1
            except (json.JSONDecodeError, KeyError, OSError):
                expired += 1
        
        return {'total': total, 'active': active, 'expired': expired}
    
    def clear_all(self):
        """Clear all cache entries"""
        # Clear memory cache
        with self.memory_lock:
            self.memory_cache.clear()
        
        # Clear L2 cache
        if self.use_database:
            # Delete all cache entries from database
            with db_manager.get_connection() as conn:
                cursor = conn.cursor()
                if db_manager.db_type == 'postgresql':
                    cursor.execute("DELETE FROM cache_entries")
                else:
                    cursor.execute("DELETE FROM cache_entries")
                conn.commit()
        else:
            # Remove all cache files
            if os.path.exists(self.cache_dir):
                for filename in os.listdir(self.cache_dir):
                    if filename.endswith('.json'):
                        try:
                            os.remove(os.path.join(self.cache_dir, filename))
                        except OSError:
                            pass
        
        # Reset counters
        self.hit_count = 0
        self.miss_count = 0
    
    def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate cache entries matching a pattern"""
        import fnmatch
        removed_count = 0
        
        # Invalidate from L1 cache (memory)
        with self.memory_lock:
            keys_to_remove = [
                key for key in self.memory_cache.keys() 
                if fnmatch.fnmatch(key, pattern)
            ]
            for key in keys_to_remove:
                del self.memory_cache[key]
                removed_count += 1
        
        # Invalidate from L2 cache
        if self.use_database:
            # For database, we need to get all keys and filter them
            # This is a simple implementation - could be optimized with SQL LIKE
            try:
                all_keys = db_manager.get_cache_keys_pattern(pattern)
                for key in all_keys:
                    db_manager.cache_delete(key)
                    removed_count += 1
            except AttributeError:
                # Fallback if method doesn't exist
                pass
        else:
            # For file cache, scan cache directory
            import glob
            cache_files = glob.glob(f"{self.cache_dir}/*")
            for file_path in cache_files:
                filename = os.path.basename(file_path)
                if fnmatch.fnmatch(filename, pattern + "*"):
                    try:
                        os.remove(file_path)
                        removed_count += 1
                    except OSError:
                        pass
        
        return removed_count

    def get_statistics(self) -> Dict[str, Any]:
        """Alias for get_stats for compatibility"""
        # Get raw statistics
        total_requests = self.hit_count + self.miss_count
        hit_rate = (self.hit_count / total_requests) if total_requests > 0 else 0
        
        # Memory cache stats
        with self.memory_lock:
            memory_entries = len(self.memory_cache)
            memory_size = len(str(self.memory_cache).encode('utf-8')) / 1024 / 1024  # MB
        
        # Database stats
        database_entries = 0
        if self.use_database:
            try:
                db_stats = db_manager.cache_get_stats()
                database_entries = db_stats.get('total_entries', 0)
            except Exception:
                pass
        
        return {
            'total_requests': total_requests,
            'cache_hits': self.hit_count,
            'cache_misses': self.miss_count,
            'hit_rate': hit_rate,
            'memory_size': memory_size,
            'memory_entries': memory_entries,
            'database_entries': database_entries
        }

# Create global cache manager instance
cache_manager = EnhancedCacheManager()

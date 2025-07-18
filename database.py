#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database models and management for MyAnimeList Dashboard
Supports both SQLite (fallback) and PostgreSQL for production
"""

import os
import json
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, asdict
from contextlib import contextmanager
import sqlite3
import threading

# Thread-local storage for SQLite connections
thread_local = threading.local()
import threading

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRESQL_AVAILABLE = True
except ImportError:
    POSTGRESQL_AVAILABLE = False

from config import Config

@dataclass
class CacheEntry:
    """Cache entry model"""
    key: str
    value: str  # JSON serialized
    expires_at: datetime
    created_at: datetime
    access_count: int = 0
    last_accessed: Optional[datetime] = None

@dataclass
class PerformanceMetric:
    """Performance metrics model"""
    endpoint: str
    duration: float
    timestamp: datetime
    status_code: int
    user_id: Optional[str] = None
    cache_hit: bool = False

@dataclass
class UserSession:
    """User session model"""
    session_id: str
    user_id: str
    access_token: str
    refresh_token: Optional[str]
    expires_at: datetime
    created_at: datetime
    last_activity: datetime

@dataclass
class DoujinFavorite:
    """Doujin favorite model"""
    doujin_id: str
    user_id: str
    created_at: datetime = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

class DoujinFavoriteManager:
    """Manages doujin favorites in the database"""
    def __init__(self, db_manager):
        self.db = db_manager
        self._init_table()

    def _init_table(self):
        """Initialize the favorites table if it doesn't exist"""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            try:
                if self.db.db_type == 'postgresql':
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS doujin_favorites (
                            doujin_id TEXT NOT NULL,
                            user_id TEXT NOT NULL,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (doujin_id, user_id)
                        )
                    """)
                else:
                    # SQLite version
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS doujin_favorites (
                            doujin_id TEXT NOT NULL,
                            user_id TEXT NOT NULL,
                            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                            PRIMARY KEY (doujin_id, user_id)
                        )
                    """)
                conn.commit()
            finally:
                cur.close()
        finally:
            self.db.release_connection(conn)

    def toggle_favorite(self, doujin_id: str, user_id: str) -> bool:
        """Toggle favorite status for a doujin. Returns True if now favorited, False if unfavorited."""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            try:
                placeholder = '%s' if self.db.db_type == 'postgresql' else '?'
                # Check if favorite exists
                cur.execute(f"""
                    SELECT 1 FROM doujin_favorites 
                    WHERE doujin_id = {placeholder} AND user_id = {placeholder}
                """, (doujin_id, user_id))
                exists = cur.fetchone() is not None

                if exists:
                    # Remove favorite
                    cur.execute(f"""
                        DELETE FROM doujin_favorites 
                        WHERE doujin_id = {placeholder} AND user_id = {placeholder}
                    """, (doujin_id, user_id))
                    favorited = False
                else:
                    # Add favorite
                    cur.execute(f"""
                        INSERT INTO doujin_favorites (doujin_id, user_id) 
                        VALUES ({placeholder}, {placeholder})
                    """, (doujin_id, user_id))
                    favorited = True
                
                conn.commit()
                return favorited
            except Exception as e:
                print(f"Database error in toggle_favorite: {e}")
                conn.rollback()
                raise
            finally:
                cur.close()
        finally:
            self.db.release_connection(conn)

    def is_favorite(self, doujin_id: str, user_id: str) -> bool:
        """Check if a doujin is favorited by a user"""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            try:
                placeholder = '%s' if self.db.db_type == 'postgresql' else '?'
                cur.execute(f"""
                    SELECT 1 FROM doujin_favorites 
                    WHERE doujin_id = {placeholder} AND user_id = {placeholder}
                """, (doujin_id, user_id))
                return cur.fetchone() is not None
            except Exception as e:
                print(f"Database error in is_favorite: {e}")
                return False
            finally:
                cur.close()
        finally:
            self.db.release_connection(conn)

    def get_favorites(self, user_id: str) -> List[str]:
        """Get all favorite doujin IDs for a user"""
        conn = self.db.get_connection()
        try:
            cur = conn.cursor()
            try:
                placeholder = '%s' if self.db.db_type == 'postgresql' else '?'
                cur.execute(f"""
                    SELECT doujin_id FROM doujin_favorites 
                    WHERE user_id = {placeholder}
                    ORDER BY created_at DESC
                """, (user_id,))
                return [row[0] for row in cur.fetchall()]
            finally:
                cur.close()
        finally:
            self.db.release_connection(conn)

class DatabaseManager:
    """High-performance database manager with PostgreSQL support"""
    
    def __init__(self):
        self.db_type = self._detect_database_type()
        print(f"🗄️  Database initialized: {self.db_type.upper()}")
        if self.db_type == 'postgresql':
            db_url = getattr(Config, 'DATABASE_URL', os.getenv('DATABASE_URL'))
            print(f"   PostgreSQL URL: {db_url.split('@')[1] if '@' in db_url else 'localhost'}")
        else:
            print(f"   SQLite file: {getattr(Config, 'SQLITE_PATH', 'anime_cache.db')}")
            
        self.connection_pool = []
        self.pool_lock = threading.Lock()
        self.max_connections = getattr(Config, 'MAX_CONNECTIONS', 10)
        self._init_database()

    def _detect_database_type(self) -> str:
        """Detect which database to use"""
        if POSTGRESQL_AVAILABLE:
            db_url = getattr(Config, 'DATABASE_URL', os.getenv('DATABASE_URL'))
            if db_url:
                try:
                    import psycopg2
                    test_conn = psycopg2.connect(db_url)
                    test_conn.close()
                    return 'postgresql'
                except Exception as e:
                    print(f"⚠️  PostgreSQL connection failed: {e}")
                    print("   Falling back to SQLite...")
        return 'sqlite'

    def get_connection(self):
        """Get a database connection from the pool"""
        with self.pool_lock:
            if self.connection_pool:
                return self.connection_pool.pop()
            
            try:
                if self.db_type == 'postgresql':
                    db_url = getattr(Config, 'DATABASE_URL', os.getenv('DATABASE_URL'))
                    conn = psycopg2.connect(db_url)
                else:
                    db_path = getattr(Config, 'SQLITE_PATH', 'anime_cache.db')
                    conn = sqlite3.connect(db_path)
                    conn.row_factory = sqlite3.Row
                return conn
            except Exception as e:
                print(f"Error creating database connection: {e}")
                raise

    def release_connection(self, conn):
        """Release a connection back to the pool"""
        if conn is None:
            return
            
        try:
            if hasattr(conn, 'rollback'):
                conn.rollback()
            
            with self.pool_lock:
                if len(self.connection_pool) < self.max_connections:
                    self.connection_pool.append(conn)
                else:
                    if hasattr(conn, 'close'):
                        conn.close()
        except Exception as e:
            print(f"Error releasing connection: {e}")
            try:
                if hasattr(conn, 'close'):
                    conn.close()
            except:
                pass

    def cleanup_connections(self):
        """Clean up all pooled connections"""
        with self.pool_lock:
            while self.connection_pool:
                conn = self.connection_pool.pop()
                try:
                    if hasattr(conn, 'close'):
                        conn.close()
                except Exception as e:
                    print(f"Error closing connection during cleanup: {e}")

    @contextmanager
    def get_db_cursor(self):
        """Get a database cursor using a context manager"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            yield cursor
            conn.commit()
        except:
            conn.rollback()
            raise
        finally:
            cursor.close()
            self.release_connection(conn)

    def _init_database(self):
        """Initialize database and create tables"""
        if self.db_type == 'postgresql':
            self._init_postgresql()
        else:
            self._init_sqlite()
    
    def _init_postgresql(self):
        """Initialize PostgreSQL database"""
        self.db_url = getattr(Config, 'DATABASE_URL', os.getenv('DATABASE_URL', 'postgresql://localhost/anime_dashboard'))
        
        # Create tables
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                # Cache table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS cache_entries (
                        key VARCHAR(255) PRIMARY KEY,
                        value TEXT NOT NULL,
                        expires_at TIMESTAMP NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        access_count INTEGER DEFAULT 0,
                        last_accessed TIMESTAMP
                    )
                """)
                
                # Performance metrics table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS performance_metrics (
                        id SERIAL PRIMARY KEY,
                        endpoint VARCHAR(255) NOT NULL,
                        duration FLOAT NOT NULL,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        status_code INTEGER,
                        user_id VARCHAR(100),
                        cache_hit BOOLEAN DEFAULT FALSE
                    )
                """)
                
                # User sessions table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_sessions (
                        session_id VARCHAR(255) PRIMARY KEY,
                        user_id VARCHAR(100) NOT NULL,
                        access_token TEXT NOT NULL,
                        refresh_token TEXT,
                        expires_at TIMESTAMP NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Doujin favorites table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS doujin_favorites (
                        doujin_id TEXT NOT NULL,
                        user_id TEXT NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (doujin_id, user_id)
                    )
                """)
                
                # Indexes for performance
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_cache_expires ON cache_entries(expires_at)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_endpoint ON performance_metrics(endpoint)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON performance_metrics(timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id)")
                
                conn.commit()
    
    def _init_sqlite(self):
        """Initialize SQLite database"""
        self.db_path = os.path.join(os.path.dirname(__file__), 'anime_dashboard.db')
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cache_entries (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 0,
                    last_accessed TIMESTAMP
                )
            """)
            
            # Performance metrics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    endpoint TEXT NOT NULL,
                    duration REAL NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status_code INTEGER,
                    user_id TEXT,
                    cache_hit BOOLEAN DEFAULT FALSE
                )
            """)
            
            # User sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    access_token TEXT NOT NULL,
                    refresh_token TEXT,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Doujin favorites table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS doujin_favorites (
                    doujin_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (doujin_id, user_id)
                )
            """)
            
            # Indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_cache_expires ON cache_entries(expires_at)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_endpoint ON performance_metrics(endpoint)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON performance_metrics(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user ON user_sessions(user_id)")
            
            conn.commit()
    
    # Cache operations
    def cache_get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute(
                    "SELECT value, expires_at FROM cache_entries WHERE key = %s AND expires_at > %s",
                    (key, datetime.utcnow())
                )
            else:
                cursor.execute(
                    "SELECT value, expires_at FROM cache_entries WHERE key = ? AND expires_at > ?",
                    (key, datetime.utcnow())
                )
            
            row = cursor.fetchone()
            if row:
                # Update access count
                if self.db_type == 'postgresql':
                    cursor.execute(
                        "UPDATE cache_entries SET access_count = access_count + 1, last_accessed = %s WHERE key = %s",
                        (datetime.utcnow(), key)
                    )
                else:
                    cursor.execute(
                        "UPDATE cache_entries SET access_count = access_count + 1, last_accessed = ? WHERE key = ?",
                        (datetime.utcnow(), key)
                    )
                conn.commit()
                
                try:
                    return json.loads(row['value'])
                except json.JSONDecodeError:
                    return None
            
            return None
    
    def cache_set(self, key: str, value: Any, ttl_seconds: int = 3600):
        """Set value in cache"""
        expires_at = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        json_value = json.dumps(value, default=str)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("""
                    INSERT INTO cache_entries (key, value, expires_at, created_at)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (key) DO UPDATE SET
                        value = EXCLUDED.value,
                        expires_at = EXCLUDED.expires_at,
                        created_at = EXCLUDED.created_at,
                        access_count = 0
                """, (key, json_value, expires_at, datetime.utcnow()))
            else:
                cursor.execute("""
                    INSERT OR REPLACE INTO cache_entries (key, value, expires_at, created_at, access_count)
                    VALUES (?, ?, ?, ?, 0)
                """, (key, json_value, expires_at, datetime.utcnow()))
            
            conn.commit()
    
    def cache_delete(self, key: str):
        """Delete key from cache"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("DELETE FROM cache_entries WHERE key = %s", (key,))
            else:
                cursor.execute("DELETE FROM cache_entries WHERE key = ?", (key,))
            
            conn.commit()
    
    def cache_cleanup_expired(self) -> int:
        """Remove expired cache entries"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("DELETE FROM cache_entries WHERE expires_at <= %s", (datetime.utcnow(),))
            else:
                cursor.execute("DELETE FROM cache_entries WHERE expires_at <= ?", (datetime.utcnow(),))
            
            removed_count = cursor.rowcount
            conn.commit()
            return removed_count
    
    def cache_get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) as total FROM cache_entries")
            total = cursor.fetchone()['total']
            
            cursor.execute("SELECT COUNT(*) as expired FROM cache_entries WHERE expires_at <= ?", (datetime.utcnow(),))
            expired = cursor.fetchone()['expired']
            
            cursor.execute("SELECT AVG(access_count) as avg_access FROM cache_entries")
            avg_access = cursor.fetchone()['avg_access'] or 0
            
            return {
                'total_entries': total,
                'expired_entries': expired,
                'active_entries': total - expired,
                'average_access_count': round(avg_access, 2)
            }
    
    # Performance metrics operations
    def metrics_add(self, endpoint: str, duration: float, status_code: int = 200, 
                   user_id: Optional[str] = None, cache_hit: bool = False):
        """Add performance metric"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("""
                    INSERT INTO performance_metrics 
                    (endpoint, duration, status_code, user_id, cache_hit)
                    VALUES (%s, %s, %s, %s, %s)
                """, (endpoint, duration, status_code, user_id, cache_hit))
            else:
                cursor.execute("""
                    INSERT INTO performance_metrics 
                    (endpoint, duration, status_code, user_id, cache_hit)
                    VALUES (?, ?, ?, ?, ?)
                """, (endpoint, duration, status_code, user_id, cache_hit))
            
            conn.commit()
    
    def store_performance_metrics(self, metrics: Dict[str, Any]):
        """Store performance metrics (alias for metrics_add)"""
        # Extract relevant metrics and store them
        endpoint = metrics.get('endpoint', '/test')
        duration = metrics.get('response_time', 0.0)
        status_code = 200
        
        self.metrics_add(
            endpoint=endpoint,
            duration=duration,
            status_code=status_code,
            user_id=None,
            cache_hit=metrics.get('cache_hits', 0) > 0
        )

    def metrics_get_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get performance metrics summary"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Overall stats
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_requests,
                    AVG(duration) as avg_duration,
                    MIN(duration) as min_duration,
                    MAX(duration) as max_duration,
                    COUNT(CASE WHEN cache_hit THEN 1 END) as cache_hits
                FROM performance_metrics 
                WHERE timestamp >= ?
            """, (cutoff,))
            
            overall = cursor.fetchone()
            
            # Per endpoint stats
            cursor.execute("""
                SELECT 
                    endpoint,
                    COUNT(*) as requests,
                    AVG(duration) as avg_duration,
                    COUNT(CASE WHEN cache_hit THEN 1 END) as cache_hits
                FROM performance_metrics 
                WHERE timestamp >= ?
                GROUP BY endpoint
                ORDER BY requests DESC
            """, (cutoff,))
            
            endpoints = cursor.fetchall()
            
            return {
                'overall': dict(overall),
                'endpoints': [dict(row) for row in endpoints],
                'cache_hit_rate': overall['cache_hits'] / max(overall['total_requests'], 1) * 100
            }
    
    # Session management
    def session_create(self, session_id: str, user_id: str, access_token: str, 
                      refresh_token: Optional[str] = None, expires_hours: int = 24):
        """Create user session"""
        expires_at = datetime.utcnow() + timedelta(hours=expires_hours)
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("""
                    INSERT INTO user_sessions 
                    (session_id, user_id, access_token, refresh_token, expires_at)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (session_id) DO UPDATE SET
                        access_token = EXCLUDED.access_token,
                        refresh_token = EXCLUDED.refresh_token,
                        expires_at = EXCLUDED.expires_at,
                        last_activity = CURRENT_TIMESTAMP
                """, (session_id, user_id, access_token, refresh_token, expires_at))
            else:
                cursor.execute("""
                    INSERT OR REPLACE INTO user_sessions 
                    (session_id, user_id, access_token, refresh_token, expires_at, last_activity)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (session_id, user_id, access_token, refresh_token, expires_at, datetime.utcnow()))
            
            conn.commit()
    
    def session_get(self, session_id: str) -> Optional[UserSession]:
        """Get user session"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("""
                    SELECT * FROM user_sessions 
                    WHERE session_id = %s AND expires_at > %s
                """, (session_id, datetime.utcnow()))
            else:
                cursor.execute("""
                    SELECT * FROM user_sessions 
                    WHERE session_id = ? AND expires_at > ?
                """, (session_id, datetime.utcnow()))
            
            row = cursor.fetchone()
            if row:
                # Update last activity
                if self.db_type == 'postgresql':
                    cursor.execute(
                        "UPDATE user_sessions SET last_activity = %s WHERE session_id = %s",
                        (datetime.utcnow(), session_id)
                    )
                else:
                    cursor.execute(
                        "UPDATE user_sessions SET last_activity = ? WHERE session_id = ?",
                        (datetime.utcnow(), session_id)
                    )
                conn.commit()
                
                return UserSession(**dict(row))
            
            return None
    
    def session_delete(self, session_id: str):
        """Delete user session"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("DELETE FROM user_sessions WHERE session_id = %s", (session_id,))
            else:
                cursor.execute("DELETE FROM user_sessions WHERE session_id = ?", (session_id,))
            
            conn.commit()
    
    def session_cleanup_expired(self) -> int:
        """Remove expired sessions"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            if self.db_type == 'postgresql':
                cursor.execute("DELETE FROM user_sessions WHERE expires_at <= %s", (datetime.utcnow(),))
            else:
                cursor.execute("DELETE FROM user_sessions WHERE expires_at <= ?", (datetime.utcnow(),))
            
            removed_count = cursor.rowcount
            conn.commit()
            return removed_count
    
    def close_all_connections(self):
        """Close all pooled connections"""
        with self.pool_lock:
            for conn in self.connection_pool:
                try:
                    conn.close()
                except:
                    pass
            self.connection_pool.clear()
    
    def close_thread_connection(self):
        """Close the thread-local connection for SQLite"""
        if self.db_type == 'sqlite' and hasattr(thread_local, 'connection'):
            if thread_local.connection:
                thread_local.connection.close()
                thread_local.connection = None

    def cleanup_connections(self):
        """Cleanup all database connections"""
        if self.db_type == 'postgresql':
            with self.pool_lock:
                for conn in self.connection_pool:
                    try:
                        conn.close()
                    except Exception:
                        pass
                self.connection_pool.clear()
        else:
            # For SQLite, close thread-local connection
            self.close_thread_connection()

    def get_cache_keys_pattern(self, pattern: str) -> List[str]:
        """Get cache keys matching a pattern"""
        import fnmatch
        matching_keys = []
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get all cache keys
            cursor.execute("SELECT key FROM cache_entries WHERE expires_at > ?", (datetime.utcnow(),))
            
            all_keys = [row[0] for row in cursor.fetchall()]
            
            # Filter by pattern
            for key in all_keys:
                if fnmatch.fnmatch(key, pattern):
                    matching_keys.append(key)
        
        return matching_keys
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                return True
        except Exception as e:
            print(f"Database connection test failed: {e}")
            return False
    
    def get_cache(self, key: str) -> Optional[Any]:
        """Alias for cache_get for compatibility"""
        return self.cache_get(key)
    
    def set_cache(self, key: str, value: Any, ttl: int = 3600):
        """Alias for cache_set for compatibility"""
        return self.cache_set(key, value, ttl)

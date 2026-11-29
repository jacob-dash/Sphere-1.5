#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Configuration Management for MyAnimeList Dashboard
Centralizes all configuration settings with environment variable support.
"""

import os
import secrets
from typing import Dict, Any


def _load_dotenv(path: str = '.env') -> None:
    """Load KEY=VALUE pairs from a local .env file without overriding real env vars."""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
    if not os.path.isfile(env_path):
        return
    with open(env_path, encoding='utf-8') as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


class Config:
    """Configuration management with environment variable support."""

    # API Configuration - set these in the environment or in .env (see .env.example)
    MAL_CLIENT_ID = os.getenv('MAL_CLIENT_ID', '')
    MAL_CLIENT_SECRET = os.getenv('MAL_CLIENT_SECRET', '')

    # Flask Configuration
    # Without SECRET_KEY set, a random key is generated and sessions reset on restart.
    SECRET_KEY = os.getenv('SECRET_KEY') or secrets.token_hex(32)
    # Debug mode and LAN exposure are opt-in: the Flask debugger allows code execution.
    DEBUG = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    HOST = os.getenv('FLASK_HOST', '127.0.0.1')
    PORT = int(os.getenv('FLASK_PORT', 5000))
    
    # Cache Configuration
    CACHE_DIR = os.getenv('CACHE_DIR', 'cache')
    DEFAULT_CACHE_TTL = int(os.getenv('DEFAULT_CACHE_TTL', 300))  # 5 minutes
    DASHBOARD_CACHE_TTL = int(os.getenv('DASHBOARD_CACHE_TTL', 300))  # 5 minutes
    SEARCH_CACHE_TTL = int(os.getenv('SEARCH_CACHE_TTL', 1800))  # 30 minutes
    USER_LIST_CACHE_TTL = int(os.getenv('USER_LIST_CACHE_TTL', 600))  # 10 minutes
    ANIME_DETAILS_CACHE_TTL = int(os.getenv('ANIME_DETAILS_CACHE_TTL', 3600))  # 1 hour
    
    # Performance Configuration
    MAX_CONCURRENT_REQUESTS = int(os.getenv('MAX_CONCURRENT_REQUESTS', 8))
    REQUEST_TIMEOUT = int(os.getenv('REQUEST_TIMEOUT', 15))
    MAX_RETRIES = int(os.getenv('MAX_RETRIES', 3))
    RETRY_DELAY = float(os.getenv('RETRY_DELAY', 1.0))
    
    # Search Configuration
    SEARCH_DEBOUNCE_DELAY = float(os.getenv('SEARCH_DEBOUNCE_DELAY', 0.5))  # 500ms
    MAX_SEARCH_RESULTS = int(os.getenv('MAX_SEARCH_RESULTS', 50))
    DEFAULT_SEARCH_LIMIT = int(os.getenv('DEFAULT_SEARCH_LIMIT', 20))
    
    # List Configuration
    PAGINATION_SIZE = int(os.getenv('PAGINATION_SIZE', 100))
    MAX_LIST_SIZE = int(os.getenv('MAX_LIST_SIZE', 1000))
    
    # Image Configuration
    ENABLE_IMAGE_OPTIMIZATION = os.getenv('ENABLE_IMAGE_OPTIMIZATION', 'False').lower() == 'true'
    IMAGE_QUALITY = int(os.getenv('IMAGE_QUALITY', 85))
    IMAGE_MAX_WIDTH = int(os.getenv('IMAGE_MAX_WIDTH', 300))
    IMAGE_MAX_HEIGHT = int(os.getenv('IMAGE_MAX_HEIGHT', 450))
    
    # Background Tasks Configuration
    ENABLE_BACKGROUND_REFRESH = os.getenv('ENABLE_BACKGROUND_REFRESH', 'True').lower() == 'true'
    BACKGROUND_REFRESH_INTERVAL = int(os.getenv('BACKGROUND_REFRESH_INTERVAL', 3600))  # 1 hour
    
    # Monitoring Configuration
    ENABLE_PERFORMANCE_MONITORING = os.getenv('ENABLE_PERFORMANCE_MONITORING', 'True').lower() == 'true'
    LOG_SLOW_REQUESTS = os.getenv('LOG_SLOW_REQUESTS', 'True').lower() == 'true'
    SLOW_REQUEST_THRESHOLD = float(os.getenv('SLOW_REQUEST_THRESHOLD', 2.0))  # 2 seconds
    
    # File paths
    TOKEN_FILE = os.getenv('TOKEN_FILE', 'mal_tokens.json')
    CACHE_STATS_FILE = os.getenv('CACHE_STATS_FILE', 'cache_stats.json')
    
    # Database Configuration
    DATABASE_URL = os.getenv('DATABASE_URL', '')  # PostgreSQL URL; empty falls back to SQLite
    SQLITE_PATH = os.getenv('SQLITE_PATH', 'anime_cache.db')  # SQLite fallback
    MAX_CONNECTIONS = int(os.getenv('MAX_CONNECTIONS', '10'))  # Connection pool size
    CONNECTION_TIMEOUT = int(os.getenv('CONNECTION_TIMEOUT', '30'))  # Connection timeout

    # Optimization Configuration
    ENABLE_COMPRESSION = os.getenv('ENABLE_COMPRESSION', 'True').lower() == 'true'
    COMPRESSION_LEVEL = int(os.getenv('COMPRESSION_LEVEL', '6'))
    ENABLE_ETAG = os.getenv('ENABLE_ETAG', 'True').lower() == 'true'
    RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))
    VIRTUAL_SCROLL_THRESHOLD = int(os.getenv('VIRTUAL_SCROLL_THRESHOLD', '100'))

    # Performance Monitoring Configuration
    ENABLE_PERFORMANCE_MONITORING = os.getenv('ENABLE_PERFORMANCE_MONITORING', 'True').lower() == 'true'
    PERFORMANCE_METRICS_TTL = int(os.getenv('PERFORMANCE_METRICS_TTL', '86400'))  # 24 hours
    MEMORY_THRESHOLD_MB = int(os.getenv('MEMORY_THRESHOLD_MB', '500'))

    # Session Configuration
    SESSION_TIMEOUT = int(os.getenv('SESSION_TIMEOUT', '3600'))  # 1 hour
    SESSION_CLEANUP_INTERVAL = int(os.getenv('SESSION_CLEANUP_INTERVAL', '300'))  # 5 minutes
    
    # Performance Monitoring
    METRICS_RETENTION_DAYS = int(os.getenv('METRICS_RETENTION_DAYS', '30'))
    SLOW_REQUEST_THRESHOLD = float(os.getenv('SLOW_REQUEST_THRESHOLD', '2.0'))
    ENABLE_PERFORMANCE_MONITORING = os.getenv('ENABLE_PERFORMANCE_MONITORING', 'True').lower() == 'true'
    
    @classmethod
    def get_cache_ttl(cls, cache_type: str) -> int:
        """Get TTL for specific cache type."""
        ttl_map = {
            'dashboard': cls.DASHBOARD_CACHE_TTL,
            'search': cls.SEARCH_CACHE_TTL,
            'user_list': cls.USER_LIST_CACHE_TTL,
            'anime_details': cls.ANIME_DETAILS_CACHE_TTL,
            'default': cls.DEFAULT_CACHE_TTL
        }
        return ttl_map.get(cache_type, cls.DEFAULT_CACHE_TTL)
    
    @classmethod
    def get_api_fields(cls, endpoint: str) -> str:
        """Get appropriate fields for different API endpoints."""
        field_map = {
            'anime_search': "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source,genres,studios",
            'anime_details': "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source,genres,studios,synopsis,rating,popularity,rank,alternative_titles",
            'user_list': "list_status",
            'seasonal': "id,title,main_picture,broadcast,num_episodes,status,mean,genres",
            'ranking': "id,title,main_picture,broadcast,num_episodes,status,mean,genres"
        }
        return field_map.get(endpoint, "id,title,main_picture")
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            attr: getattr(cls, attr)
            for attr in dir(cls)
            if not attr.startswith('_') and not callable(getattr(cls, attr))
        }

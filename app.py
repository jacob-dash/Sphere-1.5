
import os
import json
import concurrent.futures
import threading
import time
import random
import glob
import hashlib
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, redirect, url_for, session, make_response, g, flash, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from PIL import Image
import shutil
from config import Config
from main import MyAnimeListOAuth
from main import MyAnimeListOAuth, load_saved_tokens
import zipfile
import magic
import io
import re
from urllib.parse import unquote
# Import the multithreaded gallery scanner
from gallery_utils import scan_doujin_gallery_multithreaded



app = Flask(__name__)
app.secret_key = Config.SECRET_KEY
CORS(app, resources={r"/api/*": {"origins": "*"}})

# --- API endpoint to get all favorites ---
@app.route('/api/favorites', methods=['GET'])
def api_get_favorites():
    """Return the list of favorite doujin folder names as JSON (matches doujin_favorites.json)."""
    favs = list(load_favorites())
    response = jsonify({'success': True, 'favorites': favs})
    response.headers['Cache-Control'] = 'no-store'
    return response
import os
import json
import concurrent.futures
import threading
import time
import random
import glob
import hashlib
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify, request, redirect, url_for, session, make_response, g, flash, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from PIL import Image
import shutil
from config import Config
from main import MyAnimeListOAuth
from main import MyAnimeListOAuth, load_saved_tokens
import zipfile
import magic
import io
import re
from urllib.parse import unquote



app = Flask(__name__)
app.secret_key = Config.SECRET_KEY
CORS(app, resources={r"/api/*": {"origins": "*"}})

# --- Favorite persistence ---
FAVORITES_JSON = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'doujin_favorites.json')

def load_favorites():
    try:
        print(f"[DEBUG] Loading favorites from: {FAVORITES_JSON}")
        with open(FAVORITES_JSON, 'r', encoding='utf-8') as f:
            data = json.load(f)
            print(f"[DEBUG] Loaded favorites content: {data}")
            return set(data)
    except Exception as e:
        print(f"[DEBUG] Failed to load favorites: {e}")
        return set()

def save_favorites(favs):
    try:
        with open(FAVORITES_JSON, 'w', encoding='utf-8') as f:
            json.dump(sorted(list(favs)), f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving favorites: {e}")

@app.route('/api/favorite', methods=['POST'])
def api_toggle_favorite():
    data = request.get_json()
    if not data or 'doujin_id' not in data:
        return jsonify({'success': False, 'error': 'Missing doujin_id'}), 400
    doujin_id = data['doujin_id']
    favs = load_favorites()
    if doujin_id in favs:
        favs.remove(doujin_id)
        is_favorite = False
    else:
        favs.add(doujin_id)
        is_favorite = True
    save_favorites(favs)
    return jsonify({'success': True, 'is_favorite': is_favorite})

# Custom route to serve gallery images with special characters in folder names

# ...existing code continues...

# Import optimization modules

from config import Config

# Try to import enhanced modules, fallback to basic ones
try:
    from enhanced_cache_manager import cache_manager
except ImportError:
    from cache_manager import cache_manager

# Import request deduplicator (always needed)
try:
    from cache_manager import request_deduplicator
except ImportError:
    # Create a dummy request_deduplicator if not available
    class DummyDeduplicator:
        def deduplicate(self, key):
            def decorator(func):
                return func
            return decorator
        @property
        def active_requests(self):
            return {}
    request_deduplicator = DummyDeduplicator()

try:
    from enhanced_performance_monitor import performance_monitor, monitor_performance
except ImportError:
    from performance_monitor import performance_monitor, monitor_performance, monitor_api_call

from optimization import (
    CompressionMiddleware, ETagMiddleware, rate_limit, cache_headers, 
    optimize_json_response, ResponseOptimizer, performance_headers,
    memory_monitor
)

try:
    from database import db_manager
    DATABASE_AVAILABLE = True
except ImportError:
    DATABASE_AVAILABLE = False


from async_utils import search_debouncer, background_task_manager, lazy_loader


# Initialize optimization middleware
compression = CompressionMiddleware(app)
etag = ETagMiddleware(app)

# Global OAuth instance
oauth_instance = None

# Improved dashboard cache with persistent storage
dashboard_cache = {
    'data': None,
    'timestamp': 0,
    'loading': False
}

# Initialize database
try:
    from database import DatabaseManager, DoujinFavoriteManager
    db_manager = DatabaseManager()
    favorite_manager = DoujinFavoriteManager(db_manager)
except Exception as e:
    print(f"Error initializing database: {e}")
    raise

# Ensure we have a database connection for each request
@app.before_request
def before_request():
    """Set up database connection before each request"""
    if not hasattr(g, 'db'):
        try:
            g.db = db_manager.get_connection()
        except Exception as e:
            print(f"Error getting database connection: {e}")
            g.db = None

@app.teardown_request
def teardown_request(exception):
    """Clean up database connection after each request"""
    db = getattr(g, 'db', None)
    if db is not None:
        try:
            db_manager.release_connection(db)
        except Exception as e:
            print(f"Error releasing database connection: {e}")
            try:
                if hasattr(db, 'close'):
                    db.close()
            except:
                pass
        finally:
            g.db = None

def fetch_user_data(oauth):
    """Fetch user data with caching and monitoring."""
    cache_key = f"user_data_{oauth.client_id}"
    
    # Try cache first
    cached_data = cache_manager.get(cache_key)
    if cached_data:
        return cached_data
    
    try:
        start_time = time.time()
        user_response = oauth.make_authenticated_request("users/@me")
        performance_monitor.track_api_call("users/@me", time.time() - start_time, 
                                         user_response.status_code == 200)
            
        if user_response.status_code == 200:
            data = user_response.json()
            # Cache for shorter time since user data changes less frequently
            cache_manager.set(cache_key, data, Config.get_cache_ttl('user_list'))
            return data
        else:
            return {}
    except Exception as e:
        print(f"Error fetching user data: {e}")
        return {}

def fetch_anime_statistics(oauth):
    """Fetch anime statistics with caching and monitoring."""
    cache_key = f"anime_stats_{oauth.client_id}"
    
    # Try cache first
    cached_data = cache_manager.get(cache_key)
    if cached_data:
        return cached_data
    
    try:
        start_time = time.time()
        stats = oauth.get_anime_statistics()
        performance_monitor.track_api_call("anime_statistics", time.time() - start_time, True)
            
        # Cache for medium duration
        cache_manager.set(cache_key, stats, Config.get_cache_ttl('dashboard'))
        return stats
    except Exception as e:
        print(f"Error fetching statistics: {e}")
        performance_monitor.track_api_call("anime_statistics", 0, False)
        return {}

def fetch_recent_anime(oauth):
    """Fetch recently updated anime with caching and monitoring."""
    cache_key = f"recent_anime_{oauth.client_id}"
    
    # Try cache first
    cached_data = cache_manager.get(cache_key)
    if cached_data:
        return cached_data
    
    try:
        # Get recent watching and completed anime
        start_time = time.time()
        watching = oauth.get_user_anime_list(status='watching', limit=5)
        performance_monitor.track_api_call("user_anime_list_watching", time.time() - start_time, True)
        
        start_time = time.time()
        completed = oauth.get_user_anime_list(status='completed', limit=5, sort='list_updated_at')
        performance_monitor.track_api_call("user_anime_list_completed", time.time() - start_time, True)
        
        data = {
            'recent_watching': watching.get('data', [])[:5],
            'recent_completed': completed.get('data', [])[:5]
        }
        
        # Cache for shorter duration since this changes frequently
        cache_manager.set(cache_key, data, Config.get_cache_ttl('dashboard') // 2)
        return data
    except Exception as e:
        print(f"Error fetching recent anime: {e}")
        return {'recent_watching': [], 'recent_completed': []}

def fetch_dashboard_data_threaded(oauth):
    """Fetch all dashboard data using multithreading."""
    global dashboard_cache
    
    dashboard_cache['loading'] = True
    
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
            # Submit all data fetching tasks
            user_future = executor.submit(fetch_user_data, oauth)
            stats_future = executor.submit(fetch_anime_statistics, oauth)
            recent_future = executor.submit(fetch_recent_anime, oauth)
            
            # Collect results
            user_data = user_future.result(timeout=10)
            stats_data = stats_future.result(timeout=15)
            recent_data = recent_future.result(timeout=15)
            
            # Combine all data
            dashboard_data = {
                'user': user_data,
                'stats': stats_data,
                'recent': recent_data,
                'loading': False
            }
            
            # Update cache
            dashboard_cache['data'] = dashboard_data
            dashboard_cache['timestamp'] = time.time()
            dashboard_cache['loading'] = False
            
            return dashboard_data
            
    except Exception as e:
        print(f"Error in threaded dashboard fetch: {e}")
        dashboard_cache['loading'] = False
        return {
            'user': {},
            'stats': {},
            'recent': {'recent_watching': [], 'recent_completed': []},
            'loading': False,
            'error': str(e)
        }

def get_dashboard_data(oauth, force_refresh=False):
    """Get dashboard data with enhanced caching and threading."""
    global dashboard_cache
    
    current_time = time.time()
    cache_duration = Config.get_cache_ttl('dashboard')
    
    # If force refresh, clear cache and fetch fresh data
    if force_refresh:
        dashboard_cache['data'] = None
        dashboard_cache['timestamp'] = 0
        dashboard_cache['loading'] = False
    
    # Check if we have fresh cached data
    if (not force_refresh and 
        dashboard_cache['data'] is not None and 
        current_time - dashboard_cache['timestamp'] < cache_duration and
        not dashboard_cache['loading']):
        return dashboard_cache['data']
    
    # If already loading, return cached data or loading state (unless force refresh)
    if dashboard_cache['loading'] and not force_refresh:
        if dashboard_cache['data'] is not None:
            # Return cached data with loading flag
            cached_data = dashboard_cache['data'].copy()
            cached_data['loading'] = True
            return cached_data
        else:
            return {
                'user': {},
                'stats': {},
                'recent': {'recent_watching': [], 'recent_completed': []},
                'loading': True
            }
    
    # Start background data fetching
    def background_fetch():
        fetch_dashboard_data_threaded(oauth)
    
    thread = threading.Thread(target=background_fetch)
    thread.daemon = True
    thread.start()
    
    # If force refresh or no cached data, wait for fresh data
    if force_refresh or dashboard_cache['data'] is None:
        dashboard_cache['loading'] = True
        return fetch_dashboard_data_threaded(oauth)
    
    # If we have cached data (even if stale), return it immediately
    if dashboard_cache['data'] is not None:
        cached_data = dashboard_cache['data'].copy()
        cached_data['loading'] = True
        return cached_data
    
    # Otherwise, wait briefly for fresh data
    dashboard_cache['loading'] = True
    return fetch_dashboard_data_threaded(oauth)

def fetch_anime_details(oauth, anime_data):
    """Fetch detailed information for a single anime with caching."""
    try:
        anime_id = anime_data['node']['id']
        cache_key = f"anime_details_{anime_id}"
        
        # Try cache first
        cached_details = cache_manager.get(cache_key)
        if cached_details:
            return {'node': cached_details}
        
        start_time = time.time()
        detail_response = oauth.make_authenticated_request(f"anime/{anime_id}", params={
            "fields": Config.get_api_fields('anime_details')
        })
        performance_monitor.track_api_call(f"anime_details_{anime_id}", time.time() - start_time,
                                         detail_response.status_code == 200)
        
        if detail_response.status_code == 200:
            detailed_anime = detail_response.json()
            # Cache anime details for longer since they don't change often
            cache_manager.set(cache_key, detailed_anime, Config.get_cache_ttl('anime_details'))
            return {'node': detailed_anime}
        else:
            return anime_data
    except Exception as e:
        print(f"Error getting details for anime {anime_data.get('node', {}).get('id')}: {e}")
        return anime_data

@request_deduplicator.deduplicate("enhance_search_results")
def enhance_search_results_threaded(oauth, basic_results, max_workers=None):
    """Enhance search results with detailed information using optimized multithreading."""
    if not basic_results:
        return []
    
    if max_workers is None:
        max_workers = Config.MAX_CONCURRENT_REQUESTS
    
    enhanced_results = []
    
    # Use ThreadPoolExecutor for concurrent requests
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all tasks
        future_to_anime = {
            executor.submit(fetch_anime_details, oauth, anime): anime 
            for anime in basic_results
        }
        
        # Collect results as they complete
        for future in concurrent.futures.as_completed(future_to_anime):
            try:
                enhanced_anime = future.result()
                enhanced_results.append(enhanced_anime)
            except Exception as e:
                original_anime = future_to_anime[future]
                print(f"Error enhancing anime details: {e}")
                enhanced_results.append(original_anime)
    
    return enhanced_results

def get_oauth_instance():
    """Get or create OAuth instance with saved tokens."""
    global oauth_instance
    
    if oauth_instance is None:
        oauth_instance = MyAnimeListOAuth(
            client_id=Config.MAL_CLIENT_ID, 
            client_secret=Config.MAL_CLIENT_SECRET
        )
        
        # Try to load saved tokens
        saved_tokens = load_saved_tokens()
        if saved_tokens:
            oauth_instance.access_token = saved_tokens.get('access_token')
            oauth_instance.refresh_token = saved_tokens.get('refresh_token')
    
    return oauth_instance

def is_authenticated():
    """Check if user is authenticated with improved token handling."""
    cache_key = "auth_status"
    
    # Check cache first (short TTL for auth status)
    cached_status = cache_manager.get(cache_key)
    if cached_status is not None:
        return cached_status
    
    try:
        oauth = get_oauth_instance()
        if not oauth.access_token:
            cache_manager.set(cache_key, False, 30)  # Cache negative result for 30 seconds
            return False
        
        start_time = time.time()
        response = oauth.make_authenticated_request("users/@me")
        performance_monitor.track_api_call("auth_check", time.time() - start_time,
                                         response.status_code == 200)
        
        if response.status_code == 200:
            cache_manager.set(cache_key, True, 60)  # Cache auth status for 1 minute
            return True
        elif response.status_code == 401:
            # Token might be expired, try to refresh
            print("🔄 Access token expired, attempting refresh...")
            if oauth.refresh_token and hasattr(oauth, 'refresh_access_token'):
                try:
                    oauth.refresh_access_token()
                    # Save new tokens
                    save_tokens(oauth)
                    # Clear auth cache and retry
                    cache_manager.delete(cache_key)
                    
                    # Test new token
                    start_time = time.time()
                    response = oauth.make_authenticated_request("users/@me")
                    performance_monitor.track_api_call("auth_check_retry", time.time() - start_time,
                                                     response.status_code == 200)
                    
                    if response.status_code == 200:
                        cache_manager.set(cache_key, True, 60)
                        print("✅ Token refresh successful")
                        return True
                except Exception as refresh_error:
                    print(f"❌ Token refresh failed: {refresh_error}")
            
            # If refresh failed or no refresh token, clear saved tokens
            print("🗑️ Clearing invalid tokens...")
            clear_saved_tokens()
            cache_manager.set(cache_key, False, 30)
            return False
        else:
            cache_manager.set(cache_key, False, 30)
            return False
            
    except Exception as e:
        print(f"Authentication check error: {e}")
        cache_manager.set(cache_key, False, 30)
        return False

def save_tokens(oauth):
    """Save OAuth tokens to file."""
    try:
        tokens = {
            'access_token': oauth.access_token,
            'refresh_token': oauth.refresh_token,
            'timestamp': time.time()
        }
        
        with open(Config.TOKEN_FILE, 'w') as f:
            json.dump(tokens, f, indent=2)
        print("💾 Tokens saved successfully")
    except Exception as e:
        print(f"Error saving tokens: {e}")

def clear_saved_tokens():
    """Clear saved tokens."""
    try:
        if os.path.exists(Config.TOKEN_FILE):
            os.remove(Config.TOKEN_FILE)
        cache_manager.delete("auth_status")
        global oauth_instance
        oauth_instance = None
        print("🗑️ Tokens cleared")
    except Exception as e:
        print(f"Error clearing tokens: {e}")

def invalidate_user_caches(oauth):
    """Invalidate all user-related caches when anime list changes."""
    try:
        client_id = oauth.client_id
        
        # Clear all anime list caches
        statuses = ['watching', 'completed', 'plan_to_watch', 'on_hold', 'dropped']
        for status in statuses:
            cache_key = f"anime_list_{status}_{client_id}"
            cache_manager.delete(cache_key)
        
        # Clear dashboard-related caches
        cache_manager.delete(f"recent_anime_{client_id}")
        cache_manager.delete(f"anime_stats_{client_id}")
        cache_manager.delete(f"user_data_{client_id}")
        
        # Clear dashboard cache
        global dashboard_cache
        dashboard_cache['data'] = None
        dashboard_cache['timestamp'] = 0
        
        print("🔄 User caches invalidated")
    except Exception as e:
        print(f"Error invalidating caches: {e}")

@app.route('/')
@monitor_performance("dashboard")
def index():
    """Main dashboard page with optimized data loading."""
    if not is_authenticated():
        return redirect(url_for('login'))
    
    try:
        oauth = get_oauth_instance()
        
        # Check if cache refresh is requested
        force_refresh = request.args.get('refresh', '').lower() == 'true'
        
        # Get dashboard data using optimized caching and threading
        dashboard_data = get_dashboard_data(oauth, force_refresh=force_refresh)
        
        if force_refresh:
            print("🔄 Force refreshed dashboard data")
        
        return render_template('dashboard.html', 
                             user=dashboard_data.get('user', {}),
                             stats=dashboard_data.get('stats', {}),
                             recent=dashboard_data.get('recent', {}),
                             loading=dashboard_data.get('loading', False))
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/dashboard')
@monitor_performance("api_dashboard")
def api_dashboard():
    """API endpoint for dashboard data refresh with caching."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        oauth = get_oauth_instance()
        force_refresh = request.args.get('refresh', 'false').lower() == 'true'
        
        dashboard_data = get_dashboard_data(oauth, force_refresh=force_refresh)
        
        return jsonify(dashboard_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/login')
def login():
    """Login page."""
    return render_template('login.html')

@app.route('/authenticate')
def authenticate():
    """Start OAuth authentication process with improved error handling."""
    try:
        oauth = get_oauth_instance()
        token_data = oauth.authenticate()
        
        # Save tokens using the new function
        save_tokens(oauth)
        
        # Clear auth cache to force refresh
        cache_manager.delete("auth_status")
        
        print("✅ Authentication successful!")
        return redirect(url_for('index'))
    except Exception as e:
        error_msg = f"Authentication failed: {str(e)}"
        print(f"❌ {error_msg}")
        return render_template('error.html', error=error_msg)

@app.route('/reauth')
def reauth():
    """Force re-authentication by clearing tokens."""
    clear_saved_tokens()
    return redirect(url_for('login'))

@app.route('/auth-status')
def auth_status():
    """Check authentication status (useful for debugging)."""
    try:
        oauth = get_oauth_instance()
        has_tokens = bool(oauth.access_token and oauth.refresh_token)
        
        if has_tokens:
            # Test the token
            start_time = time.time()
            response = oauth.make_authenticated_request("users/@me")
            duration = time.time() - start_time
            
            return jsonify({
                'authenticated': response.status_code == 200,
                'has_access_token': bool(oauth.access_token),
                'has_refresh_token': bool(oauth.refresh_token),
                'token_test_status': response.status_code,
                'response_time': round(duration, 3),
                'token_file_exists': os.path.exists(Config.TOKEN_FILE)
            })
        else:
            return jsonify({
                'authenticated': False,
                'has_access_token': False,
                'has_refresh_token': False,
                'token_file_exists': os.path.exists(Config.TOKEN_FILE)
            })
    except Exception as e:
        return jsonify({
            'authenticated': False,
            'error': str(e),
            'token_file_exists': os.path.exists(Config.TOKEN_FILE)
        })

@app.route('/demo')
@monitor_performance("demo_dashboard")
def demo():
    """Demo dashboard with mock data to test optimizations without authentication."""
    try:
        # Generate mock dashboard data
        demo_data = generate_demo_data()
        
        return render_template('dashboard.html', 
                             user=demo_data.get('user', {}),
                             stats=demo_data.get('stats', {}),
                             recent=demo_data.get('recent', {}),
                             loading=False,
                             demo_mode=True)
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/demo/dashboard')
@monitor_performance("api_demo_dashboard")
def api_demo_dashboard():
    """Demo API endpoint for testing without authentication."""
    try:
        demo_data = generate_demo_data()
        return jsonify(demo_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def generate_demo_data():
    """Generate realistic demo data for testing."""
    import random
    
    # Cache demo data briefly to test caching system
    cache_key = "demo_data"
    cached_data = cache_manager.get(cache_key)
    if cached_data:
        return cached_data
    
    # Simulate some processing time
    time.sleep(0.1)
    
    demo_data = {
        'user': {
            'id': 123456,
            'name': 'Demo User',
            'joined_at': '2020-01-01T00:00:00+00:00'
        },
        'stats': {
            'num_items_watching': random.randint(5, 15),
            'num_items_completed': random.randint(50, 200),
            'num_items_on_hold': random.randint(0, 10),
            'num_items_dropped': random.randint(0, 20),
            'num_items_plan_to_watch': random.randint(10, 50),
            'num_days_watched': round(random.uniform(10, 100), 1),
            'num_days_watching': round(random.uniform(1, 10), 1),
            'num_days_completed': round(random.uniform(10, 90), 1),
            'num_days_on_hold': round(random.uniform(0, 5), 1),
            'num_days_dropped': round(random.uniform(0, 10), 1),
            'num_episodes': random.randint(100, 2000),
            'num_times_rewatched': random.randint(0, 50),
            'mean_score': round(random.uniform(6.0, 9.0), 1)
        },
        'recent': {
            'recent_watching': [
                {
                    'node': {
                        'id': 16498,
                        'title': 'Attack on Titan',
                        'main_picture': {
                            'medium': 'https://cdn.myanimelist.net/images/anime/10/47347.jpg'
                        }
                    },
                    'list_status': {
                        'status': 'watching',
                        'num_episodes_watched': 15,
                        'score': 9
                    }
                },
                {
                    'node': {
                        'id': 44511,
                        'title': 'Demon Slayer',
                        'main_picture': {
                            'medium': 'https://cdn.myanimelist.net/images/anime/1286/99889.jpg'
                        }
                    },
                    'list_status': {
                        'status': 'watching',
                        'num_episodes_watched': 8,
                        'score': 8
                    }
                }
            ],
            'recent_completed': [
                {
                    'node': {
                        'id': 21,
                        'title': 'One Piece',
                        'main_picture': {
                            'medium': 'https://cdn.myanimelist.net/images/anime/6/73245.jpg'
                        }
                    },
                    'list_status': {
                        'status': 'completed',
                        'num_episodes_watched': 1000,
                        'score': 10
                    }
                }
            ]
        },
        'loading': False,
        'demo': True
    }
    
    # Cache demo data for 30 seconds to test caching
    cache_manager.set(cache_key, demo_data, 30)
    
    return demo_data

@app.route('/anime/<status>')
@monitor_performance("anime_list")
def anime_list(status):
    """Show anime list by status with caching."""
    print(f"🔍 DEBUG: Accessing anime list for status: {status}")
    print(f"🔍 DEBUG: Is authenticated: {is_authenticated()}")
    
    # TEMPORARY: Skip authentication for debugging
    # if not is_authenticated():
    #     print("❌ Not authenticated, redirecting to login")
    #     return redirect(url_for('login'))
    
    try:
        oauth = get_oauth_instance()
        
        # Check if cache refresh is requested
        force_refresh = request.args.get('refresh', '').lower() == 'true'
        
        # Use caching for anime lists
        cache_key = f"anime_list_{status}_{oauth.client_id}"
        cached_list = None if force_refresh else cache_manager.get(cache_key)
        
        if cached_list is None:
            # Use the new pagination method to get ALL entries
            start_time = time.time()
            print(f"🔍 DEBUG: Fetching anime list from API for status: {status}")
            anime_list = oauth.get_all_user_anime_list(status=status)
            print(f"🔍 DEBUG: Received {len(anime_list) if anime_list else 0} items from API")
            if anime_list and len(anime_list) > 0:
                print(f"🔍 DEBUG: First item keys: {list(anime_list[0].keys()) if isinstance(anime_list[0], dict) else 'Not a dict'}")
            performance_monitor.track_api_call(f"user_anime_list_{status}", time.time() - start_time, True)
            
            # Cache the result
            cache_manager.set(cache_key, anime_list, Config.get_cache_ttl('user_list'))
            
            # Log cache refresh
            if force_refresh:
                print(f"🔄 Force refreshed anime list for status: {status}")
        else:
            anime_list = cached_list
            print(f"🔍 DEBUG: Using cached list with {len(anime_list) if anime_list else 0} items")
        
        status_names = {
            'watching': 'Currently Watching',
            'completed': 'Completed',
            'plan_to_watch': 'Plan to Watch',
            'on_hold': 'On Hold',
            'dropped': 'Dropped'
        }
        
        return render_template('anime_list.html', 
                             anime_list=anime_list, 
                             status=status,
                             status_name=status_names.get(status, status.title()))
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/search')
@monitor_performance("search")
def search():
    """Search anime with optimized caching and performance."""
    if not is_authenticated():
        return redirect(url_for('login'))
    
    query = request.args.get('q', '').strip()
    results = []
    
    if query:
        try:
            oauth = get_oauth_instance()
            
            # Check cache first
            cache_key = f"search_{hashlib.md5(query.encode()).hexdigest()}"
            cached_results = cache_manager.get(cache_key)
            
            if cached_results is not None:
                results = cached_results
            else:
                # First get basic search results
                with monitor_api_call("anime_search"):
                    response = oauth.make_authenticated_request("anime", params={
                        "q": query, 
                        "limit": Config.DEFAULT_SEARCH_LIMIT,
                        "fields": Config.get_api_fields('anime_search')
                    })
                
                if response.status_code == 200:
                    search_data = response.json()
                    basic_results = search_data.get('data', [])
                    
                    # Enhance results with detailed information using optimized multithreading
                    results = enhance_search_results_threaded(oauth, basic_results, 
                                                            max_workers=Config.MAX_CONCURRENT_REQUESTS)
                    
                    # Cache the enhanced results
                    cache_manager.set(cache_key, results, Config.get_cache_ttl('search'))
                
        except Exception as e:
            return render_template('error.html', error=str(e))
    
    return render_template('search.html', query=query, results=results)

@app.route('/api/search')
def api_search():
    """API endpoint for anime search."""
    query = request.args.get('q', '').strip()
    limit = request.args.get('limit', 10)
    
    print(f"Search request: query='{query}', limit={limit}")  # Debug log
    
    if not query:
        return jsonify({'data': [], 'message': 'No query provided'})
    
    try:
        limit = int(limit)
        if limit > 50:  # Prevent excessive requests
            limit = 50
    except (ValueError, TypeError):
        limit = 10
    
    # Check authentication with better error handling
    try:
        oauth = get_oauth_instance()
        if not oauth or not oauth.access_token:
            print("No OAuth instance or access token")  # Debug log
            return jsonify({'error': 'Not authenticated - please refresh the page'}), 401
    except Exception as e:
        print(f"Authentication error: {e}")  # Debug log
        return jsonify({'error': f'Authentication error: {str(e)}'}), 401

    try:
        print(f"Making search request for: {query}")  # Debug log
        response = oauth.make_authenticated_request("anime", params={
            "q": query, 
            "limit": limit,
            "fields": "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source,genres,studios"
        })
        
        print(f"Search API response status: {response.status_code}")  # Debug log
        
        if response.status_code == 200:
            search_data = response.json()
            print(f"Search returned {len(search_data.get('data', []))} results")  # Debug log
            
            # Enhance search results with detailed information using multithreading
            if search_data.get('data'):
                basic_results = search_data['data'][:limit]  # Process up to limit
                enhanced_results = enhance_search_results_threaded(oauth, basic_results, max_workers=6)
                search_data['data'] = enhanced_results
            
            # Debug: Log the first result to see structure
            if search_data.get('data') and len(search_data['data']) > 0:
                print("DEBUG: Enhanced search result structure:")
                first_result = search_data['data'][0]
                print(f"Title: {first_result.get('node', {}).get('title')}")
                print(f"Num episodes: {first_result.get('node', {}).get('num_episodes')}")
                print(f"Media type: {first_result.get('node', {}).get('media_type')}")
                print(f"Genres: {first_result.get('node', {}).get('genres')}")
                print(f"All fields: {list(first_result.get('node', {}).keys())}")
            return jsonify(search_data)
        else:
            print(f"API error response: {response.text}")  # Debug log
            return jsonify({'error': f'Search API error: {response.status_code} - {response.text}'}), response.status_code
            
    except Exception as e:
        print(f"Search exception: {e}")  # Debug log
        return jsonify({'error': f'Search failed: {str(e)}'}), 500

@app.route('/api/stats')
def api_stats():
    """API endpoint for statistics."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        oauth = get_oauth_instance()
        stats = oauth.get_anime_statistics()
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/anime/<int:anime_id>')
def api_anime_details(anime_id):
    """API endpoint for getting detailed anime information."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        oauth = get_oauth_instance()
        
        # Get anime details
        response = oauth.make_authenticated_request(f"anime/{anime_id}", params={
            "fields": "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source,genres,studios,synopsis,rating,popularity,rank,alternative_titles"
        })
        
        if response.status_code == 200:
            anime_data = response.json()
            
            # Try to get user's list status for this anime
            try:
                list_response = oauth.make_authenticated_request("users/@me/animelist", params={
                    "fields": "list_status",
                    "limit": 1000
                })
                
                if list_response.status_code == 200:
                    list_data = list_response.json()
                    for anime in list_data.get('data', []):
                        if anime['node']['id'] == anime_id:
                            anime_data['my_list_status'] = anime['list_status']
                            break
            except Exception as e:
                print(f"Error fetching list status: {e}")
                # Continue without list status if this fails
            
            return jsonify(anime_data)
        else:
            return jsonify({'error': f'Anime details API error: {response.status_code}'}), response.status_code
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/list-status/<int:anime_id>')
def api_list_status(anime_id):
    """Check if anime is in user's list."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        oauth = get_oauth_instance()
        
        # More efficient approach: search all statuses with higher limit
        # and check in a single call rather than multiple API calls
        try:
            response = oauth.make_authenticated_request("users/@me/animelist", params={
                "fields": "list_status",
                "limit": 1000,
                "sort": "list_updated_at"
            })
            
            if response.status_code == 200:
                data = response.json()
                for anime in data.get('data', []):
                    if anime['node']['id'] == anime_id:
                        list_status = anime.get('list_status', {})
                        return jsonify({
                            'in_list': True,
                            'status': list_status.get('status', 'unknown'),
                            'list_status': list_status
                        })
        except Exception as e:
            print(f"Error checking user anime list: {e}")
                
        # If not found in the list, return not in list
        return jsonify({'in_list': False})
        
    except Exception as e:
        print(f"Error in api_list_status: {e}")
        return jsonify({'error': str(e), 'in_list': False}), 500

@app.route('/api/add-to-list', methods=['POST'])
def api_add_to_list():
    """Add anime to user's list with cache invalidation."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        anime_id = data.get('anime_id')
        status = data.get('status', 'plan_to_watch')
        
        if not anime_id:
            return jsonify({'error': 'Anime ID is required'}), 400
        
        oauth = get_oauth_instance()
        response = oauth.make_authenticated_request(
            f"anime/{anime_id}/my_list_status",
            method="PATCH",
            data={
                'status': status,
                'score': 0
            }
        )
        
        if response.status_code in [200, 201]:
            # Invalidate user caches since the list changed
            invalidate_user_caches(oauth)
            
            return jsonify({
                'success': True, 
                'status': status,
                'message': f'Anime added to {status.replace("_", " ")} list'
            })
        elif response.status_code == 400:
            # Might already be in list, try to get current status
            try:
                get_response = oauth.make_authenticated_request(f"anime/{anime_id}", params={
                    "fields": "my_list_status"
                })
                if get_response.status_code == 200:
                    anime_data = get_response.json()
                    if anime_data.get('my_list_status'):
                        return jsonify({
                            'success': False, 
                            'error': 'Anime already in your list',
                            'current_status': anime_data['my_list_status'].get('status')
                        })
            except:
                pass
            return jsonify({'error': f'API error: {response.status_code} - {response.text}'}), response.status_code
        else:
            return jsonify({'error': f'API error: {response.status_code}'}), response.status_code
            
    except Exception as e:
        print(f"Error in api_add_to_list: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/remove-from-list', methods=['POST'])
def api_remove_from_list():
    """Remove anime from user's list with cache invalidation."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        anime_id = data.get('anime_id')
        
        if not anime_id:
            return jsonify({'error': 'Anime ID is required'}), 400
        
        oauth = get_oauth_instance()
        response = oauth.make_authenticated_request(
            f"anime/{anime_id}/my_list_status",
            method="DELETE"
        )
        
        if response.status_code in [200, 204]:
            # Invalidate user caches since the list changed
            invalidate_user_caches(oauth)
            
            return jsonify({
                'success': True,
                'message': 'Anime removed from your list'
            })
        else:
            return jsonify({'error': f'API error: {response.status_code}'}), response.status_code
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/progress/<status>')
def api_progress(status):
    """API endpoint to get progress for loading large lists."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        oauth = get_oauth_instance()
        
        # This is a simplified progress indicator
        # In a real implementation, you might want to use WebSockets or Server-Sent Events
        anime_list = oauth.get_all_user_anime_list(status=status)
        
        return jsonify({
            'status': 'complete',
            'count': len(anime_list),
            'message': f'Loaded {len(anime_list)} {status.replace("_", " ")} entries'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/update-episodes', methods=['POST'])
def update_episodes():
    """API endpoint to update episode count for an anime."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        anime_id = data.get('anime_id')
        episodes_watched = data.get('episodes_watched')
        
        if anime_id is None or episodes_watched is None:
            return jsonify({'error': 'Missing anime_id or episodes_watched'}), 400
        
        # Validate episodes_watched is a non-negative integer
        try:
            episodes_watched = int(episodes_watched)
            if episodes_watched < 0:
                return jsonify({'error': 'Episodes watched cannot be negative'}), 400
        except (ValueError, TypeError):
            return jsonify({'error': 'Episodes watched must be a valid number'}), 400
        
        oauth = get_oauth_instance()
        
        # Prepare the update data - MyAnimeList API expects form data
        # Use correct parameter name: num_watched_episodes (not num_episodes_watched)
        update_data = {
            'num_watched_episodes': episodes_watched
        }
        
        # Make the API call to update the anime list entry
        url = f"anime/{anime_id}/my_list_status"
        response = oauth.make_authenticated_request(
            url, 
            method='PATCH',
            data=update_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        if response.status_code == 200:
            response_data = response.json()
            
            # Invalidate caches since the episode count changed
            # This might also affect status (e.g., automatically marking as completed)
            invalidate_user_caches(oauth)
            
            return jsonify({
                'success': True,
                'episodes_watched': episodes_watched,
                'status': response_data.get('status'),
                'message': f'Successfully updated episodes to {episodes_watched}'
            })
        else:
            error_msg = f"API error: {response.status_code}"
            try:
                error_data = response.json()
                error_msg = error_data.get('message', error_msg)
            except:
                pass
            
            return jsonify({'error': error_msg}), response.status_code
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/logout')
def logout():
    """Logout and clear tokens."""
    global oauth_instance
    oauth_instance = None
    
    # Clear authentication cache
    cache_manager.delete("auth_status")
    
    # Remove saved tokens
    if os.path.exists(Config.TOKEN_FILE):
        os.remove(Config.TOKEN_FILE)
    
    return redirect(url_for('login'))

# New performance and monitoring endpoints
@app.route('/api/performance')
@monitor_performance("performance_stats")
def api_performance():
    """API endpoint for performance statistics."""
    try:
        stats = performance_monitor.get_stats()
        cache_stats = cache_manager.get_stats()
        
        # Combine performance and cache statistics
        combined_stats = {
            **stats,
            'cache_performance': cache_stats
        }
        
        return jsonify(combined_stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cache/clear', methods=['POST'])
@monitor_performance("cache_clear")
def api_cache_clear():
    """API endpoint to clear cache."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        cache_type = request.json.get('type', 'all') if request.json else 'all'
        
        if cache_type == 'all':
            cache_manager.clear()
            # Also clear dashboard cache
            global dashboard_cache
            dashboard_cache['data'] = None
            dashboard_cache['timestamp'] = 0
            message = "All caches cleared"
        else:
            # Clear specific cache type (would need implementation)
            message = f"Cache type '{cache_type}' not implemented"
        
        return jsonify({'success': True, 'message': message})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cache/cleanup', methods=['POST'])
@monitor_performance("cache_cleanup")
def api_cache_cleanup():
    """API endpoint to cleanup expired cache entries."""
    try:
        removed_count = cache_manager.cleanup_expired()
        return jsonify({
            'success': True, 
            'removed_count': removed_count,
            'message': f"Removed {removed_count} expired cache entries"
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/random-qts')
def random_qts():
    """Serve a random image from the QTS folder."""
    try:
        qts_folder = os.path.join('static', 'qts')
        
        # Get all image files from the QTS folder
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.gif', '*.webp']
        image_files = []
        
        for extension in image_extensions:
            pattern = os.path.join(qts_folder, extension)
            image_files.extend(glob.glob(pattern))
            # Also check uppercase extensions
            pattern = os.path.join(qts_folder, extension.upper())
            image_files.extend(glob.glob(pattern))
        
        if not image_files:
            # Return a default image or error if no images found
            return jsonify({'error': 'No images found in QTS folder'}), 404
        
        # Select a random image
        random_image = random.choice(image_files)
        
        # Return just the filename for the frontend to request
        filename = os.path.basename(random_image)
        return jsonify({'image': f'/static/qts/{filename}'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/calendar')
def calendar_page():
    """Anime calendar page."""
    if not is_authenticated():
        return redirect(url_for('login'))
    
    return render_template('calendar.html')

@app.route('/api/anime-calendar')
def anime_calendar():
    """API endpoint for getting anime release calendar using MyAnimeList broadcast data."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        week_offset = int(request.args.get('week_offset', 0))
        
        # Calculate week start (Monday) and end (Sunday)
        today = datetime.now().date()
        week_start = today - timedelta(days=today.weekday()) + timedelta(weeks=week_offset)
        week_end = week_start + timedelta(days=6)
        
        oauth = get_oauth_instance()
        
        # Get user's anime list to check which shows they're watching
        user_anime = {}
        try:
            user_response = oauth.make_authenticated_request("users/@me/animelist", params={
                "fields": "list_status",
                "status": "watching",
                "limit": 1000
            })
            
            if user_response.status_code == 200:
                user_data = user_response.json()
                for anime in user_data.get('data', []):
                    user_anime[anime['node']['id']] = True
        except Exception as e:
            print(f"Error fetching user anime list: {e}")
        
        # Get seasonal anime (current season's airing shows)
        season_year = today.year
        current_month = today.month
        
        # Determine season
        if current_month in [12, 1, 2]:
            season = 'winter'
        elif current_month in [3, 4, 5]:
            season = 'spring'
        elif current_month in [6, 7, 8]:
            season = 'summer'
        else:
            season = 'fall'
        
        print(f"Fetching {season} {season_year} anime...")
        
        # Fetch seasonal anime with broadcast information
        seasonal_response = oauth.make_authenticated_request(f"anime/season/{season_year}/{season}", params={
            "fields": "id,title,main_picture,broadcast,num_episodes,status,mean,genres",
            "limit": 500,
            "sort": "anime_score"
        })
        
        print(f"MAL API response status: {seasonal_response.status_code}")
        
        # Also try to get some popular currently airing anime as fallback
        if seasonal_response.status_code != 200:
            print("Trying ranking/airing endpoint as fallback...")
            seasonal_response = oauth.make_authenticated_request("anime/ranking", params={
                "ranking_type": "airing",
                "fields": "id,title,main_picture,broadcast,num_episodes,status,mean,genres",
                "limit": 100
            })
        
        schedule = {}
        total_anime_count = 0
        filtered_count = 0
        
        if seasonal_response.status_code == 200:
            seasonal_data = seasonal_response.json()
            total_anime_count = len(seasonal_data.get('data', []))
            print(f"Found {total_anime_count} seasonal anime")
            
            for anime_data in seasonal_data.get('data', []):
                anime = anime_data['node']
                
                # Less restrictive filtering - include more anime
                status = anime.get('status')
                if status not in ['currently_airing', 'finished_airing']:
                    continue
                
                broadcast = anime.get('broadcast', {})
                # If no broadcast info, try to assign it to a random day
                if not broadcast:
                    # For anime without broadcast info, distribute randomly across the week
                    import hashlib
                    anime_hash = int(hashlib.md5(str(anime['id']).encode()).hexdigest(), 16)
                    day_of_week = anime_hash % 7
                    start_time = "TBA"
                else:
                    day_of_week = broadcast.get('day_of_week')
                    start_time = broadcast.get('start_time')
                
                if day_of_week is None:
                    # Assign to a random day if still no day info
                    day_of_week = anime['id'] % 7
                
                filtered_count += 1
                
                # Convert day_of_week to date within our target week
                mal_to_python_day = {
                    0: 6,  # Sunday -> 6
                    1: 0,  # Monday -> 0
                    2: 1,  # Tuesday -> 1
                    3: 2,  # Wednesday -> 2
                    4: 3,  # Thursday -> 3
                    5: 4,  # Friday -> 4
                    6: 5   # Saturday -> 5
                }
                
                python_day = mal_to_python_day.get(day_of_week, day_of_week % 7)
                
                # Calculate the actual date
                target_date = week_start + timedelta(days=python_day)
                date_str = target_date.isoformat()
                
                # Format broadcast time
                broadcast_time = "TBA"
                if start_time:
                    try:
                        broadcast_time = start_time
                    except:
                        broadcast_time = "TBA"
                
                # Add to schedule
                if date_str not in schedule:
                    schedule[date_str] = []
                
                # Calculate episode number (rough estimate based on weeks since season start)
                episode_num = "?"
                try:
                    # Simple estimation: if it's been X weeks since season start
                    weeks_since_start = abs((today - week_start).days) // 7 + 1
                    if weeks_since_start > 0 and weeks_since_start <= anime.get('num_episodes', 24):
                        episode_num = weeks_since_start
                except:
                    episode_num = "?"
                
                # Get score
                score = anime.get('mean', 0)
                score_display = f"★ {score:.1f}" if score and score > 0 else ""
                
                schedule[date_str].append({
                    'id': anime['id'],
                    'title': anime['title'],
                    'broadcast_time': broadcast_time,
                    'episode': episode_num,
                    'in_user_list': anime['id'] in user_anime,
                    'image': anime.get('main_picture', {}).get('medium', ''),
                    'score': score,
                    'score_display': score_display,
                    'genres': anime.get('genres', [])
                })
        
        print(f"Processed {filtered_count}/{total_anime_count} anime into calendar")
        total_entries = sum(len(day_anime) for day_anime in schedule.values())
        print(f"Total calendar entries: {total_entries}")
        
        # Sort each day's anime by broadcast time
        for date_str in schedule:
            schedule[date_str].sort(key=lambda x: x['broadcast_time'] if x['broadcast_time'] != 'TBA' else 'ZZZ')
        
        calendar_data = {
            'schedule': schedule,
            'week_start': week_start.isoformat(),
            'week_end': week_end.isoformat(),
            'data_source': 'MyAnimeList'
        }
        
        return jsonify(calendar_data)
        
    except Exception as e:
        print(f"Calendar error: {e}")
        return jsonify({'error': str(e)}), 500
        return jsonify({'error': str(e)}), 500

@app.route('/api/test-calendar')
def test_calendar():
    """Test endpoint for calendar without authentication (for debugging)."""
    try:
        # Simple test data
        today = datetime.now().date()
        week_start = today - timedelta(days=today.weekday())
        week_end = week_start + timedelta(days=6)
        
        # Create test schedule
        schedule = {}
        test_anime = [
            {
                'title': 'Attack on Titan', 
                'time': '19:00',
                'image': 'https://cdn.myanimelist.net/images/anime/10/47347.jpg'
            },
            {
                'title': 'Demon Slayer', 
                'time': '20:00',
                'image': 'https://cdn.myanimelist.net/images/anime/1286/99889.jpg'
            },
            {
                'title': 'One Piece', 
                'time': '21:00',
                'image': 'https://cdn.myanimelist.net/images/anime/6/73245.jpg'
            }
        ]
        
        for i in range(7):
            date = week_start + timedelta(days=i)
            date_str = date.isoformat()
            schedule[date_str] = []
            
            # Add some test anime to each day
            for j, anime in enumerate(test_anime):
                if (i + j) % 2 == 0:  # Distribute anime across days
                    schedule[date_str].append({
                        'id': 1000 + j,
                        'title': f"{anime['title']} - Day {i+1}",
                        'broadcast_time': anime['time'],
                        'episode': j + 1,
                        'in_user_list': j == 0,
                        'image': anime['image'],
                        'score': 8.5,
                        'score_display': '★ 8.5'
                    })
        
        calendar_data = {
            'schedule': schedule,
            'week_start': week_start.isoformat(),
            'week_end': week_end.isoformat(),
            'data_source': 'Test Data'
        }
        
        return jsonify(calendar_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/test-anime/<status>')
def test_anime_list(status):
    """Test anime list without authentication - DEBUG ONLY"""
    print(f"🧪 TEST: Accessing anime list for status: {status}")
    
    try:
        # Use the existing OAuth instance function that handles client_id properly
        if not is_authenticated():
            return "❌ Not authenticated. Please visit /login first or use the main /anime/<status> route after authentication."
        
        oauth = get_oauth_instance()
        
        # Try to get anime list
        print(f"🧪 TEST: Attempting to fetch anime list...")
        anime_list = oauth.get_all_user_anime_list(status=status)
        print(f"🧪 TEST: Received {len(anime_list) if anime_list else 0} items")
        
        if anime_list and len(anime_list) > 0:
            print(f"🧪 TEST: First item: {anime_list[0]}")
        
        status_names = {
            'watching': 'Currently Watching',
            'completed': 'Completed', 
            'plan_to_watch': 'Plan to Watch',
            'on_hold': 'On Hold',
            'dropped': 'Dropped'
        }
        
        return render_template('test_anime_list.html',
                             anime_list=anime_list,
                             status=status,
                             status_name=status_names.get(status, status.title()))
    except Exception as e:
        print(f"🧪 TEST ERROR: {e}")
        return render_template('error.html', error=str(e))

def test_optimizations():
    """Run a series of tests to verify optimizations are working."""
    results = {
        'timestamp': time.time(),
        'tests': {}
    }
    
    # Test 1: Cache system
    test_key = "optimization_test"
    cache_manager.set(test_key, {"test": "data"}, 60)
    cached_data = cache_manager.get(test_key)
    results['tests']['cache_system'] = {
        'status': 'pass' if cached_data else 'fail',
        'details': 'Cache storage and retrieval working'
    }
    
    # Test 2: Performance monitoring
    perf_stats = performance_monitor.get_stats()
    results['tests']['performance_monitoring'] = {
        'status': 'pass' if perf_stats else 'fail',
        'details': f"Tracking {perf_stats.get('total_requests', 0)} requests"
    }
    
    # Test 3: Background tasks
    task_status = 'pass' if background_task_manager.running else 'fail'
    results['tests']['background_tasks'] = {
        'status': task_status,
        'details': f"Background manager running: {background_task_manager.running}"
    }
    
    # Test 4: Configuration
    config_test = hasattr(Config, 'DEFAULT_CACHE_TTL')
    results['tests']['configuration'] = {
        'status': 'pass' if config_test else 'fail',
        'details': f"Config loaded, cache TTL: {getattr(Config, 'DEFAULT_CACHE_TTL', 'N/A')}"
    }
    
    # Test 5: Request deduplication
    dedup_test = hasattr(request_deduplicator, 'active_requests')
    results['tests']['request_deduplication'] = {
        'status': 'pass' if dedup_test else 'fail',
        'details': 'Request deduplicator initialized'
    }
    
    # Overall status
    all_tests_pass = all(test['status'] == 'pass' for test in results['tests'].values())
    results['overall_status'] = 'pass' if all_tests_pass else 'fail'
    results['message'] = 'All optimizations working correctly!' if all_tests_pass else 'Some optimizations have issues'
    
    return results

@app.route('/api/test-optimizations')
def api_test_optimizations():
    """API endpoint to run optimizations test."""
    try:
        results = test_optimizations()
        return jsonify(results)
    except Exception as e:
        return jsonify({
            'overall_status': 'fail',
            'error': str(e),
            'message': 'Error testing optimizations'
        }), 500

@app.route('/api/update-status', methods=['POST'])
def api_update_status():
    """Update anime status with cache invalidation."""
    if not is_authenticated():
        return jsonify({'error': 'Not authenticated'}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        anime_id = data.get('anime_id')
        new_status = data.get('status')
        
        if not anime_id or not new_status:
            return jsonify({'error': 'Missing anime_id or status'}), 400
        
        # Validate status
        valid_statuses = ['watching', 'completed', 'plan_to_watch', 'on_hold', 'dropped']
        if new_status not in valid_statuses:
            return jsonify({'error': f'Invalid status. Must be one of: {", ".join(valid_statuses)}'}), 400
        
        oauth = get_oauth_instance()
        
        # Prepare the update data
        update_data = {
            'status': new_status
        }
        
        # Add optional fields if provided
        if 'score' in data:
            update_data['score'] = data['score']
        if 'num_watched_episodes' in data:
            update_data['num_watched_episodes'] = data['num_watched_episodes']
        
        # Make the API call to update the anime status
        url = f"anime/{anime_id}/my_list_status"
        response = oauth.make_authenticated_request(
            url, 
            method='PATCH',
            data=update_data,
            headers={'Content-Type': 'application/x-www-form-urlencoded'}
        )
        
        if response.status_code == 200:
            response_data = response.json()
            
            # Invalidate user caches since the status changed
            invalidate_user_caches(oauth)
            
            return jsonify({
                'success': True,
                'anime_id': anime_id,
                'old_status': data.get('old_status', 'unknown'),
                'new_status': new_status,
                'message': f'Successfully updated status to {new_status.replace("_", " ")}'
            })
        else:
            error_msg = f"API error: {response.status_code}"
            try:
                error_data = response.json()
                error_msg = error_data.get('message', error_msg)
            except:
                pass
            
            return jsonify({'error': error_msg}), response.status_code
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Doujin upload configuration
UPLOAD_FOLDER = os.path.join('static', 'doujins', 'uploads')
GALLERY_FOLDER = os.path.join('static', 'doujins', 'gallery')
ALLOWED_EXTENSIONS = {'zip', 'cbz'}
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB
ALLOWED_IMAGE_TYPES = {'image/jpeg', 'image/png', 'image/gif'}

# Default languages list for autocomplete
LANGUAGES = ['english', 'japanese', 'chinese', 'korean', 'translated']

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GALLERY_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def allowed_image_type(file_content):
    mime = magic.from_buffer(file_content, mime=True)
    return mime in ALLOWED_IMAGE_TYPES

def process_image(image_data):
    """Process and optimize an image"""
    try:
        img = Image.open(io.BytesIO(image_data))
        img = img.convert('RGB')
        
        # Calculate new size while maintaining aspect ratio
        max_size = (1920, 1920)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        output = io.BytesIO()
        img.save(output, format='JPEG', quality=85, optimize=True)
        return output.getvalue()
    except Exception:
        return None

def clean_tags(tags):
    """Clean and normalize tags from raw input"""
    # Convert to list if string (handle both comma and space-separated)
    if isinstance(tags, str):
        # Split by commas first, then by spaces if no commas found
        if ',' in tags:
            tags = [t.strip() for t in tags.split(',')]
        else:
            tags = [t.strip() for t in tags.split()]
    elif isinstance(tags, (list, tuple)):
        # If it's already a list, make a copy to avoid modifying the input
        tags = list(tags)
    else:
        # If it's neither string nor list, return empty list
        return []
    
    # Normalize and clean each tag
    cleaned_tags = []
    for tag in tags:
        # Skip empty tags
        if not tag or not tag.strip():
            continue
        # Clean the tag
        clean_tag = tag.lower().strip()
        # Skip if too long
        if len(clean_tag) > 50:
            continue
        cleaned_tags.append(clean_tag)
    
    # Remove duplicates while preserving order
    seen = set()
    return [tag for tag in cleaned_tags if not (tag in seen or seen.add(tag))]

def parse_doujin_folder_name(folder_name):
    """Parse a doujin folder name with metadata in brackets.
    Example: [123855][minase][(C87) [DRAGON PANDA (Minase)] Shokugeki no Haisha (Shokugeki no Soma) [Chinese] [脸肿汉化组]]
    """
    metadata = {
        'id': '',
        'artists': [],
        'groups': [],
        'title': '',
        'parody': [],
        'language': [],
        'event': '',
        'translators': [],
        'tags': []  # Added tags field
    }
    
    # Extract ID if present
    id_match = re.match(r'\[(\d+)\]', folder_name)
    if id_match:
        metadata['id'] = id_match.group(1)
    
    # Extract artist names (first artist bracket after ID)
    artist_match = re.search(r'\[\d+\]\[([^\[\]]+?)\]', folder_name)
    if artist_match:
        metadata['artists'].append(artist_match.group(1))
    
    # Extract event info (e.g., C87)
    event_match = re.search(r'\((C\d+)\)', folder_name)
    if event_match:
        metadata['event'] = event_match.group(1)
    
    # Extract groups
    group_matches = re.findall(r'\[([^\[\]]+?)\s*\(([^\(\)]+)\)\]', folder_name)
    for group, artist in group_matches:
        metadata['groups'].append(group.strip())
        if artist not in metadata['artists']:
            metadata['artists'].append(artist.strip())
    
    # Extract main title and parody
    title_match = re.search(r'\]([^\[\]]+?)\(([^\(\)]+?)\)', folder_name)
    if title_match:
        metadata['title'] = title_match.group(1).strip()
        metadata['parody'] = [p.strip() for p in title_match.group(2).split(',')]
    elif title_match := re.search(r'\]([^\[\]]+?)(?:\[|$)', folder_name):
        metadata['title'] = title_match.group(1).strip()
    
    # Extract language and translation group
    lang_match = re.search(r'\[(Chinese|English|Japanese)\](?:\s*\[([^\[\]]+)\])?', folder_name)
    if lang_match:
        metadata['language'] = [lang_match.group(1).lower()]
        if lang_match.group(2):
            metadata['translators'] = [lang_match.group(2)]
    
    # Extract title from last part of folder name
    title_match = re.search(r'\]([^\[\]]+?)(?:\[|$)', folder_name)
    if title_match:
        title = title_match.group(1).strip()
        metadata['title'] = title
        # Add title as a tag
        metadata['tags'].append(title)

    # Add the artist name as a tag too
    if metadata['artists']:
        metadata['tags'].extend(metadata['artists'])

    # Add any text in square brackets as tags (except ID and special tags)
    all_matches = re.findall(r'\[([^\[\]]+?)\]', folder_name)
    for tag in all_matches:
        tag = tag.strip()
        # Skip ID and certain special tags
        if (not tag.isdigit() and  # not an ID
            not tag.startswith('C') and  # not an event
            tag not in ['Chinese', 'English', 'Japanese']):  # not a language
            metadata['tags'].append(tag)
    
    return metadata

def normalize_path(path):
    """Normalize a path for consistent comparison."""
    from urllib.parse import unquote
    # Normalize slashes and handle URL encoding
    path = unquote(path.replace('\\', '/'))
    # Remove any trailing slashes
    path = path.rstrip('/')
    return path

def make_url_safe(text):
    """Make text URL-safe by properly encoding it."""
    from urllib.parse import quote
    return quote(text, safe='')

GALLERY_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'doujins', 'gallery')

# Define constants
GALLERY_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'doujins', 'gallery')

# Global constants
GALLERY_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'doujins', 'gallery')

def natural_key(string):
    """Helper function for natural sorting"""
    return [int(s) if s.isdigit() else s.lower() for s in re.split(r'(\d+)', str(string))]

@app.route('/doujins')
def doujin_gallery():
    """Display the doujin gallery page with optional search functionality"""
    doujins = []
    search_query = request.args.get('search', '').lower()
    search_type = request.args.get('type', 'title')  # title, artist, tag, character, etc.
    show_favorites = search_type == 'favorites'
    favorites_set = load_favorites()
    user_id = session.get('user_id', 'default_user')

    try:
        favorite_ids = favorites_set
        if os.path.exists(GALLERY_FOLDER):
            # Use the new multithreaded scanner
            folder_infos = scan_doujin_gallery_multithreaded(GALLERY_FOLDER, max_workers=10)
        else:
            folder_infos = []
            os.makedirs(GALLERY_FOLDER, exist_ok=True)

        for folder_info in folder_infos:
            folder = folder_info['folder']
            folder_path = folder_info['path']
            if not os.path.isdir(folder_path):
                continue

            doujin_info = get_doujin_info(folder, favorite_ids)
            doujin_info['is_favorite'] = doujin_info.get('id') in favorites_set
            if not doujin_info:
                continue

            # Only show folders with images
            if folder_info.get('image_count', 0) == 0:
                continue

            # Only show favorites if filter is active
            if show_favorites and not doujin_info.get('is_favorite', False):
                continue

            if 'title' not in doujin_info:
                doujin_info['title'] = folder

            # If search type is favorites, ignore search_query
            if not show_favorites and search_query:
                if search_type == 'title' and search_query not in doujin_info['title'].lower():
                    continue
                elif search_type == 'artist' and not any(search_query in artist.lower() for artist in doujin_info.get('artists', [])):
                    continue
                elif search_type == 'tag' and not any(search_query in tag.lower() for tag in doujin_info.get('tag', [])):
                    continue
                elif search_type == 'character' and not any(search_query in character.lower() for character in doujin_info.get('character', [])):
                    continue
                elif search_type == 'parody' and not any(search_query in parody.lower() for parody in doujin_info.get('parody', [])):
                    continue
                elif search_type == 'language' and not any(search_query in language.lower() for language in doujin_info.get('language', [])):
                    continue
                elif search_type == 'category' and not any(search_query in category.lower() for category in doujin_info.get('category', [])):
                    continue

            doujin_info['folder'] = folder
            # Add cover and files for template compatibility
            doujin_info['cover'] = folder_info.get('cover')
            # List all image files for this doujin (for cover selection in template)
            try:
                files = [f for f in os.listdir(folder_path) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
                files.sort(key=natural_key)
            except Exception:
                files = []
            doujin_info['files'] = files
            doujins.append(doujin_info)

    except Exception as e:
        print(f"Error loading gallery: {e}")

    doujins.sort(key=lambda x: natural_key(x.get('title', '')))

    return render_template('doujin_viewer.html', 
                         doujins=doujins,
                         favorites=favorites_set,
                         search_query=search_query,
                         search_type=search_type,
                         show_favorites=show_favorites,
                         languages=['english', 'japanese', 'chinese'])


@app.route('/doujins/upload', methods=['POST'])
def upload_doujin():
    """Handle doujin archive upload"""
    if 'archive' not in request.files:
        flash('No file uploaded', 'error')
        return redirect(url_for('doujin_gallery'))
    
    archive_file = request.files['archive']
    if not archive_file or not allowed_file(archive_file.filename):
        flash('Invalid file type. Only ZIP and CBZ files are allowed.', 'error')
        return redirect(url_for('doujin_gallery'))
    
    # Check file size
    archive_file.seek(0, os.SEEK_END)
    size = archive_file.tell()
    if size > MAX_UPLOAD_SIZE:
        flash('File too large. Maximum size is 100MB.', 'error')
        return redirect(url_for('doujin_gallery'))
    archive_file.seek(0)
    
    title = request.form.get('title', 'Untitled')
    # Get and clean tags from form
    tags = request.form.get('tags', '').strip()
    if not tags:
        # If no tags provided, try to extract from title
        title_words = clean_tags(title)
        tags = title_words
    else:
        tags = clean_tags(tags)
    
    try:
        # Generate a folder name in the standard format
        folder_id = hashlib.md5(f"{title}{time.time()}".encode()).hexdigest()[:6]
        folder_name = f"[{folder_id}][unknown]"
        
        # If we have more metadata, add it to the folder name
        artists = request.form.get('artists', '').strip()
        if artists:
            folder_name += f"[{artists}]"
        
        # Add the title
        folder_name += f"[{title}]"
        
        # Add language if specified
        language = request.form.get('language', 'English').strip()
        if language:
            folder_name += f" [{language}]"
        
        # Create the folder with metadata-rich name
        folder_path = os.path.join(GALLERY_FOLDER, folder_name)
        os.makedirs(folder_path, exist_ok=True)
        
        # Save and process archive
        archive_path = os.path.join(folder_path, 'archive.zip')
        archive_file.save(archive_path)
        
        images = []
        with zipfile.ZipFile(archive_path, 'r') as zf:
            # Get all image files and sort them naturally (so 1.jpg comes before 10.jpg)
            files = [f for f in zf.namelist() 
                    if not f.startswith('__MACOSX') and 
                    f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif'))]
            
            # Natural sort for filenames (so 1.jpg comes before 10.jpg)
            def natural_key(string):
                return [int(s) if s.isdigit() else s.lower() for s in re.split(r'(\d+)', string)]
           
            files.sort(key=natural_key)
            
            for filename in files:
                try:
                    with zf.open(filename) as image_file:
                        image_data = image_file.read()
                        
                        if not allowed_image_type(image_data):
                            continue
                            
                        # Process and save image
                        processed_image = process_image(image_data)
                        if processed_image:
                            # Keep original filename but ensure it ends in .jpg
                            base_name = os.path.splitext(os.path.basename(filename))[0]
                            image_path = os.path.join(folder_path, f"{base_name}.jpg")
                            with open(image_path, 'wb') as f:
                                f.write(processed_image)
                            images.append(f"{base_name}.jpg")
                            
                            # No need to create thumbnail, we'll use 01.jpg directly
                except Exception as e:
                    app.logger.error(f"Error processing {filename}: {e}")
                    continue
        
               
        # Remove the original archive
        os.remove(archive_path)
        
        if not images:
            shutil.rmtree(folder_path)
            flash('No valid images found in the archive.', 'error')
            return redirect(url_for('doujin_gallery'))
        
        # Log tag processing
        app.logger.info(f"Processing tags: {tags}")
        
        # Save metadata in standardized format
        metadata = {
            'title': title,
            'Pages': len(images),
            'upload_date': datetime.now().isoformat(),
            'files': images,  # Keep this for internal use
            'tag': tags,
            'parody': ['Unknown'],  # Match the format from your example
            'character': ['Unknown'],
            'artist': [],
            'group': ['Unknown'],
            'language': ['english'],  # Default to English
            'category': ['doujinshi'],
            'favorite_counts': 0,
            'URL': ''  # Optional external URL
        }
        with open(os.path.join(folder_path, 'metadata.json'), 'w') as f:
            json.dump(metadata, f, indent=4)

        flash('Upload successful!', 'success')
    except Exception as e:
        app.logger.error(f"Upload error: {e}")
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path)
        flash('Error processing upload.', 'error')
    
    return redirect(url_for('doujin_gallery'))

@app.route('/doujins/<path:doujin_id>')
def view_doujin(doujin_id):
    """View a specific doujin"""
    try:
        # URL decode the doujin_id and handle special characters
        from urllib.parse import unquote
        doujin_id = unquote(doujin_id)
        
        # Clean and normalize the paths
        gallery_root = os.path.abspath(GALLERY_FOLDER)
        requested_path = os.path.normpath(os.path.join(gallery_root, doujin_id))
        
        # Security check: make sure the requested path is within gallery folder
        if not os.path.commonpath([gallery_root]) == os.path.commonpath([gallery_root, requested_path]):
            app.logger.warning(f"Attempted access outside gallery folder: {requested_path}")
            flash('Access denied', 'error')
            return redirect(url_for('doujin_gallery'))
        
        # If direct path doesn't exist, try to find a matching folder
        if not os.path.exists(requested_path):
            # List all folders and find an exact match (case-sensitive)
            all_folders = os.listdir(gallery_root)
            matching_folder = None
            for folder in all_folders:
                if folder == doujin_id:
                    matching_folder = folder
                    break
            
            if matching_folder:
                requested_path = os.path.join(gallery_root, matching_folder)
                doujin_id = matching_folder  # Update doujin_id to match actual folder name
            else:
                flash('Doujin not found', 'error')
                return redirect(url_for('doujin_gallery'))
        
        if not os.path.isdir(requested_path):
            flash('Invalid doujin path', 'error')
            return redirect(url_for('doujin_gallery'))
            
        # Try to load metadata.json first, then fall back to info.json
        info = {}
        metadata_path = os.path.join(requested_path, 'metadata.json')
        info_path = os.path.join(requested_path, 'info.json')
        
        try:
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    info = json.load(f)
                    print("Successfully loaded metadata.json")
            elif os.path.exists(info_path):
                with open(info_path, 'r', encoding='utf-8') as f:
                    info = json.load(f)
                    print("Successfully loaded info.json")
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            app.logger.warning(f"Error reading metadata: {e}")
        
        # Get all image files and sort them naturally
        def natural_key(string):
            return [int(s) if s.isdigit() else s.lower() for s in re.split(r'(\d+)', string)]
            
        image_files = [f for f in os.listdir(requested_path) 
                      if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif'))]
        image_files.sort(key=natural_key)
        
        # Construct image paths relative to the doujin folder
        images = [f"{doujin_id}/{img}" for img in image_files]
        
        # Parse folder name for additional metadata if needed
        folder_metadata = parse_doujin_folder_name(doujin_id)
        
        # Combine metadata
        title = info.get('title', folder_metadata.get('title', 'Untitled'))
        
        # If we have metadata.json or info.json data, use only that
        if info:
            # Get all tags from metadata
            tags = []
            
            # Add main tags
            if 'tag' in info:
                tags.extend(info['tag'])
            
            # Add character tags if they aren't "Unknown"
            if 'character' in info and info['character'] != ["Unknown"]:
                tags.extend(info['character'])
            
            # Add parody tags if they aren't "Unknown"
            if 'parody' in info and info['parody'] != ["Unknown"]:
                tags.extend(info['parody'])
            
            # Add language tags
            if 'language' in info:
                tags.extend(info['language'])
            
            # Add category tags
            if 'category' in info:
                tags.extend(info['category'])
        else:
            # Only if we have no metadata file, fall back to folder name parsing
            tags = folder_metadata.get('tags', [])
        
        # Convert to lowercase and remove duplicates while preserving order
        seen = set()
        cleaned_tags = []
        for tag in tags:
            tag = tag.lower().strip()
            if tag and tag not in seen:
                seen.add(tag)
                cleaned_tags.append(tag)
        tags = cleaned_tags
        
        artists = info.get('artists', folder_metadata.get('artists', []))
        languages = info.get('languages', folder_metadata.get('languages', []))
        categories = info.get('categories', folder_metadata.get('categories', []))
        
        # Clean up lists - ensure they're all lists and remove duplicates while preserving order
        def clean_list(items):
            if isinstance(items, str):
                items = [items]
            seen = set()
            return [x for x in items if not (x in seen or seen.add(x))]
        
        tags = clean_list(tags)
        artists = clean_list(artists)
        languages = clean_list(languages)
        categories = clean_list(categories)
        
        return render_template('view_doujin.html', 
                             title=title,
                             images=images,
                             tags=tags,
                             artists=artists,
                             languages=languages,
                             categories=categories,
                             folder=doujin_id)
    except Exception as e:
        app.logger.error(f"Error viewing doujin: {e}")
        flash('An error occurred', 'error')
        return redirect(url_for('doujin_gallery'))
    
    # Load doujin info
    info_path = os.path.join(requested_path, 'info.json')
    try:
        with open(info_path, 'r', encoding='utf-8') as f:
            info = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        app.logger.warning(f"Error reading info.json: {e}")
        # Create basic info from folder name
        folder_name = os.path.basename(requested_path)
        folder_metadata = parse_doujin_folder_name(folder_name)
        
        # Get all image files
        def natural_key(string):
            return [int(s) if s.isdigit() else s.lower() for s in re.split(r'(\d+)', string)]
        
        image_files = [f for f in os.listdir(requested_path) 
                     if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif'))]
        image_files.sort(key=natural_key)
        
        info = {
            'title': folder_metadata.get('title', 'Untitled'),
            'pages': len(image_files),
            'files': image_files,
            'id': folder_name,
            'url_safe_id': folder_name
        }
        
        try:
            with open(os.path.join(folder_path, 'info.json'), 'r') as f:
                info.update(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            pass  # Use default info if no info.json exists
            
        # Generate image paths
        images = [f"{doujin_id}/{file}" for file in info['files']]
        
        # Return the template with all metadata
        return render_template('view_doujin.html', 
                         title=info['title'],
                         images=images,
                         parody=info.get('parody', []),
                         character=info.get('character', []),
                         tags=info.get('tag', []),  # Use tag field for consistency
                         artist=info.get('artist', []),
                         group=info.get('group', []),
                         language=info.get('language', ['english']),
                         category=info.get('category', ['doujinshi']),
                         favorite_counts=info.get('favorite_counts', 0),
                         doujin_id=doujin_id)
    except Exception as e:
        app.logger.error(f"Error viewing doujin: {e}")
        flash('An error occurred', 'error')
        return redirect(url_for('doujin_gallery'))

@app.route('/static/doujins/gallery/<path:folder>/<filename>')
def serve_doujin_file(folder, filename):
    """Custom handler for serving doujin files with long/complex paths"""
    try:
        # URL decode and normalize paths
        folder = unquote(folder)
        filename = unquote(filename)
        
        # Clean and normalize the paths
        gallery_root = os.path.abspath(GALLERY_FOLDER)
        requested_path = os.path.abspath(os.path.join(gallery_root, folder, filename))
        gallery_root = os.path.abspath(gallery_root)
        
        # Security check: make sure the file is within the gallery folder
        if not os.path.commonpath([gallery_root]) == os.path.commonpath([gallery_root, requested_path]):
            app.logger.warning(f"Attempted access outside gallery folder: {requested_path}")
            return "Access denied", 403
            
        # If path exists directly, serve it
        if os.path.isfile(requested_path):
            return send_file(requested_path, conditional=True)
            
        # Try to find the folder first
        gallery_folders = os.listdir(gallery_root)
        matching_folder = None
        for f in gallery_folders:
            if f == folder:
                matching_folder = f
                break
        
        if matching_folder:
            folder_path = os.path.join(gallery_root, matching_folder)
            # Now try to find the file in the folder
            if os.path.isdir(folder_path):
                # Try exact match first
                exact_path = os.path.join(folder_path, filename)
                if os.path.isfile(exact_path):
                    return send_file(exact_path, conditional=True)
                
                # Try case-insensitive match
                for f in os.listdir(folder_path):
                    if f.lower() == filename.lower():
                        return send_file(os.path.join(folder_path, f), conditional=True)
        
        app.logger.warning(f"File not found: {requested_path}")
        return "File not found", 404
    except Exception as e:
        app.logger.error(f"Error serving file {folder}/{filename}: {e}")
        return "Error serving file", 500

# Initialize doujin favorite manager
from database import DoujinFavoriteManager
favorite_manager = DoujinFavoriteManager(db_manager)

@app.route('/api/toggle-favorite', methods=['POST'])
def toggle_favorite():
    """Toggle favorite status for a doujin"""
    try:
        data = request.get_json()
        if not data or 'doujin_id' not in data:
            return jsonify({'success': False, 'error': 'Missing doujin_id'}), 400

        doujin_id = data['doujin_id']
        # Ensure the doujin_id is URL encoded
        encoded_id = make_url_safe(doujin_id)
        # For now, using a static user_id since we don't have user authentication
        user_id = session.get('user_id', 'default_user')
        
        # Toggle favorite status with encoded ID
        is_favorite = favorite_manager.toggle_favorite(encoded_id, user_id)
        
        return jsonify({
            'success': True,
            'is_favorite': is_favorite
        })
    except Exception as e:
        print(f"Error toggling favorite: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/favorite-ids', methods=['GET'])
@monitor_performance("get_favorite_ids")
def get_favorite_ids():
    """Get just the IDs of all favorite doujins for the current user."""
    try:
        db = getattr(g, 'db', None)
        if not db:
            return jsonify({'success': False, 'error': 'Database connection error'}), 500

        # Get all favorites from the database using the current user ID
        user_id = session.get('user_id', 'default_user')
        favorite_ids = favorite_manager.get_favorites(user_id)
        
        # Return the list of favorite doujin IDs
        return jsonify({
            'success': True,
            'favorites': favorite_ids
        })

    except Exception as e:
        print(f"Error getting favorites: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/favorites', methods=['GET'])
def get_favorites():
    """Get all favorite doujins for the current user"""
    try:
        user_id = session.get('user_id', 'default_user')
        favorite_ids = favorite_manager.get_favorites(user_id)
        
        # Get doujin info for all favorites
        favorites = []
        for folder_id in favorite_ids:
            try:
                doujin = get_doujin_info(folder_id)
                if doujin:
                    favorites.append(doujin)
            except Exception as e:
                print(f"Error getting doujin info for {folder_id}: {str(e)}")
        
        return jsonify({
            'success': True,
            'favorites': favorites
        })
    except Exception as e:
        print(f"Error getting favorites: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def get_doujin_info(folder_id, favorite_ids=None, include_favorite=True):
    """Get doujin information with optional favorite status"""
    try:
        folder_path = os.path.join(GALLERY_FOLDER, folder_id)
        if not os.path.isdir(folder_path):
            return None
            
        # Initialize base info
        info = {
            'title': folder_id,
            'id': folder_id,
            'url_safe_id': folder_id,
            'languages': ['Japanese'],
            'artists': [],
            'tag': []
        }
        
        # Try to load info from json files
        for metadata_file in ['metadata.json', 'info.json']:
            metadata_path = os.path.join(folder_path, metadata_file)
            try:
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    loaded_info = json.load(f)
                    info.update(loaded_info)
                    break
            except Exception:
                continue
                
        # Helper function to ensure lists
        def ensure_list(value):
            if isinstance(value, str):
                return [value]
            return value if isinstance(value, list) else []
        
        # Standardize fields
        info['languages'] = ensure_list(info.get('language', info.get('languages', ['Japanese'])))
        info['artists'] = ensure_list(info.get('artist', info.get('artists', [])))
        info['tag'] = ensure_list(info.get('tag', info.get('tags', [])))
        info['title'] = info.get('title', folder_id)
        
        # Add favorite status based on context
        if favorite_ids is not None:
            info['is_favorite'] = make_url_safe(folder_id) in favorite_ids
        elif include_favorite:
            user_id = session.get('user_id', 'default_user')
            encoded_id = make_url_safe(folder_id)
            info['is_favorite'] = favorite_manager.is_favorite(encoded_id, user_id)
        
        # Count images in folder
        image_files = [f for f in os.listdir(folder_path)
                      if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif'))]
        info['num_pages'] = len(image_files)
        info['files'] = sorted(image_files)
        
        return info
    except Exception as e:
        print(f"Error getting doujin info for {folder_id}: {e}")
        return None

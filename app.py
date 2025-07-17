from flask import Flask, render_template, jsonify, request, redirect, url_for, session
import json
import os
import concurrent.futures
import threading
import time
import random
import glob
import hashlib
from datetime import datetime, timedelta
from flask import send_file
from main import MyAnimeListOAuth, load_saved_tokens

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this to a random secret key

# Global OAuth instance and cache
oauth_instance = None
dashboard_cache = {
    'data': None,
    'timestamp': 0,
    'loading': False
}
cache_duration = 300  # 5 minutes

def fetch_user_data(oauth):
    """Fetch user data."""
    try:
        user_response = oauth.make_authenticated_request("users/@me")
        return user_response.json() if user_response.status_code == 200 else {}
    except Exception as e:
        print(f"Error fetching user data: {e}")
        return {}

def fetch_anime_statistics(oauth):
    """Fetch anime statistics."""
    try:
        return oauth.get_anime_statistics()
    except Exception as e:
        print(f"Error fetching statistics: {e}")
        return {}

def fetch_recent_anime(oauth):
    """Fetch recently updated anime."""
    try:
        # Get recent watching and completed anime
        watching = oauth.get_user_anime_list(status='watching', limit=5)
        completed = oauth.get_user_anime_list(status='completed', limit=5, sort='list_updated_at')
        
        return {
            'recent_watching': watching.get('data', [])[:5],
            'recent_completed': completed.get('data', [])[:5]
        }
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
    """Get dashboard data with caching and threading."""
    global dashboard_cache
    
    current_time = time.time()
    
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
    """Fetch detailed information for a single anime."""
    try:
        anime_id = anime_data['node']['id']
        detail_response = oauth.make_authenticated_request(f"anime/{anime_id}", params={
            "fields": "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source,genres,studios,synopsis"
        })
        
        if detail_response.status_code == 200:
            detailed_anime = detail_response.json()
            return {'node': detailed_anime}
        else:
            return anime_data
    except Exception as e:
        print(f"Error getting details for anime {anime_data.get('node', {}).get('id')}: {e}")
        return anime_data

def enhance_search_results_threaded(oauth, basic_results, max_workers=5):
    """Enhance search results with detailed information using multithreading."""
    if not basic_results:
        return []
    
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
        CLIENT_ID = "REDACTED_MAL_CLIENT_ID"
        CLIENT_SECRET = "REDACTED_MAL_CLIENT_SECRET"
        
        oauth_instance = MyAnimeListOAuth(client_id=CLIENT_ID, client_secret=CLIENT_SECRET)
        
        # Try to load saved tokens
        saved_tokens = load_saved_tokens()
        if saved_tokens:
            oauth_instance.access_token = saved_tokens.get('access_token')
            oauth_instance.refresh_token = saved_tokens.get('refresh_token')
    
    return oauth_instance

def is_authenticated():
    """Check if user is authenticated."""
    try:
        oauth = get_oauth_instance()
        if not oauth.access_token:
            return False
        
        response = oauth.make_authenticated_request("users/@me")
        return response.status_code == 200
    except:
        return False

@app.route('/')
def index():
    """Main dashboard page with multithreaded data loading."""
    if not is_authenticated():
        return redirect(url_for('login'))
    
    try:
        oauth = get_oauth_instance()
        
        # Get dashboard data using multithreading
        dashboard_data = get_dashboard_data(oauth)
        
        return render_template('dashboard.html', 
                             user=dashboard_data.get('user', {}),
                             stats=dashboard_data.get('stats', {}),
                             recent=dashboard_data.get('recent', {}),
                             loading=dashboard_data.get('loading', False))
    except Exception as e:
        return render_template('error.html', error=str(e))

@app.route('/api/dashboard')
def api_dashboard():
    """API endpoint for dashboard data refresh."""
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
    """Start OAuth authentication process."""
    try:
        oauth = get_oauth_instance()
        token_data = oauth.authenticate()
        
        # Save tokens
        tokens = {
            'access_token': oauth.access_token,
            'refresh_token': oauth.refresh_token,
            'token_data': token_data
        }
        
        with open('mal_tokens.json', 'w') as f:
            json.dump(tokens, f, indent=2)
        
        return redirect(url_for('index'))
    except Exception as e:
        return render_template('error.html', error=f"Authentication failed: {str(e)}")

@app.route('/anime/<status>')
def anime_list(status):
    """Show anime list by status."""
    if not is_authenticated():
        return redirect(url_for('login'))
    
    try:
        oauth = get_oauth_instance()
        # Use the new pagination method to get ALL entries
        anime_list = oauth.get_all_user_anime_list(status=status)
        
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
def search():
    """Search anime."""
    if not is_authenticated():
        return redirect(url_for('login'))
    
    query = request.args.get('q', '')
    results = []
    
    if query:
        try:
            oauth = get_oauth_instance()
            # First get basic search results
            response = oauth.make_authenticated_request("anime", params={
                "q": query, 
                "limit": 20,
                "fields": "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source,genres,studios"
            })
            
            if response.status_code == 200:
                search_data = response.json()
                basic_results = search_data.get('data', [])
                
                # Enhance results with detailed information using multithreading
                results = enhance_search_results_threaded(oauth, basic_results, max_workers=8)
                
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
    """Add anime to user's list."""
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
            return jsonify({'success': True, 'status': status})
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
    """Remove anime from user's list."""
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
            return jsonify({'success': True})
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
    
    # Remove saved tokens
    if os.path.exists('mal_tokens.json'):
        os.remove('mal_tokens.json')
    
    return redirect(url_for('login'))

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

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

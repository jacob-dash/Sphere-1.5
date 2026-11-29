"""
MyAnimeList OAuth 2.0 Authentication with PKCE
This script implements the OAuth 2.0 flow for MyAnimeList API access.
"""

import secrets
import string
import urllib.parse
import webbrowser
import http.server
import socketserver
import threading
import time
from urllib.parse import urlparse, parse_qs
import requests
import json

class MyAnimeListOAuth:
    def __init__(self, client_id, client_secret=None, redirect_uri="http://localhost:8080/callback"):
        """
        Initialize the OAuth handler.
        
        Args:
            client_id (str): Your MyAnimeList API client ID
            client_secret (str, optional): Client secret (not needed for PKCE but some apps require it)
            redirect_uri (str): Redirect URI (must EXACTLY match registered URI)
        """
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.code_verifier = None
        self.code_challenge = None
        self.authorization_code = None
        self.access_token = None
        self.refresh_token = None
        
        # OAuth endpoints
        self.auth_url = "https://myanimelist.net/v1/oauth2/authorize"
        self.token_url = "https://myanimelist.net/v1/oauth2/token"
        
    def generate_code_verifier_and_challenge(self):
        """
        Generate PKCE code verifier and challenge.
        Currently only 'plain' method is supported by MyAnimeList.
        """
        # Generate a random code verifier (43-128 characters)
        code_verifier = ''.join(secrets.choice(
            string.ascii_letters + string.digits + '-._~'
        ) for _ in range(128))
        
        # For 'plain' method, code_challenge = code_verifier
        code_challenge = code_verifier
        
        self.code_verifier = code_verifier
        self.code_challenge = code_challenge
        
        print(f"Generated code verifier: {code_verifier[:20]}...")
        print(f"Generated code challenge: {code_challenge[:20]}...")
        
        return code_verifier, code_challenge
    
    def build_authorization_url(self, state=None):
        """
        Build the authorization URL for Step 2.
        
        Args:
            state (str, optional): OAuth 2.0 state parameter for security
            
        Returns:
            str: Complete authorization URL
        """
        if not self.code_challenge:
            self.generate_code_verifier_and_challenge()
        
        if not state:
            state = secrets.token_urlsafe(32)
        
        params = {
            'response_type': 'code',
            'client_id': self.client_id,
            'redirect_uri': self.redirect_uri,
            'code_challenge': self.code_challenge,
            'code_challenge_method': 'plain',
            'state': state
        }
        
        auth_url = f"{self.auth_url}?{urllib.parse.urlencode(params)}"
        return auth_url, state
    
    def start_local_server(self, port=8080):
        """
        Start a local server to capture the authorization code.
        
        Args:
            port (int): Port number for the local server
        """
        oauth_instance = self
        
        class AuthHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                # Parse the query parameters
                parsed_url = urlparse(self.path)
                query_params = parse_qs(parsed_url.query)
                
                print(f"Received callback: {self.path}")
                
                if 'code' in query_params:
                    oauth_instance.authorization_code = query_params['code'][0]
                    
                    # Send success response
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    success_html = '''
                    <html>
                        <head><title>MyAnimeList Authentication</title></head>
                        <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                            <h1 style="color: green;">Authorization Successful!</h1>
                            <p>You have successfully authenticated with MyAnimeList.</p>
                            <p>You can now close this window and return to the application.</p>
                            <script>
                                setTimeout(function() {
                                    window.close();
                                }, 3000);
                            </script>
                        </body>
                    </html>
                    '''
                    self.wfile.write(success_html.encode('utf-8'))
                    
                    print(f"Authorization Successful! Code: {oauth_instance.authorization_code[:20]}...")
                    
                elif 'error' in query_params:
                    error = query_params['error'][0]
                    error_description = query_params.get('error_description', [''])[0]
                    
                    self.send_response(400)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    error_html = f'''
                    <html>
                        <head><title>MyAnimeList Authentication Error</title></head>
                        <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                            <h1 style="color: red;">Authorization Failed!</h1>
                            <p><strong>Error:</strong> {error}</p>
                            <p><strong>Description:</strong> {error_description}</p>
                            <p>Please try again or check your application configuration.</p>
                        </body>
                    </html>
                    '''
                    self.wfile.write(error_html.encode('utf-8'))
                    
                    print(f"Authorization error: {error} - {error_description}")
                else:
                    # Handle callback without code or error
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    waiting_html = '''
                    <html>
                        <head><title>MyAnimeList Authentication</title></head>
                        <body style="font-family: Arial, sans-serif; text-align: center; padding: 50px;">
                            <h1>Waiting for Authentication...</h1>
                            <p>Please complete the authentication process in the MyAnimeList window.</p>
                        </body>
                    </html>
                    '''
                    self.wfile.write(waiting_html.encode('utf-8'))
            
            def log_message(self, format, *args):
                # Suppress server logs
                pass
        
        with socketserver.TCPServer(("", port), AuthHandler) as httpd:
            print(f"Local server started on http://localhost:{port}/callback")
            print("IMPORTANT: Make sure this URL is registered as a redirect URI in your MyAnimeList app settings!")
            httpd.timeout = 60  # 60 second timeout
            httpd.handle_request()  # Handle one request then close
    
    def exchange_code_for_tokens(self):
        """
        Exchange the authorization code for access and refresh tokens.
        
        Returns:
            dict: Token response containing access_token, refresh_token, etc.
        """
        if not self.authorization_code:
            raise ValueError("No authorization code available")
        
        data = {
            'client_id': self.client_id,
            'code': self.authorization_code,
            'code_verifier': self.code_verifier,
            'grant_type': 'authorization_code',
            'redirect_uri': self.redirect_uri
        }
        
        # Add client secret if provided (some apps might require it)
        if self.client_secret:
            data['client_secret'] = self.client_secret
        
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        
        print("Exchanging authorization code for tokens...")
        print(f"Token URL: {self.token_url}")
        print(f"Client ID: {self.client_id}")
        print(f"Redirect URI: {self.redirect_uri}")
        
        try:
            response = requests.post(self.token_url, data=data, headers=headers)
            
            print(f"Token exchange response status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"Error response: {response.text}")
                response.raise_for_status()
            
            token_data = response.json()
            
            self.access_token = token_data.get('access_token')
            self.refresh_token = token_data.get('refresh_token')
            
            print("Tokens obtained successfully!")
            print(f"Access token: {self.access_token[:20] if self.access_token else 'None'}...")
            print(f"Refresh token: {self.refresh_token[:20] if self.refresh_token else 'None'}...")
            
            return token_data
            
        except requests.exceptions.RequestException as e:
            print(f"Error exchanging code for tokens: {e}")
            if hasattr(e, 'response') and e.response:
                print(f"Response status: {e.response.status_code}")
                print(f"Response text: {e.response.text}")
            raise
    
    def authenticate(self):
        """
        Complete OAuth 2.0 authentication flow.
        
        Returns:
            dict: Token response
        """
        print("Starting MyAnimeList OAuth 2.0 authentication...")
        
        # Step 1: Generate code verifier and challenge
        self.generate_code_verifier_and_challenge()
        
        # Step 2: Build authorization URL
        auth_url, state = self.build_authorization_url()
        
        print(f"\nOpening browser for authentication...")
        print(f"If the browser doesn't open automatically, visit: {auth_url}")
        
        # Start local server in a separate thread
        server_thread = threading.Thread(target=self.start_local_server)
        server_thread.daemon = True
        server_thread.start()
        
        # Open browser
        webbrowser.open(auth_url)
        
        # Wait for authorization code
        print("Waiting for authorization...")
        timeout = 120  # 2 minutes timeout
        start_time = time.time()
        
        while not self.authorization_code and (time.time() - start_time) < timeout:
            time.sleep(1)
        
        if not self.authorization_code:
            raise TimeoutError("Authentication timed out")
        
        # Step 3: Exchange code for tokens
        return self.exchange_code_for_tokens()
    
    def make_authenticated_request(self, endpoint, method="GET", **kwargs):
        """
        Make an authenticated request to MyAnimeList API.
        
        Args:
            endpoint (str): API endpoint (relative to base URL)
            method (str): HTTP method
            **kwargs: Additional arguments for requests
            
        Returns:
            requests.Response: API response
        """
        if not self.access_token:
            raise ValueError("No access token available. Please authenticate first.")
        
        headers = kwargs.get('headers', {})
        headers['Authorization'] = f'Bearer {self.access_token}'
        kwargs['headers'] = headers
        
        base_url = "https://api.myanimelist.net/v2"
        url = f"{base_url}/{endpoint.lstrip('/')}"
        
        return requests.request(method, url, **kwargs)
    
    def get_user_anime_list(self, status=None, limit=100, sort=None):
        """
        Get user's anime list with specific status.
        
        Args:
            status (str): Anime status - 'watching', 'completed', 'on_hold', 'dropped', 'plan_to_watch'
            limit (int): Number of entries to retrieve (max 1000)
            sort (str): Sort order - 'list_score', 'list_updated_at', 'anime_title', etc.
            
        Returns:
            dict: API response with anime list
        """
        params = {
            'fields': 'list_status,num_episodes,mean,genres,start_date,end_date,synopsis,main_picture',
            'limit': min(limit, 1000)
        }
        
        if status:
            params['status'] = status
            
        if sort:
            params['sort'] = sort
        
        response = self.make_authenticated_request("users/@me/animelist", params=params)
        response.raise_for_status()
        return response.json()
    
    def get_all_user_anime_list(self, status=None):
        """
        Get ALL user's anime list entries with pagination to overcome 1000 limit.
        
        Args:
            status (str): Anime status - 'watching', 'completed', 'on_hold', 'dropped', 'plan_to_watch'
            
        Returns:
            list: Complete list of all anime entries for the status
        """
        all_anime = []
        offset = 0
        limit = 1000
        
        print(f"Fetching all {status or 'anime'} entries...")
        
        while True:
            params = {
                'fields': 'list_status,num_episodes,mean,genres,start_date,end_date,synopsis,main_picture',
                'limit': limit,
                'offset': offset
            }
            
            if status:
                params['status'] = status
            
            try:
                response = self.make_authenticated_request("users/@me/animelist", params=params)
                response.raise_for_status()
                data = response.json()
                
                anime_batch = data.get('data', [])
                
                if not anime_batch:
                    # No more entries
                    break
                
                all_anime.extend(anime_batch)
                print(f"  Fetched {len(anime_batch)} entries (total: {len(all_anime)})")
                
                # Check if we got less than the limit, meaning we've reached the end
                if len(anime_batch) < limit:
                    break
                
                offset += limit
                
                # Add a small delay to be respectful to the API
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Error fetching batch at offset {offset}: {e}")
                break
        
        print(f"✓ Complete: Fetched {len(all_anime)} total {status or 'anime'} entries")
        return all_anime
    
    def get_anime_statistics(self):
        """
        Get comprehensive anime watching statistics.
        
        Returns:
            dict: Statistics breakdown by status
        """
        print("Fetching your anime statistics...")
        
        stats = {
            'watching': [],
            'completed': [],
            'on_hold': [],
            'dropped': [],
            'plan_to_watch': [],
            'totals': {
                'watching': 0,
                'completed': 0,
                'on_hold': 0,
                'dropped': 0,
                'plan_to_watch': 0,
                'total_episodes_watched': 0,
                'mean_score': 0
            }
        }
        
        statuses = ['watching', 'completed', 'on_hold', 'dropped', 'plan_to_watch']
        
        for status in statuses:
            try:
                # Use the new pagination method to get ALL entries
                anime_list = self.get_all_user_anime_list(status=status)
                stats[status] = anime_list
                stats['totals'][status] = len(anime_list)
                
                # Calculate episodes watched for this status
                for anime in anime_list:
                    list_status = anime.get('list_status', {})
                    episodes_watched = list_status.get('num_episodes_watched', 0)
                    stats['totals']['total_episodes_watched'] += episodes_watched
                
                print(f"✓ {status.replace('_', ' ').title()}: {len(anime_list)} anime")
                
            except Exception as e:
                print(f"✗ Error fetching {status}: {e}")
                stats[status] = []
        
        # Calculate and store total anime count
        total_anime = sum([
            stats['totals']['watching'],
            stats['totals']['completed'], 
            stats['totals']['on_hold'],
            stats['totals']['dropped'], 
            stats['totals']['plan_to_watch']
        ])
        stats['totals']['total'] = total_anime
        
        return stats
    
    def display_anime_list(self, anime_list, status_name, limit=10):
        """
        Display a formatted list of anime.
        
        Args:
            anime_list (list): List of anime from API
            status_name (str): Status name for display
            limit (int): Number of entries to show
        """
        if not anime_list:
            print(f"No anime in {status_name} list.")
            return
        
        print(f"\n📺 {status_name.upper()} ({len(anime_list)} total)")
        print("=" * 60)
        
        for i, anime in enumerate(anime_list[:limit]):
            node = anime.get('node', {})
            list_status = anime.get('list_status', {})
            
            title = node.get('title', 'Unknown Title')
            episodes_watched = list_status.get('num_episodes_watched', 0)
            total_episodes = node.get('num_episodes', 0)
            score = list_status.get('score', 0)
            mean_score = node.get('mean', 0)
            
            # Format episode progress
            if total_episodes > 0:
                episode_info = f"{episodes_watched}/{total_episodes}"
                progress = (episodes_watched / total_episodes) * 100
                progress_bar = "█" * int(progress / 10) + "░" * (10 - int(progress / 10))
                episode_display = f"{episode_info} [{progress_bar}] {progress:.1f}%"
            else:
                episode_display = f"{episodes_watched}/? episodes"
            
            # Format scores
            score_display = f"Your: {score}/10" if score > 0 else "Your: Not rated"
            mean_display = f"MAL: {mean_score:.1f}/10" if mean_score > 0 else "MAL: N/A"
            
            print(f"{i+1:2d}. {title}")
            print(f"    Episodes: {episode_display}")
            print(f"    Scores: {score_display} | {mean_display}")
            
            # Show update date if available
            updated_at = list_status.get('updated_at')
            if updated_at:
                print(f"    Last updated: {updated_at[:10]}")
            
            print()
        
        if len(anime_list) > limit:
            print(f"... and {len(anime_list) - limit} more entries")
    
    def show_anime_dashboard(self):
        """
        Display a comprehensive anime dashboard.
        """
        try:
            stats = self.get_anime_statistics()
            
            print("\n" + "=" * 80)
            print("🎌 YOUR MYANIMELIST DASHBOARD")
            print("=" * 80)
            
            # Summary statistics
            totals = stats['totals']
            print(f"📊 SUMMARY STATISTICS:")
            print(f"   Currently Watching: {totals['watching']:,}")
            print(f"   Completed: {totals['completed']:,}")
            print(f"   Plan to Watch: {totals['plan_to_watch']:,}")
            print(f"   On Hold: {totals['on_hold']:,}")
            print(f"   Dropped: {totals['dropped']:,}")
            print(f"   Total Episodes Watched: {totals['total_episodes_watched']:,}")
            
            total_anime = sum([totals['watching'], totals['completed'], totals['on_hold'], 
                             totals['dropped'], totals['plan_to_watch']])
            # Store the total back in the stats dictionary
            stats['totals']['total'] = total_anime
            print(f"   Total Anime Entries: {total_anime:,}")
            
            # Show detailed lists
            self.display_anime_list(stats['watching'], "Currently Watching", 5)
            self.display_anime_list(stats['completed'], "Recently Completed", 5)
            self.display_anime_list(stats['plan_to_watch'], "Plan to Watch", 5)
            
            if stats['on_hold']:
                self.display_anime_list(stats['on_hold'], "On Hold", 3)
            
            if stats['dropped']:
                self.display_anime_list(stats['dropped'], "Dropped", 3)
            
            return stats
            
        except Exception as e:
            print(f"Error loading anime dashboard: {e}")
            return None


def load_saved_tokens():
    """
    Load previously saved tokens from file.
    
    Returns:
        dict or None: Token data if found and valid
    """
    try:
        with open('mal_tokens.json', 'r') as f:
            tokens = json.load(f)
        
        # Check if tokens exist
        if tokens.get('access_token'):
            print("Found saved tokens!")
            return tokens
        else:
            print("No valid tokens found in saved file.")
            return None
            
    except FileNotFoundError:
        print("No saved tokens found.")
        return None
    except json.JSONDecodeError:
        print("Error reading saved tokens file.")
        return None
    except Exception as e:
        print(f"Error loading tokens: {e}")
        return None


def main():
    """
    Main function demonstrating the OAuth flow.
    """
    # Credentials come from the environment or .env (see .env.example)
    from config import Config
    CLIENT_ID = Config.MAL_CLIENT_ID
    CLIENT_SECRET = Config.MAL_CLIENT_SECRET or None  # Optional - only needed if your app requires it

    if not CLIENT_ID:
        print("Please set MAL_CLIENT_ID (and MAL_CLIENT_SECRET) in your environment or .env file")
        print("You can get one from: https://myanimelist.net/apiconfig")
        return
    
    # Try to load saved tokens first
    saved_tokens = load_saved_tokens()
    
    if saved_tokens:
        # Use saved tokens
        oauth = MyAnimeListOAuth(client_id=CLIENT_ID, client_secret=CLIENT_SECRET)
        oauth.access_token = saved_tokens.get('access_token')
        oauth.refresh_token = saved_tokens.get('refresh_token')
        
        print("Using saved authentication tokens...")
        
        # Test if tokens still work
        try:
            response = oauth.make_authenticated_request("users/@me")
            if response.status_code == 200:
                user_data = response.json()
                print(f"✓ Successfully authenticated as: {user_data.get('name', 'User')}")
                
                # Show anime dashboard directly
                anime_stats = oauth.show_anime_dashboard()
                
                if anime_stats:
                    # Interactive menu
                    while True:
                        print("\n" + "=" * 50)
                        print("MYANIMELIST DASHBOARD - OPTIONS:")
                        print("1. View all watching anime")
                        print("2. View all completed anime") 
                        print("3. View all plan to watch anime")
                        print("4. View on hold anime")
                        print("5. View dropped anime")
                        print("6. Search for anime")
                        print("7. Refresh dashboard")
                        print("8. Re-authenticate")
                        print("9. Exit")
                        
                        choice = input("\nEnter your choice (1-9): ").strip()
                        
                        if choice == '1':
                            oauth.display_anime_list(anime_stats['watching'], "Currently Watching", 100)
                        elif choice == '2':
                            oauth.display_anime_list(anime_stats['completed'], "Completed", 100)
                        elif choice == '3':
                            oauth.display_anime_list(anime_stats['plan_to_watch'], "Plan to Watch", 100)
                        elif choice == '4':
                            oauth.display_anime_list(anime_stats['on_hold'], "On Hold", 100)
                        elif choice == '5':
                            oauth.display_anime_list(anime_stats['dropped'], "Dropped", 100)
                        elif choice == '6':
                            search_term = input("Enter anime name to search: ").strip()
                            if search_term:
                                try:
                                    search_response = oauth.make_authenticated_request("anime", params={"q": search_term, "limit": 20})
                                    if search_response.status_code == 200:
                                        search_data = search_response.json()
                                        search_results = search_data.get('data', [])
                                        
                                        if search_results:
                                            print(f"\n🔍 SEARCH RESULTS for '{search_term}':")
                                            print("=" * 60)
                                            for i, anime in enumerate(search_results):
                                                node = anime.get('node', {})
                                                title = node.get('title', 'Unknown')
                                                mean_score = node.get('mean', 0)
                                                num_episodes = node.get('num_episodes', 0)
                                                genres = node.get('genres', [])
                                                genre_names = [g.get('name', '') for g in genres[:3]]
                                                
                                                print(f"{i+1:2d}. {title}")
                                                print(f"     Episodes: {num_episodes if num_episodes > 0 else 'Unknown'}")
                                                print(f"     MAL Score: {mean_score if mean_score > 0 else 'N/A'}/10")
                                                if genre_names:
                                                    print(f"     Genres: {', '.join(genre_names)}")
                                                print()
                                        else:
                                            print(f"No results found for '{search_term}'")
                                    else:
                                        print(f"Search failed: {search_response.status_code}")
                                except Exception as e:
                                    print(f"Search error: {e}")
                        elif choice == '7':
                            anime_stats = oauth.show_anime_dashboard()
                        elif choice == '8':
                            # Force re-authentication
                            break
                        elif choice == '9':
                            return
                        else:
                            print("Invalid choice. Please enter 1-9.")
                
                return
            else:
                print("✗ Saved tokens are no longer valid. Need to re-authenticate.")
        except Exception as e:
            print(f"✗ Error with saved tokens: {e}. Need to re-authenticate.")
    
    # If no saved tokens or they're invalid, do full authentication
    print("MyAnimeList OAuth 2.0 Setup Check")
    print("="*50)
    print(f"Client ID: {CLIENT_ID}")
    print(f"Expected Redirect URI: http://localhost:8080/callback")
    print("\nIMPORTANT: Make sure you have registered 'http://localhost:8080/callback' as a redirect URI in your MyAnimeList app settings!")
    print("Go to: https://myanimelist.net/apiconfig -> Edit your app -> Add redirect URI")
    print("="*50)
    
    input("\nPress Enter when you have confirmed the redirect URI is set up correctly...")
    
    # Initialize OAuth handler
    oauth = MyAnimeListOAuth(client_id=CLIENT_ID, client_secret=CLIENT_SECRET)
    
    try:
        # Perform authentication
        token_data = oauth.authenticate()
        
        print("\n" + "="*50)
        print("AUTHENTICATION SUCCESSFUL!")
        print("="*50)
        print(f"Access Token: {token_data.get('access_token', 'N/A')[:50]}...")
        print(f"Token Type: {token_data.get('token_type', 'N/A')}")
        print(f"Expires In: {token_data.get('expires_in', 'N/A')} seconds")
        print(f"Refresh Token: {token_data.get('refresh_token', 'N/A')[:50] if token_data.get('refresh_token') else 'N/A'}...")
        
        # Test the API and show dashboard
        print("\nTesting API access...")
        try:
            response = oauth.make_authenticated_request("users/@me")
            if response.status_code == 200:
                user_data = response.json()
                print(f"Hello, {user_data.get('name', 'User')}!")
                print(f"User ID: {user_data.get('id', 'N/A')}")
                
                # Show anime dashboard
                print("\nLoading your anime dashboard...")
                anime_stats = oauth.show_anime_dashboard()
                
            else:
                print(f"API test failed: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"API test error: {e}")
        
        # Save tokens to file for future use
        tokens = {
            'access_token': oauth.access_token,
            'refresh_token': oauth.refresh_token,
            'token_data': token_data
        }
        
        with open('mal_tokens.json', 'w') as f:
            json.dump(tokens, f, indent=2)
        print("\nTokens saved to 'mal_tokens.json'")
        
    except Exception as e:
        print(f"Authentication failed: {e}")
        print("\nTroubleshooting tips:")
        print("1. Make sure your redirect URI is EXACTLY: http://localhost:8080/callback")
        print("2. Check that your Client ID is correct")
        print("3. Ensure your MyAnimeList app is properly configured")
        print("4. Try running the script again")


if __name__ == "__main__":
    main()

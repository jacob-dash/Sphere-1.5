# MyAnimeList OAuth 2.0 Authentication & Dashboard

This project implements OAuth 2.0 authentication for the MyAnimeList API using PKCE (Proof Key for Code Exchange) and provides a comprehensive anime dashboard to view your watching progress.

## ✨ Features

### 🔐 **Authentication**
- OAuth 2.0 with PKCE implementation
- Secure token storage and reuse
- Automatic re-authentication when needed

### 📊 **Anime Dashboard**
- **Statistics Overview**: See totals for all your anime statuses
- **Currently Watching**: View progress with episode counts and progress bars
- **Completed Anime**: See your finished series with ratings
- **Plan to Watch**: Browse your watchlist
- **On Hold & Dropped**: Review paused or abandoned series
- **Episode Tracking**: See episodes watched vs total episodes
- **Score Comparison**: Your ratings vs MAL community ratings
- **Progress Bars**: Visual progress indicators for ongoing series

### 🔍 **Search & Browse**
- Search MyAnimeList database
- View anime details including episodes, scores, and genres
- Interactive menu system for easy navigation

## Setup

1. **Get your Client ID from MyAnimeList:**
   - Go to https://myanimelist.net/apiconfig
   - Create a new API client
   - Set App Redirect URL to: `http://localhost:8080/callback`
   - Copy your Client ID and Client Secret

2. **Add your credentials:**
   - Copy `.env.example` to `.env`
   - Fill in `MAL_CLIENT_ID` and `MAL_CLIENT_SECRET` (`.env` is gitignored - never commit it)

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### First Time Setup
```bash
python main.py
```

The script will:
1. Guide you through the setup verification
2. Open your browser for MyAnimeList authentication
3. Save tokens for future use
4. Display your anime dashboard

### Subsequent Runs
After initial setup, the script will:
1. Automatically load saved tokens
2. Verify they're still valid
3. Jump straight to your anime dashboard

## Dashboard Features

### 📈 **Statistics Summary**
```
📊 SUMMARY STATISTICS:
   Currently Watching: 15
   Completed: 127
   Plan to Watch: 89
   On Hold: 3
   Dropped: 5
   Total Episodes Watched: 2,847
   Total Anime Entries: 239
```

### 📺 **Detailed Lists with Progress**
```
📺 CURRENTLY WATCHING (15 total)
============================================================
 1. Attack on Titan: The Final Season
    Episodes: 16/28 [████████░░] 57.1%
    Scores: Your: 9/10 | MAL: 9.0/10
    Last updated: 2025-01-15

 2. Demon Slayer: Hashira Training Arc
    Episodes: 3/8 [███░░░░░░░] 37.5%
    Scores: Your: Not rated | MAL: 8.2/10
    Last updated: 2025-01-12
```

### 🎯 **Interactive Menu Options**
1. View all watching anime
2. View all completed anime
3. View all plan to watch anime
4. View on hold anime
5. View dropped anime
6. Search for anime
7. Refresh dashboard
8. Re-authenticate
9. Exit

### 🔍 **Anime Search**
```
🔍 SEARCH RESULTS for 'attack on titan':
============================================================
 1. Attack on Titan
     Episodes: 25
     MAL Score: 9.0/10
     Genres: Action, Drama, Fantasy

 2. Attack on Titan: The Final Season
     Episodes: 16
     MAL Score: 9.0/10
     Genres: Action, Drama, Fantasy
```

## OAuth 2.0 Flow

1. **Code Verifier & Challenge**: Generates a 128-character code verifier and uses it as the challenge (plain method)
2. **Authorization Request**: Redirects user to MyAnimeList for authentication
3. **Authorization Code**: Captures the code via local server callback
4. **Token Exchange**: Exchanges the code for access and refresh tokens
5. **Token Storage**: Saves tokens locally for future use

## File Structure

```
📁 Anime/
├── main.py              # Main OAuth & dashboard implementation
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── SETUP_GUIDE.md      # Detailed setup instructions
└── mal_tokens.json     # Saved authentication tokens (created after login)
```

## Security Notes

- The tokens are saved to `mal_tokens.json` - keep this file secure
- Access tokens expire (usually after 1 hour)
- Refresh tokens can be used to get new access tokens
- Never share your Client ID, Client Secret, or tokens publicly
- Uses PKCE to prevent authorization code interception attacks

## Troubleshooting

**"Invalid redirect URI" errors:**
- Ensure your redirect URI is exactly: `http://localhost:8080/callback`
- Check for typos, extra spaces, or wrong port numbers

**"Authentication keeps asking for login":**
- Make sure you're logged into MyAnimeList in your browser first
- Clear browser cookies for myanimelist.net if needed

**"Saved tokens no longer valid":**
- The script will automatically re-authenticate when tokens expire
- Choose option 8 from the menu to force re-authentication

## Example Usage Session

```bash
$ python main.py
Found saved tokens!
Using saved authentication tokens...
✓ Successfully authenticated as: YourUsername

🎌 YOUR MYANIMELIST DASHBOARD
================================================================================
📊 SUMMARY STATISTICS:
   Currently Watching: 5
   Completed: 42
   Plan to Watch: 23
   On Hold: 1
   Dropped: 2
   Total Episodes Watched: 1,247
   Total Anime Entries: 73

📺 CURRENTLY WATCHING (5 total)
============================================================
[Shows your currently watching anime with progress bars]

MYANIMELIST DASHBOARD - OPTIONS:
1. View all watching anime
2. View all completed anime
...
Enter your choice (1-9): 
```

## API Endpoints Used

- `GET /v2/users/@me` - User profile information
- `GET /v2/users/@me/animelist` - User's anime list by status
- `GET /v2/anime` - Search anime database

This tool makes it easy to track your anime watching progress and discover new series to watch!

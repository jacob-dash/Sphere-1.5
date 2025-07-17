# 🎌 MyAnimeList Web Dashboard

A beautiful web interface for viewing your MyAnimeList anime collection with OAuth 2.0 authentication and Flask.

![Dashboard Preview](https://img.shields.io/badge/Framework-Flask-blue) ![Authentication](https://img.shields.io/badge/Auth-OAuth%202.0-green) ![UI](https://img.shields.io/badge/UI-Bootstrap%205-purple)

## ✨ Features

### 🌐 **Web Interface**
- **Beautiful responsive design** with Bootstrap 5
- **Mobile-friendly** interface
- **Dark mode support** (system preference)
- **Smooth animations** and hover effects

### 📊 **Dashboard Overview**
- **Statistics cards** showing totals for all anime statuses
- **Progress tracking** with visual progress bars
- **Episode counts** and completion percentages
- **Score comparisons** (your ratings vs MAL community)

### 📱 **Interactive Features**
- **Browse by status**: Watching, Completed, Plan to Watch, On Hold, Dropped
- **Detailed anime cards** with cover images and information
- **Search functionality** to find new anime
- **Responsive navigation** with dropdown menus

### 🔐 **Authentication**
- **OAuth 2.0 with PKCE** for secure authentication
- **Token persistence** - login once, use repeatedly
- **Automatic re-authentication** when tokens expire

## 🚀 Quick Start

### 1. Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Update credentials in app.py (lines 12-13)
CLIENT_ID = "your_client_id_here"
CLIENT_SECRET = "your_client_secret_here"
```

### 2. Run Web Server
```bash
# Option 1: Simple startup script
python run_web.py

# Option 2: Direct Flask run
python app.py
```

### 3. Access Dashboard
- Open your browser to: **http://localhost:5000**
- Or use the automatic browser opening from `run_web.py`

## 📸 Interface Screenshots

### Dashboard Overview
```
🎌 YOUR MYANIMELIST DASHBOARD
================================================================================
📊 SUMMARY STATISTICS:
   [📺 15] Watching    [✅ 127] Completed    [⏰ 89] Plan to Watch
   [⏸️ 3] On Hold     [❌ 5] Dropped       [🎬 2,847] Episodes Watched
```

### Anime List View
- **Card-based layout** with cover images
- **Progress bars** for episode tracking
- **Score badges** (yours vs community)
- **Genre tags** and metadata

### Search Interface
- **Real-time search** of MyAnimeList database
- **Detailed results** with synopses and ratings
- **Filter-friendly** genre and episode information

## 🎨 Features Showcase

### 📊 **Statistics Dashboard**
```html
Currently Watching: 15     Completed: 127
Plan to Watch: 89         On Hold: 3
Dropped: 5               Episodes Watched: 2,847
```

### 📺 **Progress Tracking**
```
Attack on Titan: Final Season
Episodes: 16/28 [████████░░] 57.1%
Your Score: 9/10 | MAL: 9.0/10
Last updated: 2025-01-15
```

### 🔍 **Search Results**
```
Search Results for "attack on titan":
═══════════════════════════════════
1. Attack on Titan
   Episodes: 25 | MAL Score: 9.0/10
   Genres: Action, Drama, Fantasy
```

## 🛠 Technical Details

### **Backend (Flask)**
- **Flask web framework** with Jinja2 templates
- **OAuth 2.0 integration** with MyAnimeList API
- **Session management** and token persistence
- **RESTful API endpoints** for data access

### **Frontend (Bootstrap 5)**
- **Responsive grid system** for all screen sizes
- **FontAwesome icons** for visual appeal
- **Custom CSS animations** and transitions
- **Progressive enhancement** with JavaScript

### **File Structure**
```
📁 Anime/
├── 🐍 app.py              # Flask web application
├── 🐍 main.py             # OAuth implementation
├── 🐍 run_web.py          # Web server startup script
├── 📋 requirements.txt    # Python dependencies
├── 📁 templates/          # HTML templates
│   ├── 🎨 base.html       # Base template with navigation
│   ├── 📊 dashboard.html  # Main dashboard
│   ├── 📝 anime_list.html # Anime list viewer
│   ├── 🔍 search.html     # Search interface
│   ├── 🔑 login.html      # Authentication page
│   └── ❌ error.html      # Error handling
├── 📁 static/css/         # Stylesheets
│   └── 🎨 style.css       # Custom CSS
└── 🔑 mal_tokens.json     # Saved auth tokens
```

## 🌐 Web Routes

| Route | Purpose | Description |
|-------|---------|-------------|
| `/` | Dashboard | Main overview with statistics |
| `/anime/<status>` | Lists | View anime by status |
| `/search` | Search | Find anime in MAL database |
| `/login` | Auth | Authentication page |
| `/authenticate` | OAuth | OAuth callback handler |
| `/logout` | Logout | Clear tokens and logout |
| `/api/stats` | API | JSON statistics endpoint |

## 📱 Mobile Support

- **Responsive design** adapts to all screen sizes
- **Touch-friendly** buttons and navigation
- **Optimized images** for faster loading
- **Mobile-first** CSS approach

## 🔧 Configuration

### MyAnimeList App Setup
1. Go to https://myanimelist.net/apiconfig
2. Create new API client
3. Set redirect URI: `http://localhost:8080/callback`
4. Copy Client ID and Client Secret to `app.py`

### Flask Configuration
```python
# In app.py
CLIENT_ID = "your_client_id_here"
CLIENT_SECRET = "your_client_secret_here"
app.secret_key = "your-secret-key-here"  # Change this!
```

## 🚨 Security Notes

- **Change the Flask secret key** in production
- **Keep tokens secure** - don't commit `mal_tokens.json`
- **HTTPS recommended** for production deployment
- **OAuth 2.0 with PKCE** prevents code interception

## 🐛 Troubleshooting

### Common Issues

**"Not authenticated" errors:**
- Clear `mal_tokens.json` and re-authenticate
- Check if MyAnimeList API is accessible

**"Template not found" errors:**
- Ensure `templates/` directory exists
- Check file permissions

**Port 5000 already in use:**
```python
# Change port in app.py or run_web.py
app.run(port=8000)  # Use different port
```

## 🎯 Usage Examples

### View Your Currently Watching Anime
1. Navigate to **Dashboard** → **Anime Lists** → **Currently Watching**
2. See progress bars, episode counts, and scores
3. Visual indicators show completion percentage

### Search for New Anime
1. Click **Search** in navigation
2. Enter anime name (e.g., "demon slayer")
3. Browse results with ratings and genres

### Check Statistics
1. Main dashboard shows overview cards
2. Total episodes watched across all anime
3. Breakdown by status (watching, completed, etc.)

## 🔄 Updates & Development

The web interface automatically reflects your current MyAnimeList data:
- **Real-time sync** with your MAL account
- **Automatic token refresh** when needed
- **Live search** results from MAL database

## 🎉 Enjoy Your Anime Dashboard!

Access your beautiful MyAnimeList dashboard at **http://localhost:5000** and enjoy tracking your anime journey with style! 🎌✨

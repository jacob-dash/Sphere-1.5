# Sphere 1.5

**A self-hosted anime tracker and manga viewer — and the foundation Sphere grew out of.**

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/flask-2.3%2B-000000?logo=flask&logoColor=white)
![Database](https://img.shields.io/badge/db-PostgreSQL%20%7C%20SQLite-336791?logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/status-archived%20base-lightgrey)

Sphere started as two things in one Flask app: a dashboard for my MyAnimeList
account and a reader for a local manga library. It became the place I bolted
every other hobby project onto, until it turned into a single unified
application. This repository is that starting point, kept as it was before the
rest was added — just the anime tracker and the manga viewer.

> **About the name:** "Sphere" is an inside joke, picked to poke fun at a
> group of people we didn't much like. It stuck.

## What came next

Before my transition to Rust, this app was about half rewritten in Django to
make room for everything else I wanted in one place:

- **Web terminal**
- **Discord relay**
- **Game integration** — notably Minecraft and EVE Online
- **NewsMap**
- **ImageHost**
- **Mumble connector**

I'll eventually publish that version too. Cleaning the personal information
out of those repositories is going to take a while, so for now this is the
only public piece. This one stays up either way — I love the simplicity of
Flask, and I love Python.

## What it does

### Anime tracker

- **Dashboard** — list totals, charts, and what you're currently watching, with progress bars.
- **Lists** — browse Watching, Completed, Plan to Watch, On Hold and Dropped, with virtual scrolling for large lists.
- **Editing** — change status, bump episode counts, and add or remove titles without leaving the page.
- **Search** — search the MyAnimeList catalogue and add results straight to a list.
- **Airing calendar** — a week view of when the shows on your list air.
- **Demo mode** — `/demo` renders the dashboard with sample data, no account needed.

### Manga viewer

- **Local gallery** — every folder in `static/doujins/gallery/` is a book; pages are the images inside it.
- **Uploads** — drop in a `.zip` or `.cbz` (up to 100 MB) and it is unpacked into the gallery.
- **Metadata** — an optional `metadata.json` or `info.json` per folder supplies title, artists, tags and languages.
- **Search and sort** — filter by title, artist, tag, character, parody, language or category.
- **Favorites** — star books and filter down to them.
- **Reader** — page-by-page view with arrow-key navigation.

### Under the hood

- OAuth 2.0 with PKCE against the MyAnimeList API; tokens are stored locally and reused between runs.
- PostgreSQL when `DATABASE_URL` is set, SQLite otherwise — no setup needed for the fallback.
- Two-level cache (memory + database), request deduplication, gzip and ETag responses.
- Parallel API fetching and a multithreaded gallery scanner.

## Quick start

Requires Python 3.10+ and a [MyAnimeList API client](https://myanimelist.net/apiconfig)
with the redirect URL set to `http://localhost:8080/callback`.

```bash
git clone https://github.com/jacob-dash/Sphere-1.5.git
cd Sphere-1.5

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env             # then fill in the values below
python run_web.py
```

The app opens at <http://localhost:5000>. Sign in with MyAnimeList from the
login page, or go to `/demo` to look around first.

## Configuration

Settings are read from environment variables or a `.env` file in the project
root. `.env` is gitignored — keep credentials there, never in code.

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `MAL_CLIENT_ID` | yes | — | MyAnimeList API client ID |
| `MAL_CLIENT_SECRET` | yes | — | MyAnimeList API client secret |
| `SECRET_KEY` | recommended | random per start | Flask session signing key |
| `DATABASE_URL` | no | SQLite | `postgresql://user:password@host:5432/dbname` |
| `FLASK_HOST` | no | `127.0.0.1` | Bind address |
| `FLASK_PORT` | no | `5000` | Port |
| `FLASK_DEBUG` | no | `false` | Flask debug mode |

Cache lifetimes, pagination sizes and other tuning knobs are listed in
[`config.py`](config.py).

> [!WARNING]
> The app has no access control of its own. Leave `FLASK_HOST` on `127.0.0.1`
> unless you trust the network, and never combine `0.0.0.0` with
> `FLASK_DEBUG=true` — the Flask debugger lets anyone who can reach it run code.

### PostgreSQL (optional)

SQLite works out of the box. To use PostgreSQL instead, create a database and
either set `DATABASE_URL` yourself or let the helper test the connection and
write it to `.env` for you:

```bash
python setup_postgresql.py
```

## Adding manga

Put each book in its own folder under `static/doujins/gallery/`, or upload an
archive from the gallery page. Images are shown in natural filename order.

```text
static/doujins/gallery/
└── My Book Title/
    ├── metadata.json      # optional
    ├── 001.jpg
    ├── 002.jpg
    └── ...
```

```json
{
  "title": "My Book Title",
  "artist": ["Artist Name"],
  "tag": ["tag one", "tag two"],
  "language": ["english"]
}
```

The gallery folder is gitignored, so your library stays on your machine.

## Project layout

```text
app.py                          Flask app: routes for the tracker, viewer and APIs
main.py                         MyAnimeList OAuth 2.0 (PKCE) client; also runs as a CLI
run_web.py                      Entry point - starts the web server
config.py                       Settings, loaded from the environment / .env
database.py                     PostgreSQL / SQLite layer and favorites storage
gallery_utils.py                Multithreaded gallery scanner
cache_manager.py                File cache and request deduplication
enhanced_cache_manager.py       Memory + database cache
performance_monitor.py          Basic request metrics (fallback)
enhanced_performance_monitor.py Request, API and system metrics
optimization.py                 Compression, ETag and rate-limit helpers
async_utils.py                  Background tasks and search debouncing
setup_postgresql.py             Optional PostgreSQL connection helper
templates/                      Jinja templates
static/                         CSS, JS and the local gallery
```

`python main.py` runs the original terminal version of the tracker — the
script the web app was built on top of.

## Notes

- This is a personal project for a single user on a trusted machine, not a
  hardened multi-user service.
- Runtime files — `.env`, `mal_tokens.json`, `*.db`, `cache/` and the gallery —
  are created locally and ignored by git.
- Not affiliated with MyAnimeList.

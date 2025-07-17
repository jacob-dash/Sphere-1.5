#!/usr/bin/env python3
"""
Quick debug server to test anime list display
"""

from flask import Flask, render_template, request
import sys
import os

app = Flask(__name__)

# Mock data for testing
mock_anime_list = [
    {
        'node': {
            'id': 1,
            'title': 'Test Anime 1',
            'main_picture': {
                'medium': 'https://via.placeholder.com/300x400?text=Test1'
            },
            'mean': 8.5,
            'num_episodes': 12
        },
        'list_status': {
            'score': 9,
            'num_episodes_watched': 5,
            'updated_at': '2025-01-01'
        }
    },
    {
        'node': {
            'id': 2,
            'title': 'Test Anime 2',
            'main_picture': {
                'medium': 'https://via.placeholder.com/300x400?text=Test2'
            },
            'mean': 7.8,
            'num_episodes': 24
        },
        'list_status': {
            'score': 8,
            'num_episodes_watched': 10,
            'updated_at': '2025-01-02'
        }
    }
]

@app.route('/')
def home():
    return '''
    <h1>Debug Server</h1>
    <p><a href="/anime_list/plan_to_watch">Test Anime List</a></p>
    '''

@app.route('/anime_list/<status>')
def anime_list(status):
    """Test anime list with mock data."""
    status_names = {
        'watching': 'Currently Watching',
        'completed': 'Completed',
        'plan_to_watch': 'Plan to Watch',
        'on_hold': 'On Hold',
        'dropped': 'Dropped'
    }
    
    print(f"DEBUG: Rendering anime list for status: {status}")
    print(f"DEBUG: Mock anime list length: {len(mock_anime_list)}")
    
    return render_template('anime_list.html', 
                         anime_list=mock_anime_list, 
                         status=status,
                         status_name=status_names.get(status, status.title()))

if __name__ == '__main__':
    print("🧪 Starting Debug Server...")
    print("Visit: http://localhost:5001/anime_list/plan_to_watch")
    app.run(debug=True, port=5001)

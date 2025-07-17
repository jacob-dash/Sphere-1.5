#!/usr/bin/env python3
"""
Test script to debug MyAnimeList search API episode issue
"""

import json
from app import get_oauth_instance

def test_search():
    """Test the search API to see episode data structure"""
    try:
        oauth = get_oauth_instance()
        if not oauth:
            print("OAuth not configured")
            return
            
        response = oauth.make_authenticated_request("anime", params={
            "q": "naruto", 
            "limit": 3,
            "fields": "id,title,main_picture,start_date,end_date,num_episodes,mean,status,media_type,source"
        })
        
        if response.status_code == 200:
            data = response.json()
            print("=== MyAnimeList Search API Response ===")
            print(json.dumps(data, indent=2))
            
            if data.get('data'):
                print("\n=== Episode Data Analysis ===")
                for i, anime in enumerate(data['data'][:2]):
                    node = anime.get('node', {})
                    title = node.get('title', 'Unknown')
                    episodes = node.get('num_episodes')
                    print(f"\nAnime {i+1}: {title}")
                    print(f"  num_episodes field: {episodes}")
                    print(f"  All fields: {list(node.keys())}")
        else:
            print(f"API Error: {response.status_code}")
            print(response.text)
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_search()

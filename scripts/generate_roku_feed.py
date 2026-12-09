#!/usr/bin/env python3
import json
import os
import sys


def normalize_series_type(series):
    series_type = (series.get('type') or 'series').lower()
    if series_type in ('movies', 'podcasts', 'music'):
        return series_type
    return 'series'

def runtime_to_seconds(runtime_str):
    if not runtime_str:
        return 0
    parts = runtime_str.split(':')
    try:
        if len(parts) == 3: # HH:MM:SS
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        elif len(parts) == 2: # MM:SS
            return int(parts[0]) * 60 + int(parts[1])
        elif len(parts) == 1: # SS
            return int(parts[0])
    except ValueError:
        return 0
    return 0

def convert_feed(input_file, output_file, search_output_file=None, base_url="https://atomicflix.com/"):
    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # --- 1. Generate Custom Roku App Feed ---
    # We care about 'series', 'featured', and 'blitz'
    series_list = data.get('series', [])
    featured_data = data.get('featured', [])
    blitz_list = data.get('blitz', [])
    
    # Filter out 'Coming Soon' series
    series_list = [s for s in series_list if s.get('status', '').lower() != 'coming soon']
    
    # Map series for easy lookup
    series_map = {s['id']: s for s in series_list}

    roku_content = []

    # 1. Hero Row (Full width, Featured Series)
    hero_items = []
    for f in featured_data:
        if f.get('type') == 'series':
            s_id = f.get('id')
            if s_id in series_map:
                s = series_map[s_id]
                hero_item = map_series_to_roku(s, base_url)
                hero_item['isHero'] = True
                hero_items.append(hero_item)
    
    if hero_items:
        roku_content.append({
            "title": "Hero",
            "items": hero_items
        })

    # 2. Featured Row (Cards)
    if hero_items:
        # Create non-hero versions for the featured row
        featured_items = []
        for item in hero_items:
            feat_item = item.copy()
            feat_item['isHero'] = False
            featured_items.append(feat_item)
            
        roku_content.append({
            "title": "Featured Stories",
            "items": featured_items
        })

    # 3. Original Series and Watchable StoryboardsRow
    serialized_series = [map_series_to_roku(s, base_url) for s in series_list if normalize_series_type(s) == 'series']
    if serialized_series:
        roku_content.append({
            "title": "Original Series and Storyboards",
            "items": serialized_series
        })

    # 4. Movies Row
    movie_series = [map_series_to_roku(s, base_url) for s in series_list if normalize_series_type(s) == 'movies']
    if movie_series:
        roku_content.append({
            "title": "Movies",
            "items": movie_series
        })

    # 5. Podcasts / IRL Row
    podcast_series = [map_series_to_roku(s, base_url) for s in series_list if normalize_series_type(s) == 'podcasts']
    if podcast_series:
        roku_content.append({
            "title": "Podcasts / IRL",
            "items": podcast_series
        })

    # 6. Original Music Row
    music_series = [map_series_to_roku(s, base_url) for s in series_list if normalize_series_type(s) == 'music']
    if music_series:
        roku_content.append({
            "title": "Original Music",
            "items": music_series
        })

    # 7. Blitz Row
    blitz_items = []
    for b in blitz_list:
        if b.get('isPublished') == 1:
            blitz_items.append(map_blitz_to_roku(b, base_url))
    
    if blitz_items:
        roku_content.append({
            "title": "Blitz",
            "items": blitz_items
        })

    # Output simplified JSON for Roku
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(roku_content, f, indent=4)
    
    print(f"Roku feed generated: {output_file}")

    # --- 2. Generate Standard Roku Search Feed ---
    if search_output_file:
        search_feed = generate_roku_search_feed(data, base_url)
        with open(search_output_file, 'w', encoding='utf-8') as f:
            json.dump(search_feed, f, indent=4)
        print(f"Roku search feed generated: {search_output_file}")

def generate_roku_search_feed(data, base_url):
    feed = {
        "version": "1",
        "defaultLanguage": "en",
        "defaultAvailabilityCountries": ["US"],
        "assets": []
    }

    def abs_url(url):
        if url and url.startswith('assets/'):
            return base_url + url
        return url

    for series in data.get("series", []):
        if series.get('status', '').lower() == 'coming soon':
            continue

        series_asset = {
            "id": series["id"],
            "type": "series",
            "titles": [{"value": series["title"], "languages": ["en"]}],
            "shortDescriptions": [{"value": series.get("description", ""), "languages": ["en"]}],
            "longDescriptions": [{"value": series.get("longDescription", ""), "languages": ["en"]}],
            "images": [
                {"type": "main", "url": abs_url(series.get("poster", "")), "languages": ["en"]},
                {"type": "background", "url": abs_url(series.get("banner", "")), "languages": ["en"]}
            ],
            "genres": series.get("genre", "").split(" / ") if series.get("genre") else [],
            "tags": series.get("tags", []),
            "advisoryRatings": [{"source": "MPAA", "value": "NR"}]
        }
        feed["assets"].append(series_asset)

        # Create episode assets
        for chapter in series.get("chapters", []):
            if chapter.get('isPublished') == 0:
                continue

            episode_asset = {
                "id": f"{series['id']}:{chapter['id']}",
                "type": "episode",
                "titles": [{"value": chapter["title"], "languages": ["en"]}],
                "shortDescriptions": [{"value": chapter.get("description", ""), "languages": ["en"]}],
                "images": [{"type": "main", "url": abs_url(chapter.get("thumbnail", "")), "languages": ["en"]}],
                "episodeInfo": {
                    "seriesId": series["id"],
                    "seasonNumber": 1,
                    "episodeNumber": chapter.get("number", 1)
                },
                "content": {
                    "playOptions": [{
                        "playId": f"{series['id']}:{chapter['id']}",
                        "license": "free",
                        "quality": "hd"
                    }]
                },
                "durationInSeconds": runtime_to_seconds(chapter.get("runtime")),
                "advisoryRatings": [{"source": "MPAA", "value": "NR"}]
            }
            feed["assets"].append(episode_asset)

    # Blitz items as shortform
    for blitz in data.get("blitz", []):
        if blitz.get('isPublished') == 0:
            continue

        blitz_asset = {
            "id": blitz["id"],
            "type": "shortform",
            "titles": [{"value": blitz["title"], "languages": ["en"]}],
            "shortDescriptions": [{"value": blitz.get("description", ""), "languages": ["en"]}],
            "images": [{"type": "main", "url": abs_url(blitz.get("thumbnail", "")), "languages": ["en"]}],
            "content": {
                "playOptions": [{
                    "playId": blitz["id"],
                    "license": "free",
                    "quality": "hd"
                }]
            },
            "durationInSeconds": runtime_to_seconds(blitz.get("runtime")),
            "advisoryRatings": [{"source": "MPAA", "value": "NR"}]
        }
        feed["assets"].append(blitz_asset)

    return feed

def map_series_to_roku(s, base_url):
    # Ensure URLs are absolute
    poster = s.get('poster', '')
    if poster.startswith('assets/'):
        poster = base_url + poster
    
    banner = s.get('banner', '')
    if banner.startswith('assets/'):
        banner = base_url + banner

    episodes = []
    for ch in s.get('chapters', []):
        ch_thumb = ch.get('thumbnail', '')
        if ch_thumb.startswith('assets/'):
            ch_thumb = base_url + ch_thumb
            
        episodes.append({
            "id": f"{s.get('id')}:{ch.get('id')}",
            "title": ch.get('title'),
            "description": ch.get('description', ''),
            "hdposterurl": ch_thumb,
            "url": ch.get('video'),
            "streamformat": "mp4",
            "contenttype": "episode"
        })

    return {
        "id": s.get('id'),
        "title": s.get('title'),
        "description": s.get('description', ''),
        "longDescription": s.get('longDescription', ''),
        "author": s.get('author', ''),
        "sourceEra": s.get('sourceEra', ''),
        "genre": s.get('genre', ''),
        "tags": s.get('tags', []),
        "hdposterurl": poster,
        "hdbackgroundurl": banner,
        "contenttype": "series",
        "children": episodes # Nested episodes
    }

def map_blitz_to_roku(b, base_url):
    poster = b.get('thumbnail', '')
    if poster.startswith('assets/'):
        poster = base_url + poster
    
    return {
        "id": b.get('id'),
        "title": b.get('title'),
        "description": b.get('description', ''),
        "hdposterurl": poster,
        "url": b.get('video'),
        "streamformat": "mp4", # Defaulting to mp4, Parser might need to handle youtube later
        "contenttype": "blitz"
    }

if __name__ == "__main__":
    input_path = 'data/feed.json'
    output_path = 'data/roku_feed.json'
    search_output_path = 'data/search_feed.json'
    if len(sys.argv) > 1:
        input_path = sys.argv[1]
    if len(sys.argv) > 2:
        output_path = sys.argv[2]
    if len(sys.argv) > 3:
        search_output_path = sys.argv[3]
        
    convert_feed(input_path, output_path, search_output_path)

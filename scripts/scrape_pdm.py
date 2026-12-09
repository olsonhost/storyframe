import sys
import os
import json
import subprocess
import requests
from bs4 import BeautifulSoup
import time

def run_php_bridge(action, *args):
    cmd = ["php", "scripts/movie_db_bridge.php", action] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if result.returncode != 0:
        raise Exception(f"PHP Bridge Error ({action}): {result.stderr}")
    return result.stdout.strip()

def scrape_movie(id, url):
    print(f"Scraping Movie ID {id}: {url}")
    try:
        headers = {
            "User-Agent": "AtomicFlix/1.0 (https://atomicflix.com)"
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 1. Description from div.memberful-global-teaser-content > p (first one)
        description = ""
        teaser_div = soup.find('div', class_='memberful-global-teaser-content')
        if teaser_div:
            first_p = teaser_div.find('p')
            if first_p:
                description = first_p.get_text(strip=True)
            else:
                # Fallback if there are no <p> tags but text in the div
                description = teaser_div.get_text(strip=True)
        
        # 2. Featured Image
        image_link = ""
        image_alt = ""
        featured_elem = soup.find(id='featured-img-id')
        if featured_elem:
            # If it's an img tag directly
            if featured_elem.name == 'img':
                image_link = featured_elem.get('src', '')
                image_alt = featured_elem.get('alt', '')
            else:
                # Look for img inside
                img_inside = featured_elem.find('img')
                if img_inside:
                    # Prefer data-src if available (often used for lazy loading)
                    image_link = img_inside.get('data-src') or img_inside.get('src', '')
                    image_alt = img_inside.get('alt', '')
            
        # 3. Article Class
        article_class = ""
        content_div = soup.find(id='content')
        if content_div:
            article = content_div.find('article')
            if article:
                # class_ is a list in BS4 if there are multiple classes
                classes = article.get('class', [])
                if isinstance(classes, list):
                    article_class = " ".join(classes)
                else:
                    article_class = classes

        if not description and not image_link and not article_class:
            print(f"Warning: No metadata found for movie {id}")
            return False

        # Update DB
        print(f"Updating DB: Desc={description[:50]}..., Image={image_link}, Class={article_class}")
        run_php_bridge('update_movie_metadata', str(id), description, image_link, image_alt, article_class)
        return True

    except Exception as e:
        print(f"Error scraping movie {id}: {e}")
        return False

def main():
    movies_json = run_php_bridge('get_tbd_movies')
    movies = json.loads(movies_json)
    
    print(f"Found {len(movies)} movies with TBD description.")
    
    # Check if we have a limit argument
    limit = None
    if len(sys.argv) > 1:
        limit = int(sys.argv[1])
        print(f"Processing limit: {limit}")
        movies = movies[:limit]

    success_count = 0
    for movie in movies:
        if scrape_movie(movie['id'], movie['pdm_link']):
            success_count += 1
        # Be nice to the server
        time.sleep(0.1)

    print(f"Done. Successfully processed {success_count}/{len(movies)} movies.")

if __name__ == "__main__":
    main()

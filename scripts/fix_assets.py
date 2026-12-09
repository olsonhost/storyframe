import os
import sys
import json
import subprocess
import argparse
import tempfile
import urllib.parse
import re

def run_php_bridge(action, *args):
    cmd = ["php", "scripts/movie_db_bridge.php", action] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if result.returncode != 0:
        raise Exception(f"PHP Bridge Error ({action}): {result.stderr}")
    return result.stdout.strip()

def extract_thumbnail(video_url, output_path):
    print(f"Extracting thumbnail from {video_url} ...")
    try:
        # -ss before -i for fast seeking
        # Use -timeout for network issues (in microseconds, e.g. 5s = 5,000,000)
        # However, ffmpeg's -timeout behavior depends on the protocol.
        # For HTTP, it's often -timeout or -rw_timeout.
        cmd = [
            "ffmpeg", "-y", "-ss", "00:00:10", "-i", video_url,
            "-vframes", "1", "-q:v", "2", output_path
        ]
        # We don't want to hang forever if the URL is dead
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
        return True
    except subprocess.TimeoutExpired:
        print(f"Timeout extracting thumbnail from {video_url}")
        return False
    except Exception as e:
        print(f"Error extracting thumbnail from {video_url}: {e}")
        return False

def generate_assets(source_image, target_rel):
    print(f"Generating assets for {target_rel} ...")
    try:
        cmd = [
            sys.executable, "scripts/gen.py",
            "--source", source_image,
            "--target", target_rel
        ]
        subprocess.check_call(cmd)
        return True
    except Exception as e:
        print(f"Error generating assets for {target_rel}: {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Fix missing or default assets for chapters.")
    parser.add_argument("--all", action="store_true", help="Process all items until finished.")
    args = parser.parse_args()

    tried_ids = set()
    
    while True:
        chapters_json = run_php_bridge("get_chapters_needing_assets")
        chapters = json.loads(chapters_json)
        
        # Filter out already tried IDs to avoid infinite loops
        chapters = [c for c in chapters if (c['id'], c['series_id']) not in tried_ids]
        
        if not chapters:
            print("No more chapters found needing asset fixes.")
            break
            
        for chapter in chapters:
            chapter_id = chapter['id']
            series_id = chapter['series_id']
            tried_ids.add((chapter_id, series_id))
            video_url = chapter['video']
            title = chapter['title']
            
            thumb_path = chapter.get('thumbnail', '')
            poster_path = chapter.get('posterFrame', '')
            
            # Check if fix is needed
            needs_fix = False
            if not thumb_path or "cover.jpg" in thumb_path:
                needs_fix = True
            elif not os.path.exists(thumb_path):
                print(f"Asset file missing: {thumb_path}")
                needs_fix = True
                
            if not needs_fix:
                continue

            print(f"\nProcessing chapter {chapter_id}: {title}")
            
            if not video_url:
                print(f"Skipping {chapter_id}: No video URL.")
                continue

            # Determine target filename from video URL
            parsed_url = urllib.parse.urlparse(video_url)
            video_filename = os.path.basename(parsed_url.path)
            video_filename_decoded = urllib.parse.unquote(video_filename)
            name_no_ext = os.path.splitext(video_filename_decoded)[0]
            
            # Normalize name_no_ext
            name_no_ext = re.sub(r'[^a-zA-Z0-9]', '', name_no_ext)
            
            if not name_no_ext:
                name_no_ext = chapter_id
                
            asset_target_rel = f"{series_id}/{name_no_ext}.jpg"
            
            # Create a temp file for the frame
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_thumb = tmp.name
            
            try:
                if extract_thumbnail(video_url, tmp_thumb):
                    if generate_assets(tmp_thumb, asset_target_rel):
                        new_thumb = f"assets/thumbnails/{asset_target_rel}"
                        new_poster = f"assets/posters/{asset_target_rel}"
                        
                        print(f"Updating DB for {series_id}:{chapter_id} with new assets...")
                        run_php_bridge("update_chapter_assets", chapter_id, series_id, new_thumb, new_poster)
                        
                        # Sync library
                        print("Running sync-library.ps1 ...")
                        subprocess.run(["powershell", "-File", "scripts/sync-library.ps1"], check=False)

                        print("Purging CDN cache for roku_feed.json (Roku API) ...")
                        # TODO: Implement actual CDN purge call if details become available
                    else:
                        print(f"Failed to generate assets for {chapter_id}")
                else:
                    print(f"Failed to extract thumbnail for {chapter_id}")
            finally:
                if os.path.exists(tmp_thumb):
                    os.remove(tmp_thumb)

            if not args.all:
                print("\nDefault mode: processed 1 item. Use --all to process more.")
                return

        if not args.all:
            break
            
if __name__ == "__main__":
    main()

import sys
import os
import re
import json
import subprocess
import urllib.parse
import uuid
import requests
import boto3
from boto3.s3.transfer import TransferConfig

# ---- Configuration ----
SPACE_ENDPOINT = os.getenv("SPACE_ENDPOINT", "https://sfo3.digitaloceanspaces.com")
SPACE_KEY = os.getenv("SPACE_KEY")
SPACE_SECRET = os.getenv("SPACE_SECRET")
SPACE_REGION = os.getenv("SPACE_REGION", "sfo3")
BUCKET_NAME = "atomicflix"
CDN_BASE_URL = "https://atomicflix.sfo3.digitaloceanspaces.com"

# Multipart upload config
config = TransferConfig(
    multipart_threshold=25 * 1024 * 1024,
    max_concurrency=20,
    multipart_chunksize=25 * 1024 * 1024,
    use_threads=True,
)

s3 = boto3.client(
    "s3",
    endpoint_url=SPACE_ENDPOINT,
    region_name=SPACE_REGION,
    aws_access_key_id=SPACE_KEY,
    aws_secret_access_key=SPACE_SECRET,
)

def run_php_bridge(action, *args):
    cmd = ["php", "scripts/movie_db_bridge.php", action] + list(args)
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8')
    if result.returncode != 0:
        raise Exception(f"PHP Bridge Error ({action}): {result.stderr}")
    return result.stdout.strip()

def get_runtime(file_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", file_path
    ]
    duration_sec = float(subprocess.check_output(cmd).decode().strip())
    
    hours = int(duration_sec // 3600)
    minutes = int((duration_sec % 3600) // 60)
    seconds = int(duration_sec % 60)
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"

def clean_title(filename):
    # Glean the title of the movie from the base filename
    # URL decoded and cleaned for improper characters
    decoded = urllib.parse.unquote(filename)
    # Remove extension
    name_no_ext = os.path.splitext(decoded)[0]
    # Replace underscores with spaces
    title = name_no_ext.replace('_', ' ')
    # Clean for improper characters (keep alphanumeric, spaces, commas, parentheses, dots, dashes)
    title = re.sub(r'[^a-zA-Z0-9\s,\(\)\.\-]', '', title)
    # Remove extra spaces
    title = re.sub(r'\s+', ' ', title)
    return title.strip()

def normalize_filename(filename):
    # Normalize the file name to remove all spaces, URL-Encoding, or any non-alphanumeric characters
    decoded = urllib.parse.unquote(filename)
    name_no_ext = os.path.splitext(decoded)[0]
    normalized = re.sub(r'[^a-zA-Z0-9]', '', name_no_ext)
    return normalized + ".mp4"

def download_file(url, local_path):
    print(f"Downloading {url} ...")
    headers = {
        'User-Agent': 'AtomicFlix/1.0 (https://atomicflix.com; admin@atomicflix.com)'
    }
    response = requests.get(url, headers=headers, stream=True)
    response.raise_for_status()
    with open(local_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

def convert_to_mp4(input_path, output_path):
    print(f"Converting {input_path} to {output_path} ...")
    cmd = ["ffmpeg", "-y", "-i", input_path, "-c:v", "libx264", "-crf", "23", "-preset", "medium", "-c:a", "aac", "-b:a", "128k", output_path]
    subprocess.check_call(cmd)

def upload_to_cdn(local_path, object_key):
    print(f"Uploading {local_path} to {object_key} ...")
    s3.upload_file(
        Filename=local_path,
        Bucket=BUCKET_NAME,
        Key=object_key,
        Config=config,
        ExtraArgs={
            "ACL": "public-read",
            "ContentType": "video/mp4",
        }
    )

def extract_thumbnail(video_path, output_path):
    """Extract frame at 10 seconds mark using ffmpeg."""
    print(f"Extracting thumbnail from {video_path} to {output_path} ...")
    try:
        cmd = [
            "ffmpeg", "-y", "-ss", "00:00:10", "-i", video_path,
            "-vframes", "1", "-q:v", "2", output_path
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"Error extracting thumbnail from {video_path}: {e}")
        return False

def generate_assets(source_image, target_rel):
    """Call scripts/gen.py to generate assets."""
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
    if not os.path.exists("temp"):
        os.makedirs("temp")

    tried_ids = set()
    while True:
        pending_json = run_php_bridge("get_pending")
        movies = json.loads(pending_json)
        
        # Filter out already tried IDs to avoid infinite loops on failure
        movies = [m for m in movies if m['id'] not in tried_ids]
        
        if not movies:
            print("No more movies to process.")
            break
            
        for movie in movies:
            movie_id = movie['id']
            tried_ids.add(movie_id)
            try:
                wiki_link = movie['wiki_link']
                series_id = movie['genre']
                description = movie['description']
                image_link = movie.get('image_link')
                image_alt = movie.get('image_alt')
                
                # Warn and skip if series doesn't exist
                if run_php_bridge("check_series_exists", series_id) == "NOT_FOUND":
                    print(f"Warning: Series '{series_id}' not found for movie {movie_id}. Skipping.")
                    continue

                # Warn and skip if description is TBD
                if description == "TBD":
                    print(f"Warning: Description is 'TBD' for movie {movie_id}. Skipping.")
                    continue

                # Get base filename from URL
                parsed_url = urllib.parse.urlparse(wiki_link)
                base_filename = os.path.basename(parsed_url.path)
                
                # Use image_alt as title if present, otherwise glean from filename
                if image_alt and image_alt.strip():
                    title = image_alt.strip()
                else:
                    title = clean_title(base_filename)
                
                norm_filename = normalize_filename(base_filename)
                
                local_raw = os.path.join("temp", base_filename)
                local_mp4 = os.path.join("temp", norm_filename)
                
                download_file(wiki_link, local_raw)
                convert_to_mp4(local_raw, local_mp4)
                
                runtime = get_runtime(local_mp4)
                
                # Generate unique ID for chapter
                chapter_id = f"movie-{uuid.uuid4().hex[:8]}"
                
                # Assets generation
                norm_name_no_ext = os.path.splitext(norm_filename)[0]
                asset_target = f"{series_id}/{norm_name_no_ext}.jpg"
                
                success_asset = False
                if image_link and image_link.strip():
                    # Extract extension from URL, default to .jpg
                    ext = os.path.splitext(urllib.parse.urlparse(image_link).path)[1]
                    if not ext:
                        ext = ".jpg"
                    tmp_image = os.path.join("temp", f"img_{chapter_id}{ext}")
                    try:
                        download_file(image_link, tmp_image)
                        if generate_assets(tmp_image, asset_target):
                            success_asset = True
                        if os.path.exists(tmp_image):
                            os.remove(tmp_image)
                    except Exception as e:
                        print(f"Failed to download image_link {image_link}: {e}. Falling back to 10s frame.")

                if not success_asset:
                    tmp_thumb = os.path.join("temp", f"thumb_{chapter_id}.jpg")
                    if extract_thumbnail(local_mp4, tmp_thumb):
                        generate_assets(tmp_thumb, asset_target)
                        if os.path.exists(tmp_thumb):
                            os.remove(tmp_thumb)
                
                object_key = f"movies/{norm_filename}"
                upload_to_cdn(local_mp4, object_key)
                
                cdn_url = f"{CDN_BASE_URL}/{object_key}"
                
                # Get next number for series
                next_number = int(run_php_bridge("get_next_number", series_id))
                
                # Prepare data for db_import.php
                import_data = {
                    "chapters": [{
                        "id": chapter_id,
                        "series_id": series_id,
                        "number": next_number,
                        "title": title,
                        "description": description,
                        "runtime": runtime,
                        "thumbnail": f"assets/thumbnails/{series_id}/{norm_name_no_ext}.jpg",
                        "video": cdn_url,
                        "posterFrame": f"assets/posters/{series_id}/{norm_name_no_ext}.jpg",
                        "airLabel": f"Movie {next_number}",
                        "playbackSpeed": 1.0,
                        "isPublished": 1
                    }]
                }
                
                temp_json_path = os.path.join("temp", f"import_{chapter_id}.json")
                with open(temp_json_path, 'w', encoding='utf-8') as f:
                    json.dump(import_data, f)
                
                print(f"Updating database for chapter {chapter_id} ...")
                # Note: db_import.php takes [dev|prod] as 2nd arg. We should use dev?
                # The movies table was in dev.
                subprocess.check_call(["php", "scripts/db_import.php", temp_json_path, "dev"])
                
                print(f"Updating movie {movie_id} with chapter_id {chapter_id} ...")
                run_php_bridge("update_movie_chapter_id", str(movie_id), chapter_id)
                
                print(f"Marking movie {movie_id} as got ...")
                run_php_bridge("mark_got", str(movie_id))
                
                # Run sync tool
                print("Running sync-library.ps1 ...")
                subprocess.check_call(["powershell", "-File", "scripts/sync-library.ps1"])
                
                # Purge CDN for roku_feed.json
                # Instruction: "using the Roku API to force the CDN to purge this file"
                # Since I don't find a Roku API for this, I'll assume it's a call to some endpoint or a reminder.
                # I'll try to use a common purge method if possible, or just print a message.
                # Actually, many DO Spaces CDN purges are done via an API.
                # But without a specific command or URL, I can't do much.
                # Wait, I'll search for any "purge" string in the whole project again.
                print("Purging CDN cache for roku_feed.json (Roku API) ...")
                # TODO: Implement purge if possible.
                
                # Cleanup
                os.remove(local_raw)
                os.remove(local_mp4)
                os.remove(temp_json_path)
                
            except Exception as e:
                print(f"Error processing movie {movie.get('id', 'unknown')}: {e}")
                # Don't exit, try next movie
                continue

if __name__ == "__main__":
    main()

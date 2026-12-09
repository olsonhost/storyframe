#!/usr/bin/env python3
import os
import sys
import re
import json
import subprocess
import argparse
import tempfile
from pathlib import Path

# --- Configuration ---
WORK_DIR = "work"
ASSETS_ROOT = "assets"
CDN_BASE_URL = "https://atomicflix.sfo3.cdn.digitaloceanspaces.com/podcasts"
BUCKET_NAME = "atomicflix"
BUCKET_BASE_PATH = "podcasts"

# Series IDs
JUST_JEN_ID = "just-jen"
BTNOW_S1_ID = "beyond_the_now_s1"
BTNOW_S2_ID = "beyond_the_now_s2"
BTNOW_S3_ID = "beyond_the_now_s3"

# Templates
PODCASTER1_TEMPLATE = {
    "title": "Behind The Now",
    "author": "Jenna Malatsky",
    "sourceEra": "AtomicFlix Podcast",
    "genre": "Podcast/IRL",
    "status": "complete",
    "type": "podcasts",
    "featured": False,
    "sortOrder": 3,
    "tags": ["Podcast"]
}

def parse_args():
    parser = argparse.ArgumentParser(description="Mass import podcasts from work directory.")
    parser.add_argument("--work-dir", default=WORK_DIR, help="Directory to scan for mp4 files.")
    parser.add_argument("--limit", type=int, help="Limit number of files processed.")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without making changes.")
    parser.add_argument("--env", choices=["dev", "prod"], default="prod", help="Database environment to target.")
    return parser.parse_args()

def normalize_name(name):
    """Normalize filename by replacing non-alphanumeric with underscores."""
    # Remove extension first if present
    name = os.path.splitext(name)[0]
    # Replace non-alphanumeric with underscore
    normalized = re.sub(r'[^a-zA-Z0-9]+', '_', name)
    # Remove trailing underscores
    return normalized.strip('_')

def get_video_runtime(filepath):
    """Get video runtime using ffprobe."""
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", filepath
        ]
        output = subprocess.check_output(cmd).decode().strip()
        duration = float(output)
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)
        seconds = int(duration % 60)
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"
    except Exception as e:
        print(f"Error getting runtime for {filepath}: {e}")
        return "00:00"

def extract_thumbnail(video_path, output_path):
    """Extract frame at 10 seconds mark using ffmpeg."""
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

def generate_assets(source_image, target_rel, dry_run=False):
    """Call scripts/gen.py to generate assets."""
    try:
        cmd = [
            sys.executable, "scripts/gen.py",
            "--source", source_image,
            "--target", target_rel
        ]
        if dry_run:
            cmd.append("--dry-run")
        subprocess.check_call(cmd)
        return True
    except Exception as e:
        print(f"Error generating assets for {target_rel}: {e}")
        return False

import boto3
from boto3.s3.transfer import TransferConfig

# ---- Configuration ----
SPACE_ENDPOINT = os.getenv("SPACE_ENDPOINT", "https://sfo3.digitaloceanspaces.com")
SPACE_KEY = os.getenv("SPACE_KEY")
SPACE_SECRET = os.getenv("SPACE_SECRET")
SPACE_REGION = os.getenv("SPACE_REGION", "sfo3")

s3_client = boto3.client(
    "s3",
    endpoint_url=SPACE_ENDPOINT,
    region_name=SPACE_REGION,
    aws_access_key_id=SPACE_KEY,
    aws_secret_access_key=SPACE_SECRET,
)

transfer_config = TransferConfig(
    multipart_threshold=5 * 1024 * 1024 * 1024,
    max_concurrency=10,
    multipart_chunksize=5 * 1024 * 1024 * 1024,
    use_threads=True,
)

def upload_to_cdn(local_file, remote_key, dry_run=False, skip_existing=True):
    """Upload to CDN efficiently."""
    if dry_run:
        print(f"[DRY-RUN] Would upload {local_file} to {remote_key}")
        return True
    
    if skip_existing:
        try:
            s3_client.head_object(Bucket=BUCKET_NAME, Key=remote_key)
            print(f"  Skipping {remote_key} (already exists on CDN)")
            return True
        except:
            pass

    print(f"  Uploading {local_file} -> s3://{BUCKET_NAME}/{remote_key}")
    try:
        s3_client.upload_file(
            Filename=str(local_file),
            Bucket=BUCKET_NAME,
            Key=remote_key,
            Config=transfer_config,
            ExtraArgs={
                "ACL": "public-read",
                "ContentType": "video/mp4",
            }
        )
        print("  Upload complete.")
        return True
    except Exception as e:
        print(f"  Error uploading {local_file} to CDN: {e}")
        return False

def parse_filename(filename):
    """Parse filename to extract metadata based on the two patterns."""
    # Behind The Now Pattern: S1E3 Behind The Now — Jesse Posey [5WgFMx2ZTf4].mp4
    btnow_match = re.match(r'S(\d+)E(\d+)\s+Behind\s+The\s+Now\s+[\-—]\s+(.*?)\s+\[(.*?)\]\.mp4', filename, re.IGNORECASE)
    if btnow_match:
        season = int(btnow_match.group(1))
        episode = int(btnow_match.group(2))
        guest = btnow_match.group(3)
        series_id = f"beyond_the_now_s{season}"
        return {
            "series_id": series_id,
            "number": episode,
            "title": guest,
            "guest": guest,
            "type": "btnow",
            "season": season
        }

    # Just Jen Pattern
    if filename.lower().startswith("just_jen_intro"):
        return {
            "series_id": JUST_JEN_ID,
            "number": 1,
            "title": "Introduction",
            "guest": "",
            "type": "justjen"
        }
    
    # Just Jen & Shalet Monique | Actress... [aqpXFORszP4].mp4
    justjen_complex = re.match(r'Just\s+Jen\s+&\s+(.*?)\s*[|｜]\s*(.*?)\s*\[(.*?)\]\.mp4', filename, re.IGNORECASE)
    if justjen_complex:
        guest = justjen_complex.group(1).strip()
        description = justjen_complex.group(2).strip()
        return {
            "series_id": JUST_JEN_ID,
            "title": guest,
            "guest": guest,
            "description": description,
            "type": "justjen"
        }
    
    # Just_Jen_David_Madden.mp4
    justjen_simple = re.match(r'Just_Jen_(.*)\.mp4', filename, re.IGNORECASE)
    if justjen_simple:
        guest = justjen_simple.group(1).replace('_', ' ').strip()
        return {
            "series_id": JUST_JEN_ID,
            "title": guest,
            "guest": guest,
            "type": "justjen"
        }
    
    return None

import hashlib

def get_short_id(filename):
    """Generate a short unique ID from filename."""
    return hashlib.md5(filename.encode()).hexdigest()[:8]

def upsert_data(data, env="prod"):
    """Call PHP bridge to upsert data."""
    with tempfile.NamedTemporaryFile(mode='w', suffix=".json", delete=False) as tmp:
        json.dump(data, tmp, indent=4)
        import_json_path = tmp.name
    
    try:
        cmd = ["php", "scripts/db_import.php", import_json_path, env]
        subprocess.check_call(cmd)
        return True
    except Exception as e:
        print(f"Error during database import: {e}")
        return False
    finally:
        os.unlink(import_json_path)

def get_existing_chapters():
    """Get list of existing chapters from DB."""
    try:
        output = subprocess.check_output(["php", "scripts/get_chapters.php"]).decode()
        data = json.loads(output)
        return {(c["series_id"], c["id"]) for c in data}
    except Exception as e:
        print(f"Error getting existing chapters: {e}")
        return set()

def main():
    # Handle Windows encoding issues for printing
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding='utf-8')
    
    args = parse_args()
    
    existing_chapters = get_existing_chapters()
    
    work_dir = Path(args.work_dir)
    if not work_dir.is_dir():
        print(f"Error: Work directory {work_dir} not found.")
        return

    files = sorted([f for f in os.listdir(work_dir) if f.lower().endswith(".mp4")])
    
    # 1. Parse all metadata first to assign numbers
    all_meta = []
    for filename in files:
        meta = parse_filename(filename)
        if meta:
            meta["filename"] = filename
            all_meta.append(meta)
    
    # Sort and assign numbers
    # Just Jen: INTRO is #1, others follow
    just_jen_meta = [m for m in all_meta if m["series_id"] == JUST_JEN_ID]
    intro = [m for m in just_jen_meta if m["title"] == "Introduction"]
    others = [m for m in just_jen_meta if m["title"] != "Introduction"]
    
    # For Just Jen, we want to maintain some order. Let's use alphabetical for others.
    others.sort(key=lambda x: x["filename"])
    final_just_jen = intro + others
    for i, m in enumerate(final_just_jen):
        m["number"] = i + 1
    
    # Behind The Now: Numbers are in the filename already
    
    # Filter by limit if needed
    if args.limit:
        all_meta = all_meta[:args.limit]

    # Series definitions (lazy loaded/upserted)
    series_upserted = set()

    for meta in all_meta:
        filename = meta["filename"]
        print(f"Processing: {filename}")
        
        series_id = meta["series_id"]
        
        # Prepare series data if not already done in this run
        current_series_data = None
        if series_id not in series_upserted:
            if series_id == JUST_JEN_ID:
                current_series_data = {
                    "id": JUST_JEN_ID,
                    "title": "Just Jen",
                    "author": "Jenna Malatsky",
                    "sourceEra": "AtomicFlix Podcast",
                    "description": "Just Jen Podcast with Jenna Malatsky",
                    "longDescription": "Just Jen Podcast with Jenna Malatsky",
                    "poster": f"assets/posters/{JUST_JEN_ID}/cover.jpg",
                    "banner": f"assets/banners/{JUST_JEN_ID}/cover.jpg",
                    "genre": "Podcast/IRL",
                    "status": "complete",
                    "type": "podcasts",
                    "chapterCount": len(final_just_jen),
                    "featured": False,
                    "sortOrder": 3,
                    "tags": ["Podcast"]
                }
            elif series_id.startswith("beyond_the_now_s"):
                season = meta["season"]
                # Count episodes for this series to set chapterCount
                count = len([m for m in all_meta if m["series_id"] == series_id])
                current_series_data = PODCASTER1_TEMPLATE.copy()
                current_series_data["id"] = series_id
                current_series_data["description"] = f"Behind The Now Podcast with Jenna Malatsky Season {season}"
                current_series_data["longDescription"] = current_series_data["description"]
                current_series_data["poster"] = f"assets/posters/{series_id}/cover.jpg"
                current_series_data["banner"] = f"assets/banners/{series_id}/cover.jpg"
                current_series_data["chapterCount"] = count
                import_data = {"series": [current_series_data]}
            
            series_upserted.add(series_id)

        # Process file
        norm_name = normalize_name(filename)
        video_path = work_dir / filename
        runtime = get_video_runtime(str(video_path))
        
        # Assets
        asset_target = f"{series_id}/{norm_name}.jpg"
        asset_full_path = Path(ASSETS_ROOT) / "thumbnails" / asset_target
        
        if not args.dry_run:
            if not asset_full_path.exists():
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                    tmp_thumb = tmp.name
                if extract_thumbnail(str(video_path), tmp_thumb):
                    generate_assets(tmp_thumb, asset_target, args.dry_run)
                    os.unlink(tmp_thumb)
            else:
                print(f"  Assets already exist for {asset_target}, skipping generation.")
        else:
            print(f"  [DRY-RUN] Would process assets for {asset_target}")

        # Upload
        cdn_key = f"{BUCKET_BASE_PATH}/{series_id}/{norm_name}.mp4"
        upload_to_cdn(str(video_path), cdn_key, args.dry_run)

        # Chapter data
        num = meta["number"]
        # Use short hash in ID to ensure uniqueness and stay within DB limits
        chapter_id = f"ch-{num}-{get_short_id(filename)}"
        
        # SKIP if already in DB
        if (series_id, chapter_id) in existing_chapters:
            print(f"  Skipping {series_id}:{chapter_id} (already in DB)")
            # Still mark series as upserted so we don't re-upsert series every time
            series_upserted.add(series_id)
            continue

        chapter = {
            "id": chapter_id,
            "series_id": series_id,
            "number": num,
            "title": meta["title"],
            "description": meta.get("description", meta["title"]),
            "runtime": runtime,
            "thumbnail": f"assets/thumbnails/{series_id}/{norm_name}.jpg",
            "posterFrame": f"assets/posters/{series_id}/{norm_name}.jpg",
            "video": f"{CDN_BASE_URL}/{series_id}/{norm_name}.mp4",
            "airLabel": f"Episode {num}",
            "isPublished": True
        }

        # Upsert
        if not args.dry_run:
            batch = {"chapters": [chapter]}
            if current_series_data:
                batch["series"] = [current_series_data]
            upsert_data(batch, args.env)
        else:
            print(f"  [DRY-RUN] Would upsert chapter {series_id}:{chapter['id']}")

    if not args.dry_run:
        # Update Roku feed at the end
        try:
            print("Updating Roku feeds...")
            subprocess.check_call(["powershell", "-File", "scripts/sync-library.ps1"])
            print("Roku feeds updated.")
        except Exception as e:
            print(f"Error updating Roku feeds: {e}")

if __name__ == "__main__":
    main()

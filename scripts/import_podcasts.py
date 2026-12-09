#!/usr/bin/env python3
import os
import sys
import re
import json
import subprocess
import argparse
import tempfile
import shutil
from pathlib import Path

# --- Configuration ---
ASSETS_ROOT = "assets"
CDN_BASE_URL = "https://atomicflix.sfo3.cdn.digitaloceanspaces.com/podcasts"
BUCKET_NAME = "atomicflix"
BUCKET_BASE_PATH = "podcasts"
MAX_VIDEO_SIZE_MB = 800  # Trigger downscale if above this (e.g. 800MB)
ABORT_THRESHOLD_MB = 2000  # Abort if still above this after downscale

def parse_args():
    parser = argparse.ArgumentParser(description="Mass import podcasts from work directory.")
    parser.add_argument("--work-dir", default="work/temp", help="Directory to scan for mp4 files.")
    parser.add_argument("--series-id", required=True, help="Series ID (e.g. ogts).")
    parser.add_argument("--uploaded-dir", help="Directory to stage uploaded files. Defaults to work/<series-id>.")
    parser.add_argument("--done-dir", default="work/done", help="Directory to move processed files.")
    parser.add_argument("--error-dir", default="work/error", help="Directory for files with errors.")
    parser.add_argument("--limit", type=int, help="Limit number of files processed.")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without making changes.")
    parser.add_argument("--env", choices=["dev", "prod"], default="dev", help="Database environment to target.")
    return parser.parse_args()

def normalize_name(name):
    """Normalize filename: replace spaces with underscores, remove non-ASCII."""
    # Remove extension first if present
    name = os.path.splitext(name)[0]
    # Remove non-ASCII
    name = "".join(c for c in name if ord(c) < 128)
    # Replace spaces with underscores
    name = name.replace(' ', '_')
    # Remove characters illegal in Windows filenames
    name = re.sub(r'[\\/:*?"<>|]', '', name)
    return name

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
    """Extract frame at x seconds mark (Adjust "00:00:01") using ffmpeg."""
    try:
        cmd = [
            "ffmpeg", "-y", "-ss", "00:00:01", "-i", video_path,
            "-vframes", "1", "-q:v", "2", output_path
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"Error extracting thumbnail from {video_path}: {e}")
        return False

def downscale_video(filepath, error_dir, dry_run=False):
    """Downscale video to 720p if it exceeds size threshold. Returns True if OK, False if still too large."""
    if not os.path.exists(filepath):
        return True
    
    size_mb = os.path.getsize(filepath) / (1024 * 1024)
    if size_mb <= MAX_VIDEO_SIZE_MB:
        return True

    print(f"  File size ({size_mb:.1f} MB) exceeds threshold ({MAX_VIDEO_SIZE_MB} MB). Downscaling to 720p...")
    
    if dry_run:
        print(f"  [DRY-RUN] Would downscale {filepath}")
        return True

    temp_output = filepath + ".tmp.mp4"
    try:
        # Scale to 720p height, keep aspect ratio, ensure even width
        cmd = [
            "ffmpeg", "-y", "-i", filepath,
            "-vf", "scale=-2:720",
            "-c:v", "libx264", "-crf", "28", "-preset", "faster",
            "-c:a", "aac", "-b:a", "128k",
            temp_output
        ]
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        new_size_mb = os.path.getsize(temp_output) / (1024 * 1024)
        
        if new_size_mb > ABORT_THRESHOLD_MB:
            print(f"  CRITICAL: Downscaled file ({new_size_mb:.1f} MB) still exceeds abort threshold ({ABORT_THRESHOLD_MB} MB).")
            # Move both to error directory
            error_path_orig = Path(error_dir) / os.path.basename(filepath)
            error_path_down = Path(error_dir) / (os.path.basename(filepath) + ".downscaled.mp4")
            
            print(f"  Moving files to {error_dir} for manual inspection.")
            shutil.move(filepath, str(error_path_orig))
            shutil.move(temp_output, str(error_path_down))
            return False

        # Replace original file with the downscaled version
        os.replace(temp_output, filepath)
        print(f"  Downscaling complete. New size: {new_size_mb:.1f} MB")
        return True
    except Exception as e:
        print(f"  Error downscaling {filepath}: {e}")
        if os.path.exists(temp_output):
            os.remove(temp_output)
        return True 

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

def parse_filename(filename, series_id):
    """
    Extract metadata from filename.
    The description is the base filename minus the YouTube ID in brackets.
    The title contains the same string as description.
    """
    # Remove extension
    base_name = os.path.splitext(filename)[0]
    
    # Extract description: "Title [VideoID]" -> "Title"
    # Match everything before the last [something]
    match = re.search(r'(.*?)\s*\[[^\]]+\]$', base_name)
    if match:
        description = match.group(1).strip()
    else:
        description = base_name.strip()
        
    # Ensure description is ASCII-only
    description = "".join(c for c in description if ord(c) < 128).strip()
    
    # Human readable: replace underscores with spaces, capitalize each word, trim
    human_readable = description.replace('_', ' ')
    human_readable = " ".join(word.capitalize() for word in human_readable.split()).strip()
        
    return {
        "series_id": series_id,
        "title": human_readable,
        "description": human_readable
    }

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

def get_existing_chapters(env="dev"):
    """Get list of existing chapters from DB."""
    try:
        output = subprocess.check_output(["php", "scripts/get_chapters.php", env]).decode()
        data = json.loads(output)
        return data
    except Exception as e:
        print(f"Error getting existing chapters: {e}")
        return []

def main():
    # Handle Windows encoding issues for printing
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding='utf-8')
    
    args = parse_args()
    series_id = args.series_id
    uploaded_dir = args.uploaded_dir or f"work/{series_id}"
    done_dir = args.done_dir
    error_dir = args.error_dir
    
    chapters_data = get_existing_chapters(args.env)
    existing_ids = {(c["series_id"], c["id"]) for c in chapters_data}
    
    # Calculate starting number for this series
    series_nums = [int(c["number"]) for c in chapters_data if c["series_id"] == series_id and c.get("number") is not None]
    next_num = max(series_nums, default=0) + 1
    
    work_dir = Path(args.work_dir)
    if not work_dir.is_dir():
        print(f"Error: Work directory {work_dir} not found.")
        return

    # Ensure staging and done directories exist
    os.makedirs(uploaded_dir, exist_ok=True)
    os.makedirs(done_dir, exist_ok=True)
    os.makedirs(error_dir, exist_ok=True)

    # Scan for mp4 files, ignoring subdirectories
    files = sorted([f for f in os.listdir(work_dir) if f.lower().endswith(".mp4")])
    
    if args.limit:
        files = files[:args.limit]

    for filename in files:
        # Remove all non-ASCII characters and replace spaces with underscores
        clean_filename = "".join(c for c in filename if ord(c) < 128).replace(' ', '_')
        # Also remove illegal Windows characters for safety
        clean_filename = re.sub(r'[\\/:*?"<>|]', '', clean_filename)
        if clean_filename != filename:
            old_path = work_dir / filename
            new_path = work_dir / clean_filename
            if not args.dry_run:
                print(f"  Renaming {filename} -> {clean_filename}")
                if new_path.exists():
                    base, ext = os.path.splitext(clean_filename)
                    clean_filename = f"{base}_{get_short_id(filename)}{ext}"
                    new_path = work_dir / clean_filename
                try:
                    os.rename(old_path, new_path)
                    filename = clean_filename
                except Exception as e:
                    print(f"  Error renaming {old_path} to {new_path}: {e}")
            else:
                print(f"  [DRY-RUN] Would rename {filename} -> {clean_filename}")
                filename = clean_filename

        print(f"Processing: {filename}")
        
        meta = parse_filename(filename, series_id)
        num = next_num
        
        # Process file
        norm_name = normalize_name(filename)
        video_path = work_dir / filename
        
        # Downscale if the file is too large
        if not downscale_video(str(video_path), error_dir, args.dry_run):
            print(f"  Skipping {filename} - still too large after downscale.")
            continue
        
        runtime = get_video_runtime(str(video_path))
        
        # Assets (Thumbnails and Posters)
        asset_target = f"{series_id}/{norm_name}.jpg"
        asset_full_path = Path(ASSETS_ROOT) / "thumbnails" / asset_target
        
        if not args.dry_run:
            if not asset_full_path.exists():
                # Ensure directories exist
                asset_full_path.parent.mkdir(parents=True, exist_ok=True)
                (Path(ASSETS_ROOT) / "posters" / series_id).mkdir(parents=True, exist_ok=True)
                
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                    tmp_thumb = tmp.name
                if extract_thumbnail(str(video_path), tmp_thumb):
                    generate_assets(tmp_thumb, asset_target, args.dry_run)
                    os.unlink(tmp_thumb)
            else:
                print(f"  Assets already exist for {asset_target}, skipping generation.")
        else:
            print(f"  [DRY-RUN] Would process assets for {asset_target}")

        # Chapter data
        chapter_id = f"ch-{num}-{get_short_id(filename)}"
        
        # SKIP if already in DB
        if (series_id, chapter_id) in existing_ids:
            print(f"  Skipping {series_id}:{chapter_id} (already in DB)")
            continue

        chapter = {
            "id": chapter_id,
            "series_id": series_id,
            "number": num,
            "title": meta["title"],
            "description": meta["description"],
            "runtime": runtime,
            "thumbnail": f"assets/thumbnails/{series_id}/{norm_name}.jpg",
            "posterFrame": f"assets/posters/{series_id}/{norm_name}.jpg",
            "video": f"{CDN_BASE_URL}/{series_id}/{norm_name}.mp4",
            "airLabel": f"Episode {num}",
            "isPublished": True
        }

        # Insert
        if not args.dry_run:
            batch = {"chapters": [chapter]}
            if upsert_data(batch, args.env):
                next_num += 1
        else:
            print(f"  [DRY-RUN] Would insert chapter {series_id}:{chapter['id']}")
            next_num += 1

        # Upload
        cdn_key = f"{BUCKET_BASE_PATH}/{series_id}/{norm_name}.mp4"
        uploaded_path = Path(uploaded_dir) / f"{norm_name}.mp4"
        
        if not args.dry_run:
            print(f"  Staging file to {uploaded_path}")
            shutil.copy2(video_path, uploaded_path)
            
        if upload_to_cdn(str(uploaded_path), cdn_key, args.dry_run):
            # Move original to done
            done_path = Path(done_dir) / filename
            if not args.dry_run:
                print(f"  Moving {video_path} -> {done_path}")
                try:
                    if done_path.exists():
                        os.remove(done_path)
                    os.rename(video_path, done_path)
                except Exception as e:
                    print(f"  Error moving file to done: {e}")
            else:
                print(f"  [DRY-RUN] Would move {video_path} -> {done_path}")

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

#!/usr/bin/env python3
import os
import sys
import re
import json
import subprocess
import argparse
import tempfile
from pathlib import Path
import boto3
from boto3.s3.transfer import TransferConfig

# --- Configuration ---
WORK_DIR = "work"
ASSETS_ROOT = "assets"
BUCKET_NAME = "atomicflix"
BUCKET_BASE_PATH = "music"
CDN_BASE_URL = "https://atomicflix.sfo3.cdn.digitaloceanspaces.com/podcasts"

# Video Parameters (Customizable)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1080
VIDEO_CODEC = "libx264"
VIDEO_CRF = 23
VIDEO_PRESET = "medium"
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "192k"
PIX_FMT = "yuv420p"

# S3/CDN Configuration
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

def parse_args():
    parser = argparse.ArgumentParser(description="Import music and generate a static image video.")
    parser.add_argument("series", help="The ID of the series from the 'series' table.")
    parser.add_argument("image", help="The artwork to use for the episode.")
    parser.add_argument("audio", help="The name of the audio file (mp3 or wav).")
    parser.add_argument("--env", choices=["dev", "prod"], default="dev", help="Database environment to target.")
    parser.add_argument("--dry-run", action="store_true", help="Simulate actions without making changes.")
    return parser.parse_args()

def normalize_text(text):
    """Normalize for english (capitalized first letters, underscores to spaces)."""
    # Replace underscores with spaces
    text = text.replace('_', ' ')
    # Capitalized first letters (Title Case)
    return text.title()

def normalize_filename(name):
    """Normalize filename: replace spaces with underscores, remove non-ASCII."""
    name = Path(name).stem
    # Remove non-ASCII
    name = "".join(c for c in name if ord(c) < 128)
    # Replace spaces with underscores
    name = name.replace(' ', '_')
    # Remove characters illegal in Windows filenames
    name = re.sub(r'[\\/:*?"<>|]', '', name)
    return name

def get_next_chapter_number(series_id, env="dev"):
    """Get the next sequential number for the series."""
    try:
        output = subprocess.check_output(["php", "scripts/get_chapters.php", env]).decode()
        data = json.loads(output)
        # Filter by series_id and extract numbers
        nums = [int(c["number"]) for c in data if c["series_id"] == series_id and c.get("number") is not None]
        return max(nums, default=0) + 1
    except Exception as e:
        print(f"Warning: Could not fetch existing chapters: {e}")
        return 1

def generate_video(image_path, audio_path, output_path, dry_run=False):
    """Generate a video with a static image and audio, padded to 1x1."""
    # FFmpeg filter: scale to fit, pad to match 1x1 exactly
    vf = f"scale=w={VIDEO_WIDTH}:h={VIDEO_HEIGHT}:force_original_aspect_ratio=decrease,pad={VIDEO_WIDTH}:{VIDEO_HEIGHT}:(ow-iw)/2:(oh-ih)/2"
    
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(image_path),
        "-i", str(audio_path),
        "-c:v", VIDEO_CODEC, "-crf", str(VIDEO_CRF), "-preset", VIDEO_PRESET, "-tune", "stillimage",
        "-c:a", AUDIO_CODEC, "-b:a", AUDIO_BITRATE,
        "-pix_fmt", PIX_FMT,
        "-vf", vf,
        "-shortest",
        str(output_path)
    ]
    
    if dry_run:
        print(f"[DRY-RUN] Would run: {' '.join(cmd)}")
        return True
    
    print(f"Generating video: {output_path}...")
    try:
        subprocess.check_call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception as e:
        print(f"Error generating video: {e}")
        return False

def generate_assets(source_image, target_rel, dry_run=False):
    """Call scripts/gen.py to generate thumbnails and posters."""
    try:
        cmd = [sys.executable, "scripts/gen.py", "--source", str(source_image), "--target", target_rel]
        if dry_run:
            cmd.append("--dry-run")
        subprocess.check_call(cmd)
        return True
    except Exception as e:
        print(f"Error generating assets: {e}")
        return False

def upload_to_cdn(local_file, remote_key, dry_run=False):
    """Upload the generated video to S3."""
    if dry_run:
        print(f"[DRY-RUN] Would upload {local_file} to {remote_key}")
        return True
    
    print(f"Uploading {local_file} -> s3://{BUCKET_NAME}/{remote_key}")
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
        print("Upload complete.")
        return True
    except Exception as e:
        print(f"Error uploading to CDN: {e}")
        return False

def insert_chapter(chapter, env="dev"):
    """Call the PHP bridge to import chapter data."""
    with tempfile.NamedTemporaryFile(mode='w', suffix=".json", delete=False) as tmp:
        json.dump({"chapters": [chapter]}, tmp, indent=4)
        tmp_path = tmp.name
    
    try:
        cmd = ["php", "scripts/db_import.php", tmp_path, env]
        subprocess.check_call(cmd)
        return True
    except Exception as e:
        print(f"Error during database import: {e}")
        return False
    finally:
        os.unlink(tmp_path)

def get_video_runtime(filepath):
    """Extract runtime using ffprobe."""
    try:
        cmd = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(filepath)
        ]
        output = subprocess.check_output(cmd).decode().strip()
        duration = float(output)
        m, s = divmod(int(duration), 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        else:
            return f"{m:02d}:{s:02d}"
    except:
        return "00:00"

import hashlib

def get_short_id(text):
    """Generate a short unique ID."""
    return hashlib.md5(text.encode()).hexdigest()[:8]

def main():
    args = parse_args()
    
    audio_path = Path(args.audio)
    image_path = Path(args.image)
    
    if not audio_path.exists():
        print(f"Error: Audio file not found: {audio_path}")
        sys.exit(1)
    if not image_path.exists():
        print(f"Error: Image file not found: {image_path}")
        sys.exit(1)
        
    series_id = args.series
    
    # Title normalization
    base_name = audio_path.stem
    title = normalize_text(base_name)
    
    # File normalization for paths
    norm_name = normalize_filename(base_name)
    
    # Ensure work directory exists
    os.makedirs(WORK_DIR, exist_ok=True)
    
    # 1. Create video file in work directory
    # Same name as audio file with .mp4 extension, sanitized
    output_video_path = Path(WORK_DIR) / f"{norm_name}.mp4"
    
    video_exists = output_video_path.exists()
    if not video_exists:
        if not generate_video(image_path, audio_path, output_video_path, args.dry_run):
            sys.exit(1)
    else:
        print(f"Video already exists locally: {output_video_path}. Skipping generation.")
    
    # 2. Generate assets using gen.py
    asset_target = f"{series_id}/{norm_name}.jpg"
    generate_assets(image_path, asset_target, args.dry_run)
    
    # 3. Prepare chapter data
    num = get_next_chapter_number(series_id, args.env)
    runtime = get_video_runtime(output_video_path)
    
    # Sequential Track ID with hash to ensure uniqueness and prevent overwrites
    chapter_id = f"{series_id}-{num}-{get_short_id(norm_name)}"
    
    chapter = {
        "id": chapter_id,
        "series_id": series_id,
        "number": num,
        "title": title,
        "description": title,
        "runtime": runtime,
        "thumbnail": f"assets/thumbnails/{series_id}/{norm_name}.jpg",
        "posterFrame": f"assets/posters/{series_id}/{norm_name}.jpg",
        "video": f"{CDN_BASE_URL}/{series_id}/{norm_name}.mp4",
        "airLabel": f"Track {num}",
        "isPublished": True,
        "playbackSpeed": 1.0
    }
    
    # 4. Insert record to database
    if not args.dry_run:
        insert_chapter(chapter, args.env)
    else:
        print(f"[DRY-RUN] Would insert chapter: {json.dumps(chapter, indent=2)}")
        
    # 5. Upload to S3
    cdn_key = f"{BUCKET_BASE_PATH}/{series_id}/{norm_name}.mp4"
    if not video_exists:
        upload_to_cdn(output_video_path, cdn_key, args.dry_run)
    else:
        print(f"Skipping S3 upload because video already exists in work directory.")

if __name__ == "__main__":
    main()

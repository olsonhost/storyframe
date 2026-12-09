#!/usr/bin/env python3
"""
mp4_to_img.py

A CLI script to download an MP4 from a URL or use local files/wildcards, and export frames as images.
Requires FFmpeg and FFprobe to be installed and available in the system PATH.

Usage:
  python scripts/mp4_to_img.py <url or local file or wildcard> [options]
"""

import argparse
import glob
import os
import random
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import urlparse


def is_url(string):
    """
    Check if a string is a URL.
    """
    try:
        parsed = urlparse(string)
        return bool(parsed.scheme and parsed.netloc)
    except Exception:
        return False


def parse_args():
    parser = argparse.ArgumentParser(
        description="Download an MP4 from a URL or use a local file, and export frames as images."
    )
    parser.add_argument(
        "inputs", nargs="+", help="The URL(s) or local file(s)/wildcard(s) to process."
    )
    parser.add_argument(
        "--number", "-n",
        type=int,
        default=3,
        help="Number of frames to output. Default: 3.",
    )
    parser.add_argument(
        "--output-dir", "-o",
        default=".",
        help="Directory to save the resulting images. Default: current directory.",
    )
    parser.add_argument(
        "--filename", "-f",
        default="capture",
        help="Base filename for the output images. Default: 'capture'.",
    )
    parser.add_argument(
        "--start", "-s",
        type=float,
        default=0.0,
        help="Number of seconds into the video to start capturing. Default: 0.",
    )
    parser.add_argument(
        "--interval", "-i",
        type=float,
        default=1.0,
        help="Interval in seconds between each capture. Default: 1 second. Ignored if --random is used.",
    )
    parser.add_argument(
        "--random", "-r",
        action="store_true",
        help="Pick random points in the video for each capture (after the --start location).",
    )
    parser.add_argument(
        "--keep-mp4",
        action="store_true",
        help="Whether to keep the downloaded MP4 file after processing (only applies to URLs).",
    )
    return parser.parse_args()


def get_base_filename(url):
    """
    Extract the base filename from the URL, ignoring query parameters.
    """
    path = urlparse(url).path
    filename = Path(path).stem
    if not filename:
        filename = "downloaded_video"
    return filename


def download_file(url, target_path):
    """
    Download a file from a URL to a target local path.
    """
    print(f"Downloading: {url}")
    try:
        urllib.request.urlretrieve(url, target_path)
        print(f"Downloaded to: {target_path}")
    except Exception as e:
        print(f"ERROR: Failed to download file: {e}", file=sys.stderr)
        sys.exit(1)


def get_video_duration(input_path):
    """
    Get the duration of a video file using ffprobe.
    """
    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(input_path)
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        duration_str = result.stdout.strip()
        if not duration_str or duration_str == "N/A":
            return None
        return float(duration_str)
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError):
        return None


def extract_frame(input_path, output_path, timestamp):
    """
    Extract a single frame at a specific timestamp using FFmpeg.
    """
    # Using -ss BEFORE -i is much faster for seeking
    command = [
        "ffmpeg",
        "-ss", str(timestamp),
        "-i", str(input_path),
        "-frames:v", "1",
        "-q:v", "2",
        "-y",
        str(output_path)
    ]
    try:
        subprocess.run(command, capture_output=True, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR: FFmpeg frame extraction failed at {timestamp}s: {e.stderr.decode()}", file=sys.stderr)
        return False


def main():
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Check for ffmpeg and ffprobe
    for tool in ["ffmpeg", "ffprobe"]:
        try:
            subprocess.run([tool, "-version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print(f"ERROR: '{tool}' not found. Please ensure FFmpeg is installed and in your PATH.", file=sys.stderr)
            sys.exit(1)

    all_success = True

    # Process each input
    sources = []
    seen = set()
    for input_str in args.inputs:
        if is_url(input_str):
            if input_str not in seen:
                sources.append(input_str)
                seen.add(input_str)
        else:
            matches = glob.glob(input_str, recursive=True)
            if not matches:
                if "*" not in input_str and "?" not in input_str:
                    print(f"WARNING: File not found: {input_str}", file=sys.stderr)
                else:
                    print(f"WARNING: No files found matching: {input_str}", file=sys.stderr)
            for match in matches:
                abs_path = str(Path(match).resolve())
                if abs_path not in seen:
                    sources.append(match)
                    seen.add(abs_path)

    if not sources:
        print("ERROR: No valid inputs provided.", file=sys.stderr)
        sys.exit(1)

    total_requested = len(sources) * args.number
    current_numbered_index = None

    for source in sources:
        is_source_url = is_url(source)
        if is_source_url:
            base_filename = get_base_filename(source)
            video_path = output_dir / f"{base_filename}.mp4"
            download_file(source, video_path)
        else:
            video_path = Path(source)
            if not video_path.is_file():
                continue
            base_filename = video_path.stem

        duration = get_video_duration(video_path)
        if duration is None:
            print(f"ERROR: Could not determine duration for {video_path}. Skipping.", file=sys.stderr)
            all_success = False
            if is_source_url and not args.keep_mp4 and video_path.exists():
                os.remove(video_path)
            continue

        if args.start >= duration:
            print(f"ERROR: Start time ({args.start}s) is beyond video duration ({duration}s) for {video_path}.", file=sys.stderr)
            all_success = False
            if is_source_url and not args.keep_mp4 and video_path.exists():
                os.remove(video_path)
            continue

        # Calculate timestamps
        timestamps = []
        if args.random:
            for _ in range(args.number):
                timestamps.append(random.uniform(args.start, duration))
        else:
            for i in range(args.number):
                ts = args.start + (i * args.interval)
                if ts < duration:
                    timestamps.append(ts)
                else:
                    break
        
        # Sort timestamps for better performance (seeking forward is generally better, 
        # though with -ss before -i it doesn't matter much)
        timestamps.sort()

        print(f"Extracting {len(timestamps)} frames from {video_path}...")
        
        file_success = True
        for ts in timestamps:
            if total_requested == 1:
                # Rule: Output a single image to "capture.jpg"
                img_path = output_dir / f"{args.filename}.jpg"
                if img_path.exists():
                    # Rule: Don't overwrite. Increment until doesn't exist.
                    idx = 1
                    while True:
                        img_path = output_dir / f"{args.filename}{idx}.jpg"
                        if not img_path.exists():
                            break
                        idx += 1
            else:
                # Rule: Output multiple images to "capture1.jpg", "capture2.jpg", etc.
                if current_numbered_index is None:
                    # Find starting number that doesn't exist
                    current_numbered_index = 1
                    while True:
                        img_path = output_dir / f"{args.filename}{current_numbered_index}.jpg"
                        if not img_path.exists():
                            break
                        current_numbered_index += 1
                
                img_path = output_dir / f"{args.filename}{current_numbered_index}.jpg"
                current_numbered_index += 1
            
            # Ensure directories exist for the output path
            img_path.parent.mkdir(parents=True, exist_ok=True)

            success = extract_frame(video_path, img_path, ts)
            if success:
                print(f"  Extracted frame at {ts:.2f}s to {img_path}")
            else:
                file_success = False

        if not file_success:
            all_success = False

        # Cleanup
        if is_source_url and not args.keep_mp4 and video_path.exists():
            os.remove(video_path)
            print(f"Cleaned up temporary file: {video_path}")

    if all_success:
        print("\nAll done!")
    else:
        print("\nProcess failed for one or more files.")
        sys.exit(1)


if __name__ == "__main__":
    main()

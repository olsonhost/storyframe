#!/usr/bin/env python3
"""
mp4_to_mp3.py

A CLI script to download an MP4 from a URL or convert local files to MP3 with the same base filename.
Requires FFmpeg to be installed and available in the system PATH.

Usage:
  python scripts/mp4_to_mp3.py <url or local file or wildcard> [--output-dir <dir>]
"""

import argparse
import glob
import os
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
        description="Download an MP4 from a URL or use a local file, and convert it to an MP3."
    )
    parser.add_argument(
        "inputs", nargs="+", help="The URL(s) or local file(s)/wildcard(s) to convert."
    )
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Directory to save the resulting MP3 file. Default: current directory.",
    )
    parser.add_argument(
        "--keep-mp4",
        action="store_true",
        help="Whether to keep the downloaded MP4 file after conversion (only applies to URLs).",
    )
    return parser.parse_args()


def get_base_filename(url):
    """
    Extract the base filename from the URL, ignoring query parameters.
    """
    path = urlparse(url).path
    filename = Path(path).stem
    if not filename:
        # Fallback if the URL doesn't have a clear filename in the path
        filename = "downloaded_audio"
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


def convert_to_mp3(input_path, output_path):
    """
    Convert an MP4 file to MP3 using FFmpeg.
    """
    print(f"Converting to MP3: {output_path}")
    
    # Check if ffmpeg is available
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(
            "ERROR: 'ffmpeg' not found. Please ensure FFmpeg is installed and in your PATH.",
            file=sys.stderr,
        )
        return False

    command = [
        "ffmpeg",
        "-i", str(input_path),
        "-vn",          # Disable video
        "-acodec", "libmp3lame",
        "-ab", "192k",  # Audio bitrate
        "-y",           # Overwrite output file if it exists
        str(output_path)
    ]

    try:
        subprocess.run(command, check=True, capture_output=True)
        print(f"Successfully converted to MP3: {output_path}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR: FFmpeg conversion failed: {e.stderr.decode()}", file=sys.stderr)
        return False


def main():
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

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
            # Local file or wildcard
            matches = glob.glob(input_str, recursive=True)
            if not matches:
                if "*" not in input_str and "?" not in input_str:
                    print(f"WARNING: File not found: {input_str}", file=sys.stderr)
                else:
                    print(
                        f"WARNING: No files found matching: {input_str}", file=sys.stderr
                    )
            for match in matches:
                # Deduplicate local files by absolute path
                abs_path = str(Path(match).resolve())
                if abs_path not in seen:
                    sources.append(match)
                    seen.add(abs_path)

    if not sources:
        print("ERROR: No valid inputs provided.", file=sys.stderr)
        sys.exit(1)

    for source in sources:
        success = False
        if is_url(source):
            base_filename = get_base_filename(source)
            mp4_path = output_dir / f"{base_filename}.mp4"
            mp3_path = output_dir / f"{base_filename}.mp3"

            download_file(source, mp4_path)
            success = convert_to_mp3(mp4_path, mp3_path)

            if not args.keep_mp4 and mp4_path.exists():
                os.remove(mp4_path)
                print(f"Cleaned up temporary file: {mp4_path}")
        else:
            input_path = Path(source)
            if not input_path.is_file():
                continue

            base_filename = input_path.stem
            mp3_path = output_dir / f"{base_filename}.mp3"

            # Avoid overwriting the input if it's already an MP3 in the same location
            if input_path.resolve() == mp3_path.resolve():
                print(f"SKIP: Input and output are the same file: {input_path}")
                continue

            success = convert_to_mp3(input_path, mp3_path)

        if not success:
            all_success = False

    if all_success:
        print("\nAll done!")
    else:
        print("\nProcess failed for one or more files.")
        sys.exit(1)


if __name__ == "__main__":
    main()

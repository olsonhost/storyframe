#!/usr/bin/env python3
"""Upload a >5 GB file to DigitalOcean Spaces using multipart transfer."""

import argparse
import os
import boto3
from boto3.s3.transfer import TransferConfig

# ---- Configuration ----
SPACE_ENDPOINT = os.getenv("SPACE_ENDPOINT", "https://sfo3.digitaloceanspaces.com")
DEFAULT_BUCKET_NAME = "atomicflix"

# Load credentials from environment variables (See moo)
SPACE_KEY   = os.getenv("SPACE_KEY")
SPACE_SECRET = os.getenv("SPACE_SECRET")
SPACE_REGION = os.getenv("SPACE_REGION", "sfo3")

# ---- Boto3 client ----
s3 = boto3.client(
    "s3",
    endpoint_url=SPACE_ENDPOINT,
    region_name=SPACE_REGION,
    aws_access_key_id=SPACE_KEY,
    aws_secret_access_key=SPACE_SECRET,
)

# ---- Multipart upload config ----
# Boto3 will automatically split the file into a series of parts.
# You can tweak the thresholds if you want more fine‑grained control.
config = TransferConfig(
    multipart_threshold=5 * 1024 * 1024 * 1024,      # 5 GB – start multipart
    max_concurrency=10,                             # parallel threads
    multipart_chunksize=5 * 1024 * 1024 * 1024,      # size of each part
    use_threads=True,
)

def parse_args():
    parser = argparse.ArgumentParser(
        description="Upload a file to DigitalOcean Spaces."
    )
    parser.add_argument("object_key", help="Destination key inside the bucket.")
    parser.add_argument("local_file", help="Local file path (Windows paths are supported).")
    parser.add_argument(
        "--bucket-name",
        default=DEFAULT_BUCKET_NAME,
        help=f"Bucket name (default: {DEFAULT_BUCKET_NAME}).",
    )
    parser.add_argument("--skip-existing", action="store_true", help="Skip upload if file exists.")
    return parser.parse_args()


def main():
    import sys
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding='utf-8')
        except AttributeError:
            # Older Python versions
            pass
            
    args = parse_args()
    local_file = os.path.normpath(args.local_file)

    if args.skip_existing:
        try:
            s3.head_object(Bucket=args.bucket_name, Key=args.object_key)
            print(f"Skipping {args.object_key} (already exists)")
            return
        except:
            pass

    print(f"Uploading {local_file} → s3://{args.bucket_name}/{args.object_key}")

    # ---- Execute the transfer ----
    s3.upload_file(
        Filename=local_file,
        Bucket=args.bucket_name,
        Key=args.object_key,
        Config=config,
        ExtraArgs={
            "ACL": "public-read",
            "ContentType": "video/mp4",
        }
    )

    print("Upload complete.")


if __name__ == "__main__":
    main()

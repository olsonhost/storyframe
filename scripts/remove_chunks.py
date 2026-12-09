#!/usr/bin/env python3
import os
import re
import shutil
import sys
from pathlib import Path

def main():
    # Use command line argument if provided, otherwise ask
    if len(sys.argv) > 1:
        filename = sys.argv[1]
    else:
        filename = input("Enter the markdown filename (e.g., ep2.md): ").strip()

    if not filename:
        print("No filename provided. Exiting.")
        return

    # Assume the directory is text/lorelei/book
    base_dir = Path("text/lorelei/book")
    file_path = base_dir / filename

    if not file_path.exists():
        print(f"Error: File not found at {file_path}")
        return

    # Create a .bak backup file before processing
    bak_path = file_path.with_suffix(file_path.suffix + ".bak")
    try:
        shutil.copy2(file_path, bak_path)
        print(f"Backup created at {bak_path}")
    except Exception as e:
        print(f"Error creating backup: {e}")
        return

    # Process the file
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Remove chunking HTML comments: <!-- chunk: ... -->
        # Using a pattern similar to generate_audiobook.py
        pattern = r'<!-- chunk: .*? -->'
        
        # Replace the pattern.
        new_content = re.sub(pattern, "", content)
        
        # Clean up potential extra newlines left by removal
        # We look for more than 2 newlines and collapse them to 2
        new_content = re.sub(r'\n{3,}', '\n\n', new_content)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(new_content.strip() + "\n")

        print(f"Successfully removed chunk comments from {file_path}")

    except Exception as e:
        print(f"Error processing file: {e}")

if __name__ == "__main__":
    main()

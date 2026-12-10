import argparse
import sys
import json
import os
from .importer import import_project
from .database import get_connection

def main():
    parser = argparse.ArgumentParser(prog='python -m storyframe')
    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Import command
    import_parser = subparsers.add_parser('import', help='Import source material')
    import_parser.add_argument('project', help='Project slug')
    import_parser.add_argument('--dry-run', action='store_true', help='Perform no database writes')
    import_parser.add_argument('--verify', action='store_true', help='Verify existing records')

    # Status command
    status_parser = subparsers.add_parser('status', help='Project inventory report')
    status_parser.add_argument('project', help='Project slug')

    args = parser.parse_args()

    if args.command == 'import':
        handle_import(args)
    elif args.command == 'status':
        handle_status(args)
    else:
        parser.print_help()

def handle_import(args):
    print(f"Importing project '{args.project}'...")
    if args.dry_run:
        print("(Dry run mode enabled)")
    if args.verify:
        print("(Verification mode enabled)")

    result = import_project(args.project, dry_run=args.dry_run, verify_only=args.verify)

    if result.errors:
        print("\nErrors encountered:")
        for err in result.errors:
            print(f"  - {err}")
        sys.exit(1)

    print(f"\nImport Summary for '{args.project}':")
    print(f"  - New books: {len(result.new_books)}")
    for b in result.new_books:
        print(f"    + {b['slug']} ({b['title']})")
        
    print(f"  - Unchanged books: {len(result.unchanged_books)}")
    
    if result.changed_books:
        print(f"  - Changed books detected: {len(result.changed_books)}")
        for b in result.changed_books:
            print(f"    ! {b['slug']}: {', '.join(b['changes'])}")

    if not args.dry_run and not args.verify:
        print("\nDatabase updated successfully.")

def handle_status(args):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM projects WHERE slug = %s", (args.project,))
        project = cursor.fetchone()
        if not project:
            print(f"Project '{args.project}' not found.")
            sys.exit(1)

        cursor.execute("SELECT * FROM books WHERE project_id = %s ORDER BY sequence_number", (project['id'],))
        books = cursor.fetchall()

        print(f"Project: {project['name']} ({project['slug']})")
        print(f"Status: {len(books)} books registered.\n")

        total_words = 0
        total_duration_ms = 0
        total_size_bytes = 0

        print(f"{'Seq':<4} {'Slug':<15} {'Title':<25} {'Words':>8} {'Duration':>10} {'Status'}")
        print("-" * 75)
        for b in books:
            duration_sec = b['audio_duration_ms'] / 1000
            h = int(duration_sec // 3600)
            m = int((duration_sec % 3600) // 60)
            s = int(duration_sec % 60)
            duration_str = f"{h:02}:{m:02}:{s:02}"
            
            print(f"{b['sequence_number']:<4} {b['slug']:<15} {b[ 'title']:<25} {b['word_count']:>8,} {duration_str:>10} Registered")
            
            total_words += b['word_count']
            total_duration_ms += b['audio_duration_ms']
            
            # Extract file size from metadata if available
            if b['metadata_json']:
                meta = json.loads(b['metadata_json'])
                total_size_bytes += meta.get('manuscript', {}).get('size_bytes', 0)
                total_size_bytes += meta.get('audio', {}).get('size_bytes', 0)

        total_sec = total_duration_ms / 1000
        th = int(total_sec // 3600)
        tm = int((total_sec % 3600) // 60)
        ts = int(total_sec % 60)
        
        print("-" * 75)
        print(f"{'TOTAL':<45} {total_words:>8,} {th:02}:{tm:02}:{ts:02}")
        print(f"Total Source Size: {total_size_bytes / (1024*1024):.2f} MB")

        # Image planning estimates
        print("\nIllustrative Image Requirements (Estimates):")
        for avg_sec in [10, 15, 20, 25, 30]:
            count = int((total_sec + avg_sec - 1) // avg_sec)
            print(f"  - @ {avg_sec}s average: {count} images")

    finally:
        conn.close()

if __name__ == '__main__':
    main()

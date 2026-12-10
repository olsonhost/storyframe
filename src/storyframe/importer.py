import os
import json
from .database import get_connection
from .manifest import load_manifest, ManifestError
from .inspector import inspect_manuscript, inspect_audio

class ImportResult:
    def __init__(self):
        self.new_books = []
        self.unchanged_books = []
        self.changed_books = []
        self.errors = []
        self.warnings = []

    def has_errors(self):
        return len(self.errors) > 0

def import_project(project_slug, dry_run=False, verify_only=False):
    result = ImportResult()
    
    try:
        manifest = load_manifest(project_slug)
    except ManifestError as e:
        result.errors.append(str(e))
        return result

    project_dir = os.path.join('projects', project_slug)
    
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        
        # 1. Verify project exists
        cursor.execute("SELECT id FROM projects WHERE slug = %s", (project_slug,))
        project_row = cursor.fetchone()
        if not project_row:
            result.errors.append(f"Project '{project_slug}' not found in database.")
            return result
        project_id = project_row['id']
        
        # 2. Inspect all books in manifest
        processed_books = []
        for book_entry in manifest['books']:
            book_slug = book_entry['slug']
            
            manuscript_path = os.path.join(project_dir, book_entry['manuscript'])
            audio_path = os.path.join(project_dir, book_entry['audio'])
            
            if not os.path.isfile(manuscript_path):
                result.errors.append(f"Manuscript file not found: {manuscript_path}")
                continue
            if not os.path.isfile(audio_path):
                result.errors.append(f"Audio file not found: {audio_path}")
                continue
                
            try:
                ms_meta = inspect_manuscript(manuscript_path, project_dir)
                au_meta = inspect_audio(audio_path, project_dir)
            except Exception as e:
                result.errors.append(f"Error inspecting {book_slug}: {e}")
                continue
                
            book_data = {
                'project_id': project_id,
                'slug': book_slug,
                'sequence_number': book_entry['sequence'],
                'title': book_entry['title'],
                'description': book_entry.get('description', ''),
                'manuscript_path': ms_meta['relative_path'],
                'manuscript_checksum': ms_meta['checksum'],
                'audio_path': au_meta['relative_path'],
                'audio_checksum': au_meta['checksum'],
                'audio_duration_ms': au_meta['duration_ms'],
                'word_count': ms_meta['word_count'],
                'language': manifest['project']['language'],
                'metadata_json': json.dumps({
                    'import_schema_version': 1,
                    'manuscript': ms_meta,
                    'audio': au_meta
                })
            }
            processed_books.append(book_data)
            
        if result.has_errors():
            return result
            
        # 3. Compare with database
        for book_data in processed_books:
            cursor.execute(
                "SELECT * FROM books WHERE project_id = %s AND slug = %s", 
                (project_id, book_data['slug'])
            )
            existing = cursor.fetchone()
            
            if existing:
                changes = []
                if existing['manuscript_checksum'] != book_data['manuscript_checksum']:
                    changes.append(f"manuscript changed ({existing['manuscript_checksum'][:8]} -> {book_data['manuscript_checksum'][:8]})")
                if existing['audio_checksum'] != book_data['audio_checksum']:
                    changes.append(f"audio changed ({existing['audio_checksum'][:8]} -> {book_data['audio_checksum'][:8]})")
                
                if not changes:
                    # Check other fields if needed, but checksums are primary
                    if (existing['sequence_number'] != book_data['sequence_number'] or 
                        existing['title'] != book_data['title']):
                        changes.append("metadata changed")
                
                if changes:
                    result.changed_books.append({'slug': book_data['slug'], 'changes': changes})
                else:
                    result.unchanged_books.append(book_data['slug'])
            else:
                result.new_books.append(book_data)
                
        # 4. Perform updates
        if not dry_run and not verify_only:
            if result.changed_books:
                # Prompt says: "it is acceptable to refuse changed-source updates entirely"
                result.errors.append("Refusing to update books with changed sources. Manual review required.")
                return result
                
            for book_data in result.new_books:
                cols = ', '.join(book_data.keys())
                placeholders = ', '.join(['%s'] * len(book_data))
                sql = f"INSERT INTO books ({cols}) VALUES ({placeholders})"
                cursor.execute(sql, list(book_data.values()))
            
            conn.commit()
            
    finally:
        conn.close()
        
    return result

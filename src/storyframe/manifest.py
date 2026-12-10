import yaml
import os

class ManifestError(Exception):
    pass

def load_manifest(project_slug):
    manifest_path = os.path.join('projects', project_slug, 'project.yaml')
    if not os.path.exists(manifest_path):
        raise ManifestError(f"Manifest not found: {manifest_path}")
    
    with open(manifest_path, 'r', encoding='utf-8') as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ManifestError(f"Error parsing YAML: {e}")
            
    validate_manifest(data, project_slug)
    return data

def validate_manifest(data, expected_slug):
    if not data:
        raise ManifestError("Manifest is empty")
    
    if data.get('manifest_version') != 1:
        raise ManifestError(f"Unsupported manifest version: {data.get('manifest_version')}")
        
    project = data.get('project')
    if not project:
        raise ManifestError("Missing 'project' section")
        
    if project.get('slug') != expected_slug:
        raise ManifestError(f"Project slug mismatch: expected '{expected_slug}', got '{project.get('slug')}'")
        
    required_project_fields = ['name', 'language']
    for field in required_project_fields:
        if not project.get(field):
            raise ManifestError(f"Missing required project field: {field}")
            
    books = data.get('books')
    if not books:
        raise ManifestError("Missing 'books' section")
        
    seen_sequences = set()
    seen_slugs = set()
    
    for i, book in enumerate(books):
        idx = i + 1
        seq = book.get('sequence')
        slug = book.get('slug')
        
        if not seq:
            raise ManifestError(f"Book {idx} missing 'sequence'")
        if not slug:
            raise ManifestError(f"Book {idx} missing 'slug'")
        if not book.get('title'):
            raise ManifestError(f"Book {idx} missing 'title'")
        if not book.get('manuscript'):
            raise ManifestError(f"Book {idx} missing 'manuscript' path")
        if not book.get('audio'):
            raise ManifestError(f"Book {idx} missing 'audio' path")
            
        if seq in seen_sequences:
            raise ManifestError(f"Duplicate sequence number: {seq}")
        if slug in seen_slugs:
            raise ManifestError(f"Duplicate book slug: {slug}")
            
        seen_sequences.add(seq)
        seen_slugs.add(slug)

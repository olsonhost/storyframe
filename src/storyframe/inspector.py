import hashlib
import os
import json
import subprocess
import datetime
import re

def get_sha256(file_path):
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def get_file_metadata(file_path, base_dir):
    stats = os.stat(file_path)
    return {
        'relative_path': os.path.relpath(file_path, base_dir).replace('\\', '/'),
        'size_bytes': stats.st_size,
        'checksum': get_sha256(file_path),
        'modified_at_utc': datetime.datetime.fromtimestamp(stats.st_mtime, datetime.timezone.utc).isoformat()
    }

def inspect_manuscript(file_path, base_dir):
    metadata = get_file_metadata(file_path, base_dir)
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Deterministic word count: split by whitespace and filter out empty strings
    words = re.findall(r'\w+', content)
    word_count = len(words)
    char_count = len(content)
    
    metadata.update({
        'format': os.path.splitext(file_path)[1].lstrip('.').lower(),
        'encoding': 'utf-8',
        'word_count': word_count,
        'character_count': char_count
    })
    
    return metadata

def inspect_audio(file_path, base_dir):
    metadata = get_file_metadata(file_path, base_dir)
    
    cmd = [
        'ffprobe', 
        '-v', 'quiet', 
        '-print_format', 'json', 
        '-show_format', 
        '-show_streams', 
        file_path
    ]
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {file_path}: {result.stderr}")
        
    probe_data = json.loads(result.stdout)
    
    format_info = probe_data.get('format', {})
    streams = probe_data.get('streams', [])
    
    audio_stream = next((s for s in streams if s.get('codec_type') == 'audio'), None)
    if not audio_stream:
        raise ValueError(f"No audio stream found in {file_path}")
        
    duration_sec = float(format_info.get('duration', 0))
    duration_ms = int(duration_sec * 1000)
    
    if duration_ms <= 0:
        raise ValueError(f"Invalid duration for {file_path}: {duration_ms}ms")

    metadata.update({
        'duration_ms': duration_ms,
        'codec': audio_stream.get('codec_name'),
        'container': format_info.get('format_name'),
        'sample_rate': int(audio_stream.get('sample_rate', 0)),
        'channels': int(audio_stream.get('channels', 0)),
        'bitrate': int(format_info.get('bit_rate', 0)),
        'probe_data': probe_data, # Store full probe for metadata_json
        'tags': format_info.get('tags', {})
    })
    
    return metadata

#!/usr/bin/env python3
import os
import sys
import argparse
import requests
import subprocess
import re
import time
import hashlib
import shutil
import yaml
from pathlib import Path
from dotenv import load_dotenv

# python scripts/generate_audiobook.py --voice s6U9BTPmhNGeAfGdcn5K --model eleven_v3 text\lorelei\book\ep1.md
# python scripts/generate_audiobook.py --list-voices --model eleven_multilingual_v3
# python scripts/generate_audiobook.py --voice s6U9BTPmhNGeAfGdcn5K --model eleven_v3 --all --output text\lorelei\book\ep1.mp3 text\lorelei\book\ep1.md
# Terry  <!-- s6U9BTPmhNGeAfGdcn5K -->
# Load .env from project root
# The script is in /scripts, so root is one level up
PROJECT_ROOT = Path(__file__).parent.parent
dotenv_path = PROJECT_ROOT / '.env'
load_dotenv(dotenv_path)

API_KEY = os.getenv('API_KEY')
# Common ElevenLabs Voices:
# Rachel: 21m00Tcm4TthDqHBGEcd
# Adam: pNInz6ovKfDAlq0Mh65e
# Antoni: ErXwHard5p3ONqH64hR0
DEFAULT_VOICE_ID = "Xb7hH8MSUJpSbSDYk0k2" 

def clean_markdown(text):
    """Simple cleanup of markdown symbols to improve TTS output."""
    # Remove noAudioBook sections
    text = re.sub(r'<!-- noAudioBook -->.*?(?:<!-- endNoAudioBook -->|$)', '', text, flags=re.DOTALL)
    # Remove chunk comments
    text = re.sub(r'<!-- chunk: .*? -->', '', text)
    # Remove music comments
    text = re.sub(r'<!-- endOfPlay: .*? -->', '', text)
    # Remove horizontal rules (dashes or asterisks)
    text = re.sub(r'^[-\*]+\s*$', '', text, flags=re.MULTILINE)
    # Remove header symbols but keep the text
    text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
    # Remove bold/italic markers
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'__([^_]+)__', r'\1', text)
    text = re.sub(r'_([^_]+)_', r'\1', text)
    return text.strip()

def chunk_text(text, max_chars=4000):
    """
    Splits text into chunks of max_chars, trying to split at sentence or paragraph boundaries.
    """
    chunks = []
    while text:
        if len(text) <= max_chars:
            chunks.append(text)
            break
        
        # Try to find a good split point
        # Priority: Paragraph > Sentence > Space > Hard cut
        split_pos = text.rfind('\n\n', 0, max_chars)
        if split_pos == -1 or split_pos < max_chars // 2:
            split_pos = text.rfind('\n', 0, max_chars)
        if split_pos == -1 or split_pos < max_chars // 2:
            split_pos = text.rfind('. ', 0, max_chars)
        if split_pos == -1 or split_pos < max_chars // 2:
            split_pos = text.rfind(' ', 0, max_chars)
        if split_pos == -1:
            split_pos = max_chars
        
        chunks.append(text[:split_pos].strip())
        text = text[split_pos:].strip()
    return chunks

def get_chunks_from_markdown(text):
    """
    Extracts chunks defined by <!-- chunk: chunk_XXXX --> comments and splits by endOfPlay tags.
    Returns a list of dicts with 'name', 'content', and 'music_end'.
    """
    # Pattern: <!-- chunk: (chunk_\d{4}) -->
    pattern = r'<!-- chunk: (chunk_\d{4}) -->'
    parts = re.split(pattern, text)
    
    if len(parts) < 3:
        return []
    
    all_segments = []
    # Skip pre-text (index 0)
    for i in range(1, len(parts), 2):
        name = parts[i]
        content = parts[i+1].strip()
        
        # Split content by endOfPlay tags
        sub_parts = re.split(r'(<!-- endOfPlay: .*? -->)', content)
        for j in range(0, len(sub_parts), 2):
            segment_text = sub_parts[j].strip()
            
            if segment_text:
                # Use a unique name if split
                seg_name = f"{name}_{j//2}" if len(sub_parts) > 2 else name
                all_segments.append({'name': seg_name, 'content': segment_text, 'music_end': None})
            
            # Check if there's an endOfPlay tag after this text
            if j + 1 < len(sub_parts):
                tag = sub_parts[j+1]
                music_match = re.search(r'<!-- endOfPlay: (.*?) -->', tag)
                if music_match and all_segments:
                    all_segments[-1]['music_end'] = music_match.group(1).strip()
        
    return all_segments

def preprocess_markdown(file_path, chunk_size=4000):
    """
    Checks if markdown file has chunk comments. If not, inserts them.
    Uses rotate_file for backup.
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if '<!-- chunk: chunk_0000 -->' in content:
        return False # Already pre-processed
    
    print(f"Pre-processing {file_path} to insert chunk comments...")
    
    # Split text into chunks using the existing logic
    raw_chunks = chunk_text(content, max_chars=chunk_size)
    
    new_content = ""
    for i, chunk in enumerate(raw_chunks):
        new_content += f"<!-- chunk: chunk_{i:04d} -->\n\n{chunk}\n\n"
    
    # Backup existing file
    rotate_file(str(file_path))
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content.strip())
    
    return True

def rotate_file(filename):
    """
    Implements numbered backup rotation for the output file.
    If filename exists, it is renamed to filename.1.
    Existing backups are shifted: .1 -> .2, .2 -> .3, etc.
    """
    if not os.path.exists(filename):
        return

    # Find how many backups we already have
    i = 1
    while os.path.exists(f"{filename}.{i}"):
        i += 1
    
    # Shift existing backups: n -> n+1, ..., 1 -> 2
    for j in range(i - 1, 0, -1):
        old_name = f"{filename}.{j}"
        new_name = f"{filename}.{j+1}"
        try:
            os.rename(old_name, new_name)
        except OSError as e:
            print(f"Warning: Could not rotate backup {old_name} to {new_name}: {e}")
    
    # Rename current file to .1
    try:
        os.rename(filename, f"{filename}.1")
        print(f"Existing file backed up to {filename}.1")
    except OSError as e:
        print(f"Warning: Could not backup existing file {filename}: {e}")

def generate_silence(output_dir):
    """Generates 2 seconds of silence MP3 if it doesn't exist."""
    silence_file = Path(output_dir) / "silence.mp3"
    if silence_file.exists():
        return silence_file
    
    print(f"Generating 2 seconds of silence: {silence_file}")
    try:
        subprocess.run([
            'ffmpeg', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', 
            '-t', '2', '-c:a', 'libmp3lame', '-b:a', '128k', str(silence_file)
        ], check=True, capture_output=True)
    except Exception as e:
        # Fallback if libmp3lame is not available or other error
        # Some ffmpeg builds might not have libmp3lame, but the script already expects ffmpeg for concat.
        # Actually, let's just try a simpler command if it fails, or just report error.
        print(f"Warning: Could not generate silence.mp3 using ffmpeg: {e}")
        return None
    
    return silence_file

def get_audio_duration(file_path):
    """Returns the duration of an audio file in seconds using ffprobe."""
    if not file_path or not os.path.exists(file_path):
        return 0.0
    try:
        result = subprocess.run([
            'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1', str(file_path)
        ], capture_output=True, text=True, check=True)
        return float(result.stdout.strip())
    except Exception as e:
        print(f"Warning: Could not get duration for {file_path}: {e}")
        return 0.0

def get_header_text(input_path):
    """Reads yaml and header.md to generate header text."""
    yaml_path = Path(input_path).with_suffix('.yaml')
    header_template_path = Path(input_path).parent / "header.md"
    
    if not yaml_path.exists() or not header_template_path.exists():
        return None
    
    try:
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        with open(header_template_path, 'r', encoding='utf-8') as f:
            template = f.read()
        
        # Simple template replacement for {{ key }}
        # Supports nested keys like {{ audiobook.narrator }}
        def get_value(d, key_path):
            parts = key_path.split('.')
            curr = d
            for p in parts:
                if isinstance(curr, dict) and p in curr:
                    curr = curr[p]
                else:
                    return f"{{{{ {key_path} }}}}" # Return placeholder if not found
            return str(curr)

        result = re.sub(r'\{\{\s*([\w\.]+)\s*\}\}', lambda m: get_value(data, m.group(1)), template)
        return result
    except Exception as e:
        print(f"Warning: Could not generate header text: {e}")
        return None

def get_audio(text, voice_id, model_id, session=None, timeout=300, max_retries=2):
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": API_KEY
    }
    data = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.8,
            "use_speaker_boost": True
        }
    }
    
    caller = session if session else requests
    
    for attempt in range(max_retries + 1):
        start_time = time.time()
        try:
            response = caller.post(url, json=data, headers=headers, timeout=timeout)
            duration = time.time() - start_time
            
            if response.status_code == 200:
                req_id = response.headers.get('request-id')
                hist_id = response.headers.get('history-item-id')
                print(f"Success! (ReqID: {req_id}, HistID: {hist_id}, Duration: {duration:.1f}s)")
                return response.content, hist_id if hist_id else req_id
            elif response.status_code == 429: # Rate limit
                wait = (attempt + 1) * 10
                print(f"Rate limited (ReqID: {response.headers.get('request-id')}). Waiting {wait}s...")
                time.sleep(wait)
            else:
                req_id = response.headers.get('request-id', 'N/A')
                raise Exception(f"ElevenLabs API error: {response.status_code} (ReqID: {req_id}) - {response.text}")
        
        except requests.exceptions.ReadTimeout as e:
            duration = time.time() - start_time
            print(f"Read timeout after {duration:.1f}s (Limit: {timeout}s).")
            if attempt < max_retries:
                wait = (attempt + 1) * 5
                print(f"Retrying in {wait}s (attempt {attempt+1}/{max_retries})...")
                time.sleep(wait)
            else:
                raise Exception(f"Read timed out persistently after {timeout}s. The text might be too long for this model or the server is slow.") from e
                
        except (requests.exceptions.RequestException, ConnectionResetError) as e:
            duration = time.time() - start_time
            print(f"Connection error after {duration:.1f}s: {e}.")
            if attempt < max_retries:
                wait = (attempt + 1) * 5
                print(f"Retrying in {wait}s (attempt {attempt+1}/{max_retries})...")
                time.sleep(wait)
            else:
                raise
    return None, None

def verify_voice(voice_id):
    url = f"https://api.elevenlabs.io/v1/voices/{voice_id}"
    headers = {
        "xi-api-key": API_KEY
    }
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"Voice {voice_id} is unavailable. API Error: {response.status_code} - {response.text}")
    return response.json()

def check_voice_fallback(history_item_id, expected_category='professional'):
    if not history_item_id:
        return False, None
    url = f"https://api.elevenlabs.io/v1/history/{history_item_id}"
    headers = {"xi-api-key": API_KEY}
    
    # History may take a moment to index
    time.sleep(2.5) 
    try:
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            actual_category = data.get('voice_category')
            # If the requested PVC (professional) became an IVC (cloned), fallback happened
            if actual_category != expected_category:
                print(f"  ⚠️ Voice category mismatch in history. Expected: {expected_category}, Actual: {actual_category}")
                return True, actual_category
            return False, None
        elif response.status_code == 404:
            # Try a bit longer wait if it's 404
            time.sleep(3.0)
            response = requests.get(url, headers=headers)
            if response.status_code == 200:
                data = response.json()
                actual_category = data.get('voice_category')
                if actual_category != expected_category:
                    print(f"  ⚠️ Voice category mismatch in history (delayed). Expected: {expected_category}, Actual: {actual_category}")
                    return True, actual_category
    except Exception as e:
        print(f"  Warning: Could not check voice fallback for {history_item_id}: {e}")
        
    return False, None

def split_intelligently(text, num_parts=4):
    """Splits text into approximately num_parts, avoiding splitting in the middle of paragraphs."""
    if not text:
        return []
    
    total_len = len(text)
    target_len = total_len // num_parts
    parts = []
    current_pos = 0
    
    for i in range(num_parts - 1):
        search_start = current_pos + target_len
        if search_start >= total_len:
            break
            
        # Try to find the start of the next paragraph
        split_pos = text.find('\n\n', search_start)
        
        # If not found or too far, look for any newline
        if split_pos == -1:
            split_pos = text.find('\n', search_start)
            
        # If still not found, just use target_len or next space
        if split_pos == -1:
            split_pos = text.find(' ', search_start)
            
        if split_pos == -1:
            split_pos = search_start # Hard cut if nothing else found
        else:
            # Move to the end of the separator
            if text[split_pos:split_pos+2] == '\n\n':
                split_pos += 2
            else:
                split_pos += 1
            
        parts.append(text[current_pos:split_pos].strip())
        current_pos = split_pos
        
    # Add the remaining part
    if current_pos < total_len:
        parts.append(text[current_pos:].strip())
        
    return parts

def repair_chunk(text, chunk_index, chunk_hash, voice_id, model_id, chunks_dir, session, timeout, retries, chunk_name=None, force_v2=False, check_v4_fallback=False):
    """
    Splits a chunk into sub-chunks and attempts to generate them with v3/v4, falling back to v2 if needed.
    """
    sub_chunks_text = split_intelligently(text, 4)
    sub_chunk_files = []
    
    print(f"Repairing chunk {chunk_index+1}: Split into {len(sub_chunks_text)} sub-chunks.")
    
    for j, sub_text in enumerate(sub_chunks_text):
        sub_id = j + 1
        sub_hash = hashlib.md5(sub_text.encode('utf-8')).hexdigest()[:10]
        # ~chunk_0005_1_*
        sub_file = chunks_dir / f"~chunk_{chunk_index:04d}_{sub_id}_{sub_hash}.mp3"
        
        if sub_file.exists() and sub_file.stat().st_size > 0:
            print(f"  Sub-chunk {sub_id} already exists. Skipping.")
            sub_chunk_files.append(sub_file)
            continue
            
        print(f"  Processing sub-chunk {sub_id}/{len(sub_chunks_text)} ({len(sub_text)} chars)...")
        
        if force_v2:
            print(f"  Forcing v2 for sub-chunk {sub_id} (manual repair mode).")
            audio_data, _ = get_audio(sub_text, voice_id, "eleven_multilingual_v2", session=session, timeout=timeout, max_retries=retries)
        else:
            # Try original model first
            audio_data, hist_id = get_audio(sub_text, voice_id, model_id, session=session, timeout=timeout, max_retries=retries)
            
            if audio_data:
                # Check for fallback if we are using eleven_v3 or eleven_v4 (if enabled)
                if model_id == "eleven_v3" or (model_id == "eleven_v4" and check_v4_fallback):
                    is_fallback, actual_cat = check_voice_fallback(hist_id)
                    if is_fallback:
                        print(f"  ⚠️ Fallback detected in sub-chunk {sub_id} (Used: {actual_cat}). Retrying with v2...")
                        audio_data, _ = get_audio(sub_text, voice_id, "eleven_multilingual_v2", session=session, timeout=timeout, max_retries=retries)
            
        if audio_data is None:
            raise Exception(f"Failed to generate audio for sub-chunk {sub_id}")
            
        with open(sub_file, 'wb') as f:
            f.write(audio_data)
        sub_chunk_files.append(sub_file)
        
    # Concatenate sub-chunks into the final chunk file
    if not chunk_name:
        chunk_name = f"chunk_{chunk_index:04d}"
    final_chunk_file = chunks_dir / f"{chunk_name}_{chunk_hash}.mp3"
    print(f"  Combining sub-chunks into {final_chunk_file.name}...")
    
    list_file = chunks_dir / f"sub_chunks_{chunk_index}.txt"
    with open(list_file, 'w', encoding='utf-8') as f:
        for sf in sub_chunk_files:
            abs_path = os.path.abspath(sf).replace('\\', '/')
            safe_path = abs_path.replace("'", "''")
            f.write(f"file '{safe_path}'\n")
            
    try:
        subprocess.run([
            'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(list_file), '-c', 'copy', str(final_chunk_file)
        ], check=True, capture_output=True)
    finally:
        if list_file.exists():
            os.remove(list_file)
            
    return final_chunk_file

def list_voices():
    url = "https://api.elevenlabs.io/v1/voices"
    headers = {
        "Accept": "application/json",
        "xi-api-key": API_KEY
    }
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        raise Exception(f"ElevenLabs API error: {response.status_code} - {response.text}")
    
    voices = response.json().get('voices', [])
    print(f"{'Voice Name':<20} | {'Voice ID':<30} | {'Category':<15}")
    print("-" * 70)
    for voice in voices:
        print(f"{voice['name']:<20} | {voice['voice_id']:<30} | {voice['category']:<15}")

def main():
    parser = argparse.ArgumentParser(description="Convert text/markdown to audiobook using ElevenLabs API")
    parser.add_argument("input", nargs="?", default="text/lorelei/book/ep1.md", 
                        help="Path to the source text file (default: text/lorelei/book/ep1.md)")
    parser.add_argument("--voice", default=DEFAULT_VOICE_ID, 
                        help=f"ElevenLabs Voice ID (default: {DEFAULT_VOICE_ID} - Rachel)")
    parser.add_argument("--lines", type=int, default=100, 
                        help="Number of lines to process for trial runs (default: 100)")
    parser.add_argument("--all", action="store_true", 
                        help="Process the entire document, overriding the line limit")
    parser.add_argument("--output", help="Output audio file path (default: based on input filename)")
    parser.add_argument("--model", default="eleven_multilingual_v2", 
                        help="ElevenLabs model ID (default: eleven_multilingual_v2)")
    parser.add_argument("--chunk-size", type=int, default=4000, 
                        help="Max characters per API request (default: 4000)")
    parser.add_argument("--list-voices", action="store_true",
                        help="List all available voices from ElevenLabs API")
    parser.add_argument("--force", action="store_true",
                        help="Overwrite existing temporary chunks and restart from scratch")
    parser.add_argument("--clear-chunks", action="store_true",
                        help="Clear all chunks if they all already exist to restart the build")
    parser.add_argument("--timeout", type=int, default=300, 
                        help="Timeout for API requests in seconds (default: 300)")
    parser.add_argument("--retries", type=int, default=2, 
                        help="Max retries per chunk (default: 2)")
    parser.add_argument("--repair-chunks", help="Comma-separated list of chunk indices to force repair (e.g., 5,10). Use 1-based indexing as shown in script output.")
    parser.add_argument("--fallbackv4", action="store_true",
                        help="Enable voice fallback detection and repair loop for eleven_v4 model")

    args = parser.parse_args()

    if not API_KEY:
        print("Error: API_KEY not found in .env file. Please ensure it's defined.")
        sys.exit(1)

    if args.list_voices:
        try:
            list_voices()
            sys.exit(0)
        except Exception as e:
            print(f"Error listing voices: {e}")
            sys.exit(1)

    # Verify voice before proceeding
    print(f"Verifying voice ID: {args.voice}...")
    try:
        voice_info = verify_voice(args.voice)
        print(f"Voice verified: {voice_info.get('name')} ({voice_info.get('category')})")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    # Check for history permissions
    print("Checking ElevenLabs history permissions...")
    has_history_access = False
    try:
        hist_url = "https://api.elevenlabs.io/v1/history?page_size=1"
        hist_resp = requests.get(hist_url, headers={"xi-api-key": API_KEY})
        if hist_resp.status_code == 200:
            has_history_access = True
            print("History permissions verified.")
        elif hist_resp.status_code == 401:
            print("WARNING: API key lacks 'speech_history_read' permission. Voice fallback detection will be DISABLED.")
            print("To enable it, edit your API key permissions in the ElevenLabs dashboard.")
        else:
            print(f"WARNING: Could not verify history permissions (Status {hist_resp.status_code}). Fallback detection might be unreliable.")
    except Exception as e:
        print(f"WARNING: Error checking history permissions: {e}")

    repair_indices = []
    if args.repair_chunks:
        try:
            repair_indices = [int(x.strip()) - 1 for x in args.repair_chunks.split(',')]
            print(f"Manual repair forced for chunks: {[i+1 for i in repair_indices]}")
        except ValueError:
            print("Error: --repair-chunks must be a comma-separated list of integers.")
            sys.exit(1)

    input_path = Path(args.input)
    if not input_path.exists():
        # Try relative to project root if not found
        input_path = PROJECT_ROOT / args.input
        if not input_path.exists():
            print(f"Error: Input file '{args.input}' not found.")
            sys.exit(1)

    # Determine output filename
    if not args.output:
        output_file = input_path.with_suffix('.mp3').name
    else:
        output_file = args.output

    print(f"Reading {input_path}...")
    with open(input_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    if args.all:
        process_lines = lines
        print(f"Mode: Full book ({len(process_lines)} lines)")
    else:
        process_lines = lines[:args.lines]
        print(f"Mode: Trial run (first {len(process_lines)} lines)")

    raw_text = "".join(process_lines).strip()

    # Pre-process markdown to ensure chunk comments exist
    preprocess_markdown(input_path, chunk_size=args.chunk_size)

    # Re-read content after pre-processing (or if it was already there)
    with open(input_path, 'r', encoding='utf-8') as f:
        full_content = f.read()

    # Remove noAudioBook sections globally before chunking
    full_content = re.sub(r'<!-- noAudioBook -->.*?(?:<!-- endNoAudioBook -->|$)', '', full_content, flags=re.DOTALL)

    # Try to get chunks from comments
    comment_chunks = get_chunks_from_markdown(full_content)
    
    if comment_chunks:
        print(f"Found {len(comment_chunks)} chunk segments via comments.")
        final_chunks = []
        for c_info in comment_chunks:
            text_to_process = clean_markdown(c_info['content'])
            # Verify size limit
            if len(text_to_process) > 4900:
                print(f"Error: Chunk {c_info['name']} exceeds 4900 character limit ({len(text_to_process)} chars).")
                print("Please manually split this chunk in the markdown file.")
                sys.exit(1)
            final_chunks.append({
                'name': c_info['name'],
                'text': text_to_process,
                'music_end': c_info['music_end']
            })
        
        if not args.all:
            # Estimate how many chunks cover the requested lines
            target_len = len(clean_markdown(raw_text))
            limited_chunks = []
            current_len = 0
            for c in final_chunks:
                limited_chunks.append(c)
                current_len += len(c['text'])
                if current_len >= target_len:
                    break
            final_chunks = limited_chunks
            print(f"Trial mode: limiting to {len(final_chunks)} chunks.")
            
        chunks = final_chunks
    else:
        # Fallback to standard chunking
        text_to_process = clean_markdown(raw_text)
        if not text_to_process:
            print("Error: No text found to process after cleaning.")
            sys.exit(1)
        raw_chunks = chunk_text(text_to_process, max_chars=args.chunk_size)
        chunks = [{'name': f"chunk_{i:04d}", 'text': c, 'music_end': None} for i, c in enumerate(raw_chunks)]
        # Verify sizes even for fallback
        for i, chunk_data in enumerate(chunks):
            if len(chunk_data['text']) > 4900:
                 print(f"Error: Chunk {i} exceeds 4900 character limit ({len(chunk_data['text'])} chars).")
                 sys.exit(1)

    print(f"Processing in {len(chunks)} chunks...")

    # Create a directory for chunks to allow resuming
    output_path = Path(output_file)
    chunks_dir = output_path.parent / f"{output_path.stem}_chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)

    # Generate silence.mp3 in the book directory
    silence_file = generate_silence(input_path.parent)

    # Handle Header
    header_text = get_header_text(input_path)
    header_chunk_file = None
    header_text_cleaned = None
    if header_text:
        header_text_cleaned = clean_markdown(header_text)
        header_hash = hashlib.md5(header_text_cleaned.encode('utf-8')).hexdigest()[:10]
        header_chunk_file = chunks_dir / f"header_{header_hash}.mp3"
        print(f"Header template found. Target chunk: {header_chunk_file.name}")

    # Pre-calculate expected chunks and check if they all exist
    all_exist = True
    if header_chunk_file and not (header_chunk_file.exists() and header_chunk_file.stat().st_size > 0):
        all_exist = False
    
    if all_exist:
        for i, chunk_data in enumerate(chunks):
            chunk = chunk_data['text']
            chunk_name = chunk_data['name']
            chunk_hash = hashlib.md5(chunk.encode('utf-8')).hexdigest()[:10]
            temp_file = chunks_dir / f"{chunk_name}_{chunk_hash}.mp3"
            if not (temp_file.exists() and temp_file.stat().st_size > 0):
                all_exist = False
                break

    if all_exist:
        output_path = Path(output_file)
        if args.clear_chunks:
            print("All chunks exist. --clear-chunks detected. Clearing chunks to restart build...")
            shutil.rmtree(chunks_dir)
            chunks_dir.mkdir(parents=True, exist_ok=True)
        elif output_path.exists() and output_path.stat().st_size > 0:
            print("Nothing to Do! All chunks and output file exist. Delete all chunks to restart build")
            sys.exit(0)
        else:
            if not output_path.exists():
                print("All chunks exist but output file is missing. Rebuilding...")
            else:
                print("Output file exists but may be incomplete. Rebuilding from chunks...")
    elif args.clear_chunks:
        print("Not all chunks exist. Ignoring --clear-chunks to preserve progress.")

    session = requests.Session()
    temp_files = []
    try:
        if header_chunk_file:
            if not (header_chunk_file.exists() and header_chunk_file.stat().st_size > 0) or args.force:
                print(f"Generating audio for header chunk...")
                audio_data, _ = get_audio(header_text_cleaned, args.voice, args.model, session=session, timeout=args.timeout, max_retries=args.retries)
                if audio_data is None:
                    raise Exception("Failed to generate audio for header chunk.")
                with open(header_chunk_file, 'wb') as f:
                    f.write(audio_data)
            else:
                print(f"Resuming: Skipping header chunk (already exists)...")

        for i, chunk_data in enumerate(chunks):
            chunk = chunk_data['text']
            chunk_name = chunk_data['name']
            # Include a hash of the content to prevent stale chunks from being reused if text changes
            chunk_hash = hashlib.md5(chunk.encode('utf-8')).hexdigest()[:10]
            temp_file = chunks_dir / f"{chunk_name}_{chunk_hash}.mp3"
            temp_files.append(str(temp_file))
            
            if temp_file.exists() and not args.force:
                # Basic check: if file is non-empty, assume it's good
                if temp_file.stat().st_size > 0:
                    print(f"Resuming: Skipping chunk {i+1}/{len(chunks)} (already exists)...")
                    continue
            
            print(f"Generating audio for chunk {i+1}/{len(chunks)} ({len(chunk)} chars)...")
            
            # Check if this chunk is forced for repair
            is_forced_repair = i in repair_indices
            
            if is_forced_repair:
                print(f"Repairing chunk {i+1} (FORCED)...")
                # If detection is unavailable, force v2 for all sub-chunks in a forced repair
                repair_chunk(chunk, i, chunk_hash, args.voice, args.model, chunks_dir, session, args.timeout, args.retries, chunk_name=chunk_name, force_v2=not has_history_access, check_v4_fallback=args.fallbackv4)
                continue

            audio_data, hist_id = get_audio(chunk, args.voice, args.model, session=session, timeout=args.timeout, max_retries=args.retries)
            
            if audio_data is None:
                raise Exception(f"Failed to generate audio for chunk {i+1}. The API might be down or rate limited.")

            # Check for fallback if using eleven_v3 or eleven_v4 (if enabled)
            if (args.model == "eleven_v3" or (args.model == "eleven_v4" and args.fallbackv4)) and has_history_access:
                is_fallback, actual_cat = check_voice_fallback(hist_id)
                
                if is_fallback:
                    print(f"⚠️ Fallback detected in chunk {i+1} (Used: {actual_cat}). Initiating repair loop...")
                    repair_chunk(chunk, i, chunk_hash, args.voice, args.model, chunks_dir, session, args.timeout, args.retries, chunk_name=chunk_name, check_v4_fallback=args.fallbackv4)
                else:
                    with open(temp_file, 'wb') as f:
                        f.write(audio_data)
            else:
                with open(temp_file, 'wb') as f:
                    f.write(audio_data)

        if len(temp_files) == 1 and not header_chunk_file:
            # Only one chunk and no header, copy it to final output
            rotate_file(output_file)
            print(f"Copying single chunk to {output_file}...")
            shutil.copy2(temp_files[0], output_file)
            print(f"\nDone! Audiobook saved to: {output_file}")
        else:
            # Concatenate chunks
            print("\nConcatenating chunks using FFmpeg...")
            list_file = "chunks_list.txt"
            
            music_insertions = []
            current_total_duration = 0.0
            
            with open(list_file, 'w', encoding='utf-8') as f:
                def add_to_list(file_path, chunk_data=None):
                    nonlocal current_total_duration
                    # Use absolute paths with forward slashes for FFmpeg concat (more reliable on Windows)
                    abs_path = os.path.abspath(file_path).replace('\\', '/')
                    # Escape single quotes in the path for the ffmpeg concat file format by doubling them
                    safe_path = abs_path.replace("'", "''")
                    f.write(f"file '{safe_path}'\n")
                    
                    duration = get_audio_duration(file_path)
                    
                    if chunk_data and chunk_data.get('music_end'):
                        music_insertions.append({
                            'file': chunk_data['music_end'],
                            'end_time': current_total_duration + duration
                        })
                    
                    current_total_duration += duration

                # Prepend header if it exists
                if header_chunk_file and header_chunk_file.exists():
                    add_to_list(header_chunk_file)
                    if silence_file and silence_file.exists():
                        add_to_list(silence_file)

                for i, tf in enumerate(temp_files):
                    add_to_list(tf, chunk_data=chunks[i])
                    # Add silence between each chunk
                    if i < len(temp_files) - 1 and silence_file and silence_file.exists():
                        add_to_list(silence_file)
            
            try:
                rotate_file(output_file)
                subprocess.run([
                    'ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', list_file, '-c', 'copy', output_file
                ], check=True, capture_output=True)
                
                # Mix music if there are insertions
                if music_insertions:
                    print(f"Mixing {len(music_insertions)} music tracks...")
                    mix_output = output_path.parent / f"{output_path.stem}_with_music.mp3"
                    
                    filter_complex = ""
                    inputs = ['-i', str(output_file)]
                    mix_inputs = ["[0:a]"]
                    
                    valid_insertions = 0
                    for idx, ins in enumerate(music_insertions):
                        music_path = Path(ins['file'])
                        if not music_path.exists():
                            # Try relative to input file
                            music_path = input_path.parent / ins['file']
                            
                        if not music_path.exists():
                            print(f"Warning: Music file not found: {ins['file']}")
                            continue
                        
                        music_duration = get_audio_duration(music_path)
                        # Shift music 4 seconds later as requested (it was ending too early)
                        start_delay_ms = int(max(0, (ins['end_time'] + 4.0 - music_duration) * 1000))
                        
                        inputs.extend(['-i', str(music_path)])
                        m_idx = valid_insertions + 1
                        filter_complex += f"[{m_idx}:a]volume=0.1,adelay={start_delay_ms}|{start_delay_ms}[m{m_idx}]; "
                        mix_inputs.append(f"[m{m_idx}]")
                        valid_insertions += 1
                    
                    if valid_insertions > 0:
                        filter_complex += "".join(mix_inputs) + f"amix=inputs={len(mix_inputs)}:duration=first:normalize=0[out]"
                        
                        subprocess.run([
                            'ffmpeg', '-y'] + inputs + [
                            '-filter_complex', filter_complex,
                            '-map', '[out]',
                            '-c:a', 'libmp3lame', '-b:a', '128k',
                            str(mix_output)
                        ], check=True, capture_output=True)
                        
                        # Replace the output file with the mixed one
                        os.replace(mix_output, output_file)
                        print(f"Music successfully mixed into {output_file}")

                print(f"Done! Audiobook saved to: {output_file}")
                
                # Success! Chunks are preserved for analysis as requested.
                print("Generation complete. Chunks preserved in the chunks directory.")
                    
            except subprocess.CalledProcessError as e:
                print(f"Error processing audio: {e.stderr.decode()}")
                print("Temporary chunks are preserved in the chunks directory for recovery.")
                sys.exit(1)
            finally:
                if os.path.exists(list_file):
                    os.remove(list_file)

    except Exception as e:
        print(f"\nError: {e}")
        print("Progress saved. You can resume by running the same command again.")
        sys.exit(1)

if __name__ == "__main__":
    main()

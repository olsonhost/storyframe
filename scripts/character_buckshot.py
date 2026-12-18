#!/usr/bin/env python3
import os
import sys
import yaml
import subprocess
import argparse
import time
from pathlib import Path
from typing import Dict, List, Optional

# --- Configuration ---
PROJECT_SLUG = "lorelei"
REFERENCES_ROOT = os.path.join("projects", PROJECT_SLUG, "assets", "references")
DEFINITIONS_DIR = os.path.join("projects", PROJECT_SLUG, "experiments", "definitions")
TEMPLATE_PATH = os.path.join(DEFINITIONS_DIR, "0001-lorelei-portrait.yaml")
EXPERIMENT_PREFIX = "0000"

EXCLUDED_DIRS = {"javelin", "proxy"}
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

DISPLAY_NAME_OVERRIDES = {
    "oldman": "Old Man",
}

# --- Prompt Template ---
PROMPT_TEMPLATE = """
Create a photorealistic cinematic still of CHARACTER_NAME, the character depicted in the supplied reference images.

CHARACTER IDENTITY — HIGHEST PRIORITY

The photographic reference images are the authoritative references for CHARACTER_NAME's physical identity.

Preserve the character's distinctive facial structure, eyes, nose, lips, complexion, hair, apparent age, physique, proportions, and recognizable individual characteristics.

Maintain the physical identity of the individual depicted in the reference photographs. Do not substitute a generic person, celebrity, fashion model, or idealized interpretation of the character.

Do not exaggerate, beautify, rejuvenate, or substantially alter the character's facial features, ethnicity, physique, age, or distinguishing characteristics.

Where multiple photographs depict the same individual from different viewpoints, under different lighting conditions, or with different facial expressions, use the photographs collectively to establish a consistent physical identity.

The finished image should look like a photograph of the same individual portraying CHARACTER_NAME in a live-action motion picture.

COSTUME AND CHARACTER APPEARANCE

CHARACTER_NAME is dressed in attire consistent with the clothing and character design depicted in the reference images.

Preserve recognizable costume elements, accessories, hairstyles, and other distinguishing visual characteristics where applicable.

Any cartoon or illustrated references are provided for character design and costume information only. Do not reproduce their illustration style or exaggerated anatomy.

If costume information is limited, use understated clothing appropriate to the character and the historical setting without inventing elaborate costume elements.

SCENE

CHARACTER_NAME is standing or walking casually near a street corner in a corporate-industrial downtown block of a typical mid-1980s American city.

The scene takes place under normal daylight conditions, with light urban activity, period-appropriate automobiles, pedestrians, commercial buildings, and ordinary daily city life occurring in the surrounding area.

This is a candid moment. CHARACTER_NAME and any background pedestrians are minding their own business rather than deliberately posing for the camera.

CHARACTER_NAME appears relaxed and thoughtful, as if taking a moment to gather their thoughts or clear their mind between ordinary daily activities.

The surrounding environment should establish the setting without distracting attention from the primary character.

CINEMATOGRAPHY

Medium portrait composition, approximately waist-up, with the character's face clearly visible, unobstructed, and sufficiently large in the frame to evaluate the accuracy of the character's likeness.

The character should be photographed from a natural, slightly three-quarter or near-frontal angle.

Realistic cinematic photography, natural skin texture, realistic human anatomy, atmospheric urban lighting, subtle analog film grain, and the visual aesthetic of a late-1980s science-fiction action film.

Avoid overly dramatic lighting, excessive shadows, exaggerated expressions, artificial-looking skin, and modern digital glamour photography.

Produce a single 16:9 widescreen cinematic still.

No text, captions, borders, collage, character sheet, split-screen composition, or cartoon rendering.
""".strip()

def get_character_name(char_id: str) -> str:
    if char_id.lower() in DISPLAY_NAME_OVERRIDES:
        return DISPLAY_NAME_OVERRIDES[char_id.lower()]
    return char_id.capitalize()

def discover_characters() -> Dict[str, List[Path]]:
    characters = {}
    if not os.path.exists(REFERENCES_ROOT):
        return characters

    for entry in os.scandir(REFERENCES_ROOT):
        if entry.is_dir():
            char_id = entry.name
            if char_id.lower() in EXCLUDED_DIRS:
                continue
            
            images = []
            for img_entry in os.scandir(entry.path):
                if img_entry.is_file():
                    ext = os.path.splitext(img_entry.name)[1].lower()
                    if ext in SUPPORTED_EXTENSIONS:
                        images.append(Path(img_entry.path))
            
            if images:
                images.sort()
                characters[char_id] = images
    
    return dict(sorted(characters.items()))

def generate_yaml(char_id: str, images: List[Path]) -> str:
    char_name = get_character_name(char_id)
    slug = f"{EXPERIMENT_PREFIX}-{char_id}-portrait"
    
    references = []
    for img_path in images:
        base_name = img_path.stem.replace("_", " ")
        label = f"{char_name} {base_name} image"
        
        # Path must be relative to the project directory: projects/lorelei
        rel_path = os.path.relpath(img_path, os.path.join("projects", PROJECT_SLUG))
        rel_path = rel_path.replace("\\", "/")
        
        references.append({
            "path": rel_path,
            "label": label
        })
    
    definition = {
        "experiment_version": 1,
        "project": PROJECT_SLUG,
        "slug": slug,
        "name": f"Lorelei Character Identity Test - {char_name}",
        "description": f"Establish whether Gemini can faithfully reproduce\n{char_name}'s appearance using the supplied\nreference images.\n",
        "provider": "gemini",
        "model": "gemini-3-pro-image",
        "references": references,
        "prompt": PROMPT_TEMPLATE.replace("CHARACTER_NAME", char_name),
        "parameters": {
            "aspect_ratio": "16:9",
            "image_size": "2K"
        },
        "budget": {
            "max_requests": 1,
            "max_estimated_cost_usd": 0.50
        }
    }
    
    output_path = os.path.join(DEFINITIONS_DIR, f"{slug}.yaml")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    with open(output_path, 'w') as f:
        yaml.dump(definition, f, sort_keys=False, default_flow_style=False)
    
    return slug

def main():
    parser = argparse.ArgumentParser(description="StoryFrame Character Identity Buckshot Experiment")
    parser.add_argument("--execute", action="store_true", default=True, help="Execute generated experiments (default)")
    parser.add_argument("--no-execute", action="store_false", dest="execute", help="Do not execute generated experiments")
    args = parser.parse_args()

    start_time = time.time()

    print("StoryFrame Character Identity Buckshot Experiment")
    print("=================================================")
    print()
    print(f"Project: {PROJECT_SLUG}")
    print("Provider: gemini")
    print("Model: gemini-3-pro-image")
    print("Image size: 2K")
    print("Aspect ratio: 16:9")
    print(f"Execute: {'YES' if args.execute else 'NO'}")
    print()

    print("Discovering characters...")
    print()
    all_characters = discover_characters()
    
    for char_id in sorted(os.listdir(REFERENCES_ROOT)):
        path = os.path.join(REFERENCES_ROOT, char_id)
        if not os.path.isdir(path):
            continue
        if char_id.lower() in EXCLUDED_DIRS:
            print(f"  {char_id:<11} EXCLUDED")
            continue
        
        if char_id in all_characters:
            count = len(all_characters[char_id])
            print(f"  {char_id:<11} {count} reference images")
        else:
            # Check if it has any files at all or is just not supported
            print(f"  {char_id:<11} IGNORED (no supported images)")

    print()
    print("Generating experiment definitions...")
    print()
    
    generated_slugs = []
    validation_failed = []
    
    env = os.environ.copy()
    env["PYTHONPATH"] = "src"

    for char_id, images in all_characters.items():
        slug = f"{EXPERIMENT_PREFIX}-{char_id}-portrait"
        yaml_path = os.path.join(DEFINITIONS_DIR, f"{slug}.yaml")
        exists = os.path.exists(yaml_path)
        
        generate_yaml(char_id, images)
        
        # Validate
        validate_cmd = [
            sys.executable, "-m", "storyframe", "experiment", "validate", 
            PROJECT_SLUG, slug
        ]
        val_result = subprocess.run(validate_cmd, env=env, capture_output=True, text=True)
        
        if val_result.returncode == 0:
            generated_slugs.append(slug)
            status = "UPDATED" if exists else "CREATED"
            print(f"  {status:<8} {slug}.yaml")
        else:
            validation_failed.append(slug)
            print(f"  FAILED   {slug}.yaml (Validation Error)")
            if val_result.stderr:
                print(f"           {val_result.stderr.strip()}")
            if val_result.stdout:
                # Sometimes errors are in stdout
                last_lines = val_result.stdout.strip().split("\n")[-2:]
                for line in last_lines:
                    if "Error" in line or "fail" in line.lower():
                        print(f"           {line.strip()}")

    # Check for stale YAMLs
    stale_yamls = []
    if os.path.exists(DEFINITIONS_DIR):
        for filename in os.listdir(DEFINITIONS_DIR):
            if filename.startswith(EXPERIMENT_PREFIX + "-") and filename.endswith(".yaml"):
                slug = filename[:-5]
                if slug not in generated_slugs:
                    stale_yamls.append(slug)
    
    if stale_yamls:
        print()
        for slug in stale_yamls:
            print(f"  STALE    {slug}.yaml")

    print()
    num_exps = len(generated_slugs)
    per_exp_budget = 0.50
    total_budget = num_exps * per_exp_budget
    
    print(f"Experiments: {num_exps}")
    print(f"Maximum requests: {num_exps}")
    print(f"Combined configured budget: ${total_budget:.2f}")
    print()

    successful = []
    failed = []

    if args.execute and generated_slugs:
        print("Executing experiments...")
        print()
        
        env = os.environ.copy()
        env["PYTHONPATH"] = "src"
        
        for i, slug in enumerate(generated_slugs, 1):
            print(f"[{i}/{num_exps}] {slug}")
            
            cmd = [
                sys.executable, "-m", "storyframe", "experiment", "run", 
                PROJECT_SLUG, slug, "--execute"
            ]
            
            try:
                # Use subprocess.run and pipe stdout/stderr to current process
                result = subprocess.run(cmd, env=env, check=False)
                if result.returncode == 0:
                    successful.append(slug)
                else:
                    failed.append(slug)
            except Exception as e:
                print(f"Error executing experiment {slug}: {e}")
                failed.append(slug)
            print()

    elapsed_time = time.time() - start_time
    minutes = int(elapsed_time // 60)
    seconds = int(elapsed_time % 60)

    print("BUCKSHOT EXPERIMENT COMPLETE")
    print("============================")
    print()
    print(f"Characters discovered:    {len(all_characters)}")
    print(f"Experiments generated:     {len(generated_slugs)}")
    if validation_failed:
        print(f"Validation failures:       {len(validation_failed)}")
    if args.execute:
        print(f"Experiments executed:      {len(generated_slugs)}")
        print(f"Successful:                 {len(successful)}")
        print(f"Failed:                     {len(failed)}")
        
        if failed:
            print()
            print("Failed experiments:")
            for slug in failed:
                print(f"  {slug}")
    
    if validation_failed:
        print()
        print("Experiments that failed validation:")
        for slug in validation_failed:
            print(f"  {slug}")

    print()
    print(f"Combined configured budget: ${total_budget:.2f}")
    print(f"Elapsed time: {minutes}m {seconds}s")

    if failed or validation_failed:
        sys.exit(1)

if __name__ == "__main__":
    main()

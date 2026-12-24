import yaml
import os
import hashlib
import json
import time
from typing import List, Dict, Any, Optional
from decimal import Decimal
from datetime import datetime

from ..providers.base import ReferenceImage, GenerationRequest
from ..providers.registry import get_default_registry
from ..accounting.pricing import calculate_estimated_cost
from ..database import get_connection
from ..experiments.runner import ExperimentRunner
from .discovery import AssetPackDiscoveryService

class AssetPackRunner:
    def __init__(self, project_slug: str, pack_slug: str):
        self.project_slug = project_slug
        self.pack_slug = pack_slug
        self.project_dir = os.getcwd()
        self.pack_path = os.path.join('projects', project_slug, 'asset-packs', f'{pack_slug}.yaml')
        self.definition = {}
        self.project_id = None

    def load(self) -> List[str]:
        errors = []
        if not os.path.exists(self.pack_path):
            errors.append(f"Asset pack definition not found: {self.pack_path}")
            return errors

        try:
            with open(self.pack_path, 'r') as f:
                self.definition = yaml.safe_load(f)
        except Exception as e:
            errors.append(f"Failed to parse YAML: {e}")
            return errors

        # Basic schema validation
        required_fields = ['asset_pack_version', 'project', 'slug', 'name', 'shots']
        for field in required_fields:
            if field not in self.definition:
                errors.append(f"Missing required field: {field}")

        if self.definition.get('project') != self.project_slug:
            errors.append(f"Project slug mismatch: {self.definition.get('project')} != {self.project_slug}")
        
        if self.definition.get('slug') != self.pack_slug:
            errors.append(f"Asset pack slug mismatch: {self.definition.get('slug')} != {self.pack_slug}")

        if not self.definition.get('shots'):
            errors.append("Shot collection is empty.")

        return errors

    def validate(self) -> Dict[str, Any]:
        result = {"success": True, "errors": [], "warnings": [], "info": {}}
        
        # 1. Database check
        conn = get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM projects WHERE slug = %s", (self.project_slug,))
            project = cursor.fetchone()
            if not project:
                result["errors"].append(f"Project '{self.project_slug}' not found in database.")
                result["success"] = False
            else:
                self.project_id = project['id']
        finally:
            conn.close()

        # 2. Path safety check for output directory
        output_dir = self.definition.get('output_directory')
        if output_dir:
            base_path = os.path.join(self.project_dir, 'projects', self.project_slug)
            full_output_path = os.path.abspath(os.path.join(base_path, output_dir))
            if not full_output_path.startswith(os.path.abspath(base_path)):
                result["errors"].append(f"Output directory escapes project directory: {output_dir}")
                result["success"] = False

        # 3. Shot validation and resolving
        shots = self.definition.get('shots', [])
        seen_shot_ids = set()
        seen_filenames = set()
        resolved_shots = []

        for i, shot in enumerate(shots):
            shot_id = shot.get('id')
            if not shot_id:
                result["errors"].append(f"Shot {i} is missing 'id'.")
                continue
            if shot_id in seen_shot_ids:
                result["errors"].append(f"Duplicate shot ID: {shot_id}")
            seen_shot_ids.add(shot_id)

            filename = shot.get('filename')
            if not filename:
                result["errors"].append(f"Shot '{shot_id}' is missing 'filename'.")
            elif filename in seen_filenames:
                 result["errors"].append(f"Duplicate filename: {filename} in shot '{shot_id}'")
            seen_filenames.add(filename)
            
            # Filename safety check
            if filename and (os.path.isabs(filename) or '..' in filename or '/' in filename or '\\' in filename):
                result["errors"].append(f"Invalid or unsafe filename in shot '{shot_id}': {filename}")

            # Resolve shot
            resolved_shot = self._resolve_shot(shot)
            resolved_shots.append(resolved_shot)

        result["info"]["shots"] = resolved_shots

        # 4. Budget validation
        budget = self.definition.get('budget', {})
        max_requests = budget.get('max_requests', 0)
        max_cost = Decimal(str(budget.get('max_estimated_cost_usd', 0)))

        total_estimated_cost = Decimal('0')
        total_estimated_requests = len(resolved_shots)

        for resolved_shot in resolved_shots:
            shot_validation = self._validate_resolved_shot(resolved_shot)
            if not shot_validation["success"]:
                result["errors"].extend([f"Shot '{resolved_shot['id']}': {e}" for e in shot_validation["errors"]])
                result["success"] = False
            
            total_estimated_cost += shot_validation["info"].get("cost", {}).get("estimated_cost", Decimal('0'))

        result["info"]["total_estimated_cost"] = total_estimated_cost
        result["info"]["total_estimated_requests"] = total_estimated_requests

        if total_estimated_requests > max_requests:
            result["errors"].append(f"Total estimated requests {total_estimated_requests} exceeds pack budget {max_requests}")
            result["success"] = False
        
        if total_estimated_cost > max_cost:
            result["errors"].append(f"Total estimated cost {total_estimated_cost} exceeds pack budget {max_cost}")
            result["success"] = False

        if result["errors"]:
            result["success"] = False
            
        return result

    def _resolve_shot(self, shot_def: Dict[str, Any]) -> Dict[str, Any]:
        # Merge logic
        resolved = {
            "id": shot_def["id"],
            "filename": shot_def["filename"],
            "provider": shot_def.get("provider") or self.definition.get("provider"),
            "model": shot_def.get("model") or self.definition.get("model"),
            "parameters": {**self.definition.get("parameters", {}), **shot_def.get("parameters", {})},
        }

        # Combine prompts
        shared_prompt = self.definition.get("shared_prompt", "").strip()
        shot_prompt = shot_def.get("prompt", "").strip()
        if shared_prompt and shot_prompt:
            resolved["prompt"] = f"{shared_prompt}\n\n{shot_prompt}"
        else:
            resolved["prompt"] = shared_prompt or shot_prompt

        # Combine references
        shared_refs = self.definition.get("shared_references", [])
        shot_refs = shot_def.get("references", [])
        
        # Deduplication and ordering
        combined_refs = []
        seen_paths = set()
        
        for ref in shared_refs + shot_refs:
            path = ref["path"]
            if path not in seen_paths:
                combined_refs.append(ref)
                seen_paths.add(path)
            else:
                # Deduplication policy: preserve relevant descriptions?
                # For now, just keep the first one as per ordering principle
                pass
        
        resolved["references"] = combined_refs
        return resolved

    def _validate_resolved_shot(self, shot: Dict[str, Any]) -> Dict[str, Any]:
        result = {"success": True, "errors": [], "info": {}}
        
        # Provider/Model
        registry = get_default_registry()
        provider = registry.get(shot["provider"])
        if not provider:
            result["errors"].append(f"Provider '{shot['provider']}' not found.")
            result["success"] = False
        else:
            param_errors = provider.validate_parameters(shot["parameters"])
            result["errors"].extend(param_errors)

        # References
        ref_objects = []
        base_path = os.path.join(self.project_dir, 'projects', self.project_slug)
        
        for i, ref_def in enumerate(shot["references"]):
            path = ref_def.get("path")
            role = ref_def.get("role", "general")
            label = ref_def.get("label", f"Ref {i+1}")
            
            # Incorporate role into label if not already there
            if role and role != "general":
                effective_label = f"[{role.upper()}] {label}"
            else:
                effective_label = label

            if not path:
                result["errors"].append(f"Reference {i} is missing 'path'.")
                continue

            if not os.path.isabs(path):
                full_path = os.path.abspath(os.path.join(base_path, path))
            else:
                full_path = path

            if not full_path.startswith(os.path.abspath(base_path)):
                result["errors"].append(f"Reference path escapes project directory: {path}")
                continue
                
            if not os.path.exists(full_path):
                result["errors"].append(f"Reference file not found: {path}")
                continue

            try:
                # We don't necessarily want to load all image data during validation if it's a large pack
                # But ExperimentRunner does it.
                # To reuse calculate_estimated_cost, we just need the count.
                # However, for full validation we should check if it's a valid image.
                from PIL import Image
                import io
                with open(full_path, 'rb') as f:
                    data = f.read()
                checksum = hashlib.sha256(data).hexdigest()
                with Image.open(io.BytesIO(data)) as img:
                    width, height = img.size
                    mime_type = Image.MIME.get(img.format, "image/unknown")
                
                ref_objects.append(ReferenceImage(
                    path=path,
                    label=effective_label,
                    checksum=checksum,
                    mime_type=mime_type,
                    width=width,
                    height=height,
                    size_bytes=len(data),
                    data=data
                ))
            except Exception as e:
                result["errors"].append(f"Failed to process reference image {path}: {e}")

        result["info"]["references"] = ref_objects
        
        # Cost
        if shot["provider"] and shot["model"]:
            cost_info = calculate_estimated_cost(
                shot["provider"],
                shot["model"],
                shot["prompt"],
                len(ref_objects),
                shot["parameters"]
            )
            if "error" in cost_info:
                result["errors"].append(cost_info["error"])
                result["success"] = False
            else:
                result["info"]["cost"] = cost_info

        if result["errors"]:
            result["success"] = False
        return result

    def plan(self, shot_id: Optional[str] = None) -> Dict[str, Any]:
        validation = self.validate()
        if not validation["success"]:
            return validation
        
        shots = validation["info"]["shots"]
        if shot_id:
            selected_shot = next((s for s in shots if s["id"] == shot_id), None)
            if not selected_shot:
                return {"success": False, "errors": [f"Shot '{shot_id}' not found."]}
            shots = [selected_shot]

        # Enhance plan with more info
        plan_info = {
            "pack_id": self.pack_slug,
            "project": self.project_slug,
            "name": self.definition.get("name"),
            "description": self.definition.get("description"),
            "provider": self.definition.get("provider"),
            "model": self.definition.get("model"),
            "shots": shots,
            "total_estimated_cost": validation["info"]["total_estimated_cost"] if not shot_id else sum(self._validate_resolved_shot(s)["info"].get("cost", {}).get("estimated_cost", Decimal('0')) for s in shots),
            "total_estimated_requests": len(shots),
            "budget": self.definition.get("budget"),
            "output_directory": self.definition.get("output_directory")
        }
        
        return {"success": True, "plan": plan_info}

    def run(self, execute: bool = False, shot_id: Optional[str] = None, resume: bool = False) -> Dict[str, Any]:
        validation = self.validate()
        if not validation["success"]:
            return validation

        resolved_shots = validation["info"]["shots"]
        if shot_id:
            resolved_shots = [s for s in resolved_shots if s["id"] == shot_id]
            if not resolved_shots:
                return {"success": False, "errors": [f"Shot '{shot_id}' not found."]}

        execution_id = None
        if resume:
            # Try to find the latest execution for this pack
            status_info = self.get_status()
            if status_info["executions"]:
                latest_exec = status_info["executions"][0]
                execution_id = latest_exec["execution_id"]
                # Skip already completed shots in this execution
                completed_shots = {s["shot_id"] for s in latest_exec["shots"] if s["status"] == "success"}
                if not shot_id:
                    resolved_shots = [s for s in resolved_shots if s["id"] not in completed_shots]
                print(f"Resuming execution {execution_id}. Skipping {len(completed_shots)} completed shots.")
            else:
                print("No previous execution found to resume. Starting new execution.")
        
        if not execution_id:
            execution_id = f"exec-{self.pack_slug}-{int(time.time())}"
        
        results = []
        overall_success = True
        
        cumulative_cost = Decimal('0')
        cumulative_requests = 0
        
        max_requests = self.definition.get("budget", {}).get("max_requests", 999)
        max_cost = Decimal(str(self.definition.get("budget", {}).get("max_estimated_cost_usd", 100)))

        for shot in resolved_shots:
            shot_validation = self._validate_resolved_shot(shot)
            estimated_cost = shot_validation["info"].get("cost", {}).get("estimated_cost", Decimal('0'))
            
            # Check pack budget before each shot
            if cumulative_requests + 1 > max_requests:
                 print(f"Pack budget exceeded (requests: {cumulative_requests + 1} > {max_requests}). Stopping.")
                 overall_success = False
                 break
            
            if cumulative_cost + estimated_cost > max_cost:
                 print(f"Pack budget exceeded (cost: {cumulative_cost + estimated_cost} > {max_cost}). Stopping.")
                 overall_success = False
                 break

            print(f"Running shot '{shot['id']}'...")
            
            runner = ExperimentRunner(self.project_slug, f"{self.pack_slug}-{shot['id']}")
            # Construct a "virtual" definition that looks like a real experiment
            runner.definition = {
                "experiment_version": 1,
                "project": self.project_slug,
                "slug": f"{self.pack_slug}-{shot['id']}",
                "provider": shot["provider"],
                "model": shot["model"],
                "prompt": shot["prompt"],
                "references": [{"path": r["path"], "label": r.get("label", "")} for r in shot["references"]],
                "parameters": shot["parameters"],
                "budget": {
                    "max_estimated_cost_usd": float(estimated_cost * Decimal('1.2')) # Allow a small buffer per shot
                },
                "asset_pack": {
                    "slug": self.pack_slug,
                    "shot_id": shot["id"],
                    "execution_id": execution_id
                }
            }
            runner.project_id = self.project_id
            
            if execute:
                result = runner.run(execute=True)
                results.append({"shot_id": shot["id"], "result": result})
                cumulative_requests += 1
                # We should get actual cost if available, but for now we use estimated from the runner
                cumulative_cost += estimated_cost 
                if not result["success"]:
                    overall_success = False
            else:
                result = runner.dry_run()
                results.append({"shot_id": shot["id"], "result": result})
                if not result["success"]:
                    overall_success = False

        return {
            "success": overall_success,
            "execution_id": execution_id,
            "results": results
        }

    @staticmethod
    def discover_pack_slugs(project_slug: str) -> List[str]:
        packs_dir = os.path.join('projects', project_slug, 'asset-packs')
        if not os.path.exists(packs_dir):
            return []
        
        slugs = []
        try:
            for filename in os.listdir(packs_dir):
                if filename.endswith('.yaml'):
                    slugs.append(filename[:-5])
        except Exception:
            return []
        return sorted(slugs)

    def get_status(self) -> Dict[str, Any]:
        if self.project_id is None:
            self.project_id = AssetPackDiscoveryService.get_project_id(self.project_slug)
        
        executions = AssetPackDiscoveryService.get_executions(self.project_id, self.pack_slug)
            
        return {
            "pack_slug": self.pack_slug,
            "executions": executions
        }

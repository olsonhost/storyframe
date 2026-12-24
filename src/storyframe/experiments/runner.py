import yaml
import os
import hashlib
import json
from typing import List, Dict, Any, Optional
from decimal import Decimal
from PIL import Image
import io
from datetime import datetime

from ..providers.base import ReferenceImage, GenerationRequest, GenerationResult
from ..providers.registry import get_default_registry
from ..accounting.pricing import calculate_estimated_cost
from ..database import get_connection

class ExperimentRunner:
    def __init__(self, project_slug: str, experiment_slug: str):
        self.project_slug = project_slug
        self.experiment_slug = experiment_slug
        self.project_dir = os.getcwd()
        self.experiment_path = os.path.join('projects', project_slug, 'experiments', 'definitions', f'{experiment_slug}.yaml')
        self.definition = {}
        self.project_id = None

    def load(self) -> List[str]:
        errors = []
        if not self.experiment_path:
             errors.append("No experiment path or definition provided.")
             return errors

        if not os.path.exists(self.experiment_path):
            errors.append(f"Experiment definition not found: {self.experiment_path}")
            return errors

        try:
            with open(self.experiment_path, 'r') as f:
                self.definition = yaml.safe_load(f)
        except Exception as e:
            errors.append(f"Failed to parse YAML: {e}")
            return errors

        return self.validate_definition()

    def validate_definition(self) -> List[str]:
        errors = []
        # Basic schema validation
        required_fields = ['experiment_version', 'project', 'slug', 'provider', 'model', 'prompt']
        for field in required_fields:
            if field not in self.definition:
                errors.append(f"Missing required field: {field}")

        if self.definition.get('project') != self.project_slug:
            errors.append(f"Project slug mismatch: {self.definition.get('project')} != {self.project_slug}")
        
        if self.definition.get('slug') != self.experiment_slug:
            errors.append(f"Experiment slug mismatch: {self.definition.get('slug')} != {self.experiment_slug}")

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

        # 2. Provider validation
        registry = get_default_registry()
        provider_name = self.definition.get('provider')
        provider = registry.get(provider_name)
        if not provider:
            result["errors"].append(f"Provider '{provider_name}' not found or not configured.")
            result["success"] = False
        else:
            param_errors = provider.validate_parameters(self.definition.get('parameters', {}))
            result["errors"].extend(param_errors)
            if param_errors:
                result["success"] = False

        # 3. Reference images validation
        references = self.definition.get('references', [])
        ref_objects = []
        checksums = set()
        paths = set()
        
        for i, ref in enumerate(references):
            path = ref.get('path')
            label = ref.get('label', f"Ref {i+1}")
            
            if not path:
                result["errors"].append(f"Reference {i} is missing 'path'.")
                continue
            
            # Resolve path safely
            # If path is not absolute, assume it's relative to the project directory projects/{slug}
            base_path = os.path.join(self.project_dir, 'projects', self.project_slug)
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
                
            if path in paths:
                 result["errors"].append(f"Duplicate reference path detected: {path}")
            paths.add(path)

            try:
                with open(full_path, 'rb') as f:
                    data = f.read()
                    
                checksum = hashlib.sha256(data).hexdigest()
                if checksum in checksums:
                    result["warnings"].append(f"Duplicate file checksum detected for {path}")
                checksums.add(checksum)
                
                with Image.open(io.BytesIO(data)) as img:
                    width, height = img.size
                    mime_type = Image.MIME.get(img.format, "image/unknown")
                    
                ref_objects.append(ReferenceImage(
                    path=path,
                    label=label,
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
        if not ref_objects and references:
             result["success"] = False

        # 4. Budget and cost estimation
        cost_info = calculate_estimated_cost(
            provider_name,
            self.definition.get('model'),
            self.definition.get('prompt', ''),
            len(ref_objects),
            self.definition.get('parameters', {})
        )
        
        if "error" in cost_info:
            result["errors"].append(cost_info["error"])
            result["success"] = False
        else:
            result["info"]["cost"] = cost_info
            
            budget = self.definition.get('budget', {})
            max_cost = Decimal(str(budget.get('max_estimated_cost_usd', 0)))
            if cost_info["estimated_cost"] > max_cost:
                result["errors"].append(f"Estimated cost {cost_info['estimated_cost']} exceeds budget {max_cost}")
                result["success"] = False
        
        # 5. Credentials check
        if provider_name == 'gemini' and not os.getenv('GEMINI_API_KEY'):
             result["warnings"].append("GEMINI_API_KEY is missing. Live execution will fail.")

        if result["errors"]:
            result["success"] = False
            
        return result

    def dry_run(self) -> Dict[str, Any]:
        validation = self.validate()
        if not validation["success"]:
            return validation
        
        validation["info"]["dry_run"] = True
        return validation

    def run(self, execute: bool = False) -> Dict[str, Any]:
        validation = self.validate()
        if not validation["success"]:
            return validation
        
        if not execute:
            return self.dry_run()

        # Real execution
        registry = get_default_registry()
        provider = registry.get(self.definition.get('provider'))
        
        request = GenerationRequest(
            provider=self.definition.get('provider'),
            model=self.definition.get('model'),
            prompt=self.definition.get('prompt'),
            references=validation["info"]["references"],
            parameters=self.definition.get('parameters', {}),
            correlation_id=f"exp-{self.experiment_slug}-{int(datetime.now().timestamp())}"
        )

        # Database: Create job
        conn = get_connection()
        job_id = None
        attempt_id = None
        try:
            cursor = conn.cursor()
            
            # Status: 3 = Processing
            sql_job = """
            INSERT INTO jobs (project_id, job_type, status, provider, model, prompt, input_json, estimated_cost, currency, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """
            cursor.execute(sql_job, (
                self.project_id,
                'experiment_image_gen',
                3, 
                request.provider,
                request.model,
                request.prompt,
                json.dumps(self.definition),
                validation["info"]["cost"]["estimated_cost"],
                validation["info"]["cost"]["currency"]
            ))
            job_id = cursor.lastrowid
            
            sql_attempt = """
            INSERT INTO job_attempts (job_id, attempt_number, status, provider, model, submitted_prompt, reference_snapshot_json, started_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
            """
            ref_snapshot = [{
                'path': r.path, 'label': r.label, 'checksum': r.checksum, 
                'width': r.width, 'height': r.height, 'mime_type': r.mime_type
            } for r in request.references]
            
            cursor.execute(sql_attempt, (
                job_id, 1, 3, request.provider, request.model, request.prompt, json.dumps(ref_snapshot)
            ))
            attempt_id = cursor.lastrowid
            conn.commit()
        except Exception as e:
            conn.rollback()
            return {"success": False, "errors": [f"Database error before API request: {e}"]}
        finally:
            conn.close()

        # API Call
        result: GenerationResult = provider.generate(request)
        
        # Database: Update job and attempt
        conn = get_connection()
        try:
            cursor = conn.cursor()
            
            # Status: 2 = Done, 9 = Error
            final_status = 2 if result.status == "success" else 9
            
            sql_update_attempt = """
            UPDATE job_attempts SET 
                status = %s, 
                response_json = %s, 
                duration_ms = %s,
                error_message = %s,
                completed_at = NOW()
            WHERE id = %s
            """
            cursor.execute(sql_update_attempt, (
                final_status,
                json.dumps(result.metadata),
                result.duration_ms,
                result.error_message,
                attempt_id
            ))
            
            sql_update_job = """
            UPDATE jobs SET status = %s, result_json = %s, completed_at = NOW()
            WHERE id = %s
            """
            cursor.execute(sql_update_job, (
                final_status,
                json.dumps({'image_count': len(result.images)}),
                job_id
            ))
            
            # Save images and create records
            image_records = []
            for i, img_data in enumerate(result.images):
                # Storage
                ext = img_data['mime_type'].split('/')[-1]
                if ext == 'jpeg': ext = 'jpg'
                
                rel_dir = os.path.join('projects', self.project_slug, 'experiments', 'results', self.experiment_slug, f"job-{job_id:06d}", f"attempt-001")
                os.makedirs(rel_dir, exist_ok=True)
                
                filename = f"image-{i+1:03d}.{ext}"
                rel_path = os.path.join(rel_dir, filename)
                full_path = os.path.join(self.project_dir, rel_path)
                
                with open(full_path, 'wb') as f:
                    f.write(img_data['data'])
                
                checksum = hashlib.sha256(img_data['data']).hexdigest()
                
                # Image record
                sql_image = """
                INSERT INTO images (project_id, job_attempt_id, local_path, file_checksum, mime_type, provider, model, prompt, approval_status, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """
                # approval_status: 0 = Unreviewed
                cursor.execute(sql_image, (
                    self.project_id, attempt_id, rel_path, checksum, img_data['mime_type'],
                    request.provider, request.model, request.prompt, 0
                ))
                image_records.append(rel_path)

            # Usage ledger
            if result.usage or result.status == "success":
                sql_usage = """
                INSERT INTO usage_ledger (project_id, job_id, job_attempt_id, provider, model, operation, input_tokens, output_tokens, image_count, estimated_cost, currency, incurred_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
                """
                input_tokens = result.usage.get('prompt_token_count', validation["info"]["cost"]["input_tokens"])
                output_tokens = result.usage.get('candidates_token_count', validation["info"]["cost"]["output_tokens"])
                
                cursor.execute(sql_usage, (
                    self.project_id, job_id, attempt_id, request.provider, request.model, 'image_generation',
                    input_tokens, output_tokens, len(result.images),
                    validation["info"]["cost"]["estimated_cost"], validation["info"]["cost"]["currency"]
                ))

            conn.commit()
            return {
                "success": result.status == "success",
                "job_id": job_id,
                "images": image_records,
                "error": result.error_message
            }
            
        except Exception as e:
            conn.rollback()
            return {"success": False, "errors": [f"Database error after API request: {e}"]}
        finally:
            conn.close()

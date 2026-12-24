import json
from typing import Dict, Any, List
from decimal import Decimal
from ..database import get_connection

class AssetPackDiscoveryService:
    @staticmethod
    def get_project_id(project_slug: str) -> int:
        conn = get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM projects WHERE slug = %s", (project_slug,))
            project = cursor.fetchone()
            if not project:
                raise ValueError(f"Project '{project_slug}' not found.")
            return project['id']
        finally:
            conn.close()

    @staticmethod
    def get_executions(project_id: int, pack_slug: str) -> List[Dict[str, Any]]:
        conn = get_connection()
        executions = {}
        try:
            cursor = conn.cursor(dictionary=True)
            
            # Fetch jobs, attempts, usage, and images in a more comprehensive way
            # We join them to get a complete picture per shot.
            sql = """
            SELECT 
                j.id as job_id, j.status as job_status, j.provider, j.model, 
                j.estimated_cost, j.currency, j.created_at, j.input_json, j.completed_at as job_completed_at,
                ja.id as attempt_id, ja.attempt_number, ja.status as attempt_status, ja.started_at, ja.completed_at as attempt_completed_at,
                ul.estimated_cost as actual_cost,
                img.local_path as image_path
            FROM jobs j
            LEFT JOIN job_attempts ja ON j.id = ja.job_id
            LEFT JOIN usage_ledger ul ON ja.id = ul.job_attempt_id
            LEFT JOIN images img ON ja.id = img.job_attempt_id
            WHERE j.project_id = %s AND j.job_type = 'experiment_image_gen'
            ORDER BY j.created_at DESC, ja.attempt_number DESC
            """
            cursor.execute(sql, (project_id,))
            rows = cursor.fetchall()
            
            for row in rows:
                try:
                    input_data = json.loads(row["input_json"]) if isinstance(row["input_json"], str) else row["input_json"]
                    ap_info = input_data.get("asset_pack", {})
                    if ap_info.get("slug") == pack_slug:
                        exec_id = ap_info.get("execution_id", "unknown")
                        shot_id = ap_info.get("shot_id", "unknown")
                        
                        if exec_id not in executions:
                            executions[exec_id] = {
                                "execution_id": exec_id,
                                "created_at": row["created_at"],
                                "status": "unknown",
                                "shots": {}
                            }
                        
                        shot_key = shot_id
                        if shot_key not in executions[exec_id]["shots"]:
                            executions[exec_id]["shots"][shot_key] = {
                                "shot_id": shot_id,
                                "job_id": row["job_id"],
                                "status": "pending",
                                "attempts": {},
                                "created_at": row["created_at"],
                                "estimated_cost": row["estimated_cost"],
                                "actual_cost": Decimal("0.0"),
                                "images": []
                            }
                        
                        shot = executions[exec_id]["shots"][shot_key]
                        
                        # Add attempt info
                        if row["attempt_id"]:
                            att_num = row["attempt_number"]
                            # Use (job_id, attempt_number) as key to be unique across possible multiple jobs
                            att_key = (row["job_id"], att_num)
                            if att_key not in shot["attempts"]:
                                shot["attempts"][att_key] = {
                                    "job_id": row["job_id"],
                                    "attempt_number": att_num,
                                    "status": AssetPackDiscoveryService._map_status(row["attempt_status"]),
                                    "started_at": row["started_at"],
                                    "completed_at": row["attempt_completed_at"],
                                    "actual_cost": row["actual_cost"] or Decimal("0.0")
                                }
                                # Sum up actual cost for the shot
                                if row["actual_cost"]:
                                    shot["actual_cost"] += row["actual_cost"]
                            
                            if row["image_path"] and row["image_path"] not in shot["images"]:
                                shot["images"].append(row["image_path"])

                        # Update shot status based on latest job/attempt
                        shot["status"] = AssetPackDiscoveryService._map_status(row["job_status"])
                except Exception:
                    continue
            
            # Post-process to flatten and sort
            final_executions = []
            for exec_data in executions.values():
                # Convert shots dict to list
                shot_list = list(exec_data["shots"].values())
                exec_data["shots"] = shot_list
                
                # Determine execution status
                total_shots = len(shot_list)
                success_shots = sum(1 for s in shot_list if s["status"] == "success")
                error_shots = sum(1 for s in shot_list if s["status"] == "error")
                
                if success_shots == total_shots:
                    exec_data["status"] = "success"
                elif error_shots > 0:
                    exec_data["status"] = "failed"
                else:
                    exec_data["status"] = "in_progress"
                
                exec_data["completed_count"] = success_shots
                exec_data["total_count"] = total_shots
                
                final_executions.append(exec_data)
                
            return sorted(final_executions, key=lambda x: x["created_at"], reverse=True)
            
        finally:
            conn.close()

    @staticmethod
    def _map_status(db_status: int) -> str:
        if db_status == 2: return "success"
        if db_status == 9: return "error"
        if db_status == 3: return "processing"
        return "pending"

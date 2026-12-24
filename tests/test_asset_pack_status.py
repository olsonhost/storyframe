import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
import yaml
import json
from decimal import Decimal
from storyframe.assets.runner import AssetPackRunner
from storyframe.providers.base import GenerationResult

class TestAssetPackStatus(unittest.TestCase):
    def setUp(self):
        self.project_slug = "status_test_project"
        self.pack_slug = "status_test_pack"
        self.base_dir = os.path.join("projects", self.project_slug)
        self.pack_dir = os.path.join(self.base_dir, "asset-packs")
        os.makedirs(self.pack_dir, exist_ok=True)
        
        # Create a dummy reference image
        self.ref_dir = os.path.join(self.base_dir, "assets", "references")
        os.makedirs(self.ref_dir, exist_ok=True)
        self.ref_path = os.path.join("assets", "references", "ref1.png")
        self.full_ref_path = os.path.join(self.base_dir, self.ref_path)
        
        from PIL import Image
        img = Image.new('RGB', (10, 10), color='blue')
        img.save(self.full_ref_path, format='PNG')

        self.pack_file = os.path.join(self.pack_dir, f"{self.pack_slug}.yaml")
        self.definition = {
            "asset_pack_version": 1,
            "project": self.project_slug,
            "slug": self.pack_slug,
            "name": "Status Test Pack",
            "provider": "gemini",
            "model": "gemini-3-pro-image",
            "output_directory": "assets/references/test",
            "shots": [
                {"id": "shot1", "filename": "shot1.png", "prompt": "p1"},
                {"id": "shot2", "filename": "shot2.png", "prompt": "p2"}
            ],
            "budget": {"max_requests": 5, "max_estimated_cost_usd": 1.0}
        }
        with open(self.pack_file, 'w') as f:
            yaml.dump(self.definition, f)
            
        # Mock database connection
        self.mock_conn = MagicMock()
        self.mock_cursor = MagicMock()
        self.mock_conn.cursor.return_value = self.mock_cursor
        
        self.patches = [
            patch('storyframe.assets.runner.get_connection', return_value=self.mock_conn),
            patch('storyframe.assets.discovery.get_connection', return_value=self.mock_conn),
            patch('storyframe.experiments.runner.get_connection', return_value=self.mock_conn),
            patch('storyframe.database.get_connection', return_value=self.mock_conn)
        ]
        for p in self.patches:
            p.start()
        
        # Set fake API key
        self.env_patcher = patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"})
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()
        for p in self.patches:
            p.stop()
        if os.path.exists(self.base_dir):
            shutil.rmtree(self.base_dir)

    def test_status_reproduction_bug(self):
        """
        Verify the fix where get_status() no longer requires prior validate() call.
        """
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        
        # Mock project ID lookup
        self.mock_cursor.fetchone.return_value = {'id': 123}
        
        # Mock jobs data
        self.mock_cursor.fetchall.return_value = [
            {
                "job_id": 1,
                "job_status": 2,
                "provider": "gemini",
                "model": "m1",
                "estimated_cost": Decimal("0.1"),
                "currency": "USD",
                "created_at": "2026-12-24 10:00:00",
                "input_json": json.dumps({
                    "asset_pack": {
                        "slug": self.pack_slug,
                        "shot_id": "shot1",
                        "execution_id": "exec-1"
                    }
                }),
                "job_completed_at": "2026-12-24 10:01:00",
                "attempt_id": 1,
                "attempt_number": 1,
                "attempt_status": 2,
                "started_at": "2026-12-24 10:00:05",
                "attempt_completed_at": "2026-12-24 10:01:00",
                "actual_cost": Decimal("0.1"),
                "image_path": "path/to/img.png"
            }
        ]
        
        # Call get_status() directly (as the CLI does)
        status = runner.get_status()
        
        # Verify that the project ID was looked up
        self.assertEqual(runner.project_id, 123)
        
        # Check if status correctly identified the execution
        self.assertEqual(len(status['executions']), 1)
        self.assertEqual(status['executions'][0]['execution_id'], "exec-1")

    @patch('storyframe.assets.runner.get_default_registry')
    @patch('storyframe.experiments.runner.get_default_registry')
    def test_workflow_repro(self, mock_registry_exp, mock_registry_ap):
        """
        Requirement 9: Add a regression test covering this exact workflow:
        - Execute one shot using a mocked provider.
        - Resume the execution.
        - Complete the remaining shots.
        - Query status.
        - Verify that all shots appear as successful under the same execution ID.
        """
        # Set up mocks for execution
        mock_provider = MagicMock()
        mock_provider.validate_parameters.return_value = []
        mock_registry = MagicMock()
        mock_registry.get.return_value = mock_provider
        mock_registry_ap.return_value = mock_registry
        mock_registry_exp.return_value = mock_registry
        
        mock_result = GenerationResult(
            provider="gemini", requested_model="m1", status="success",
            images=[{'data': b'img', 'mime_type': 'image/png'}],
            usage={}
        )
        mock_provider.generate.return_value = mock_result
        
        # Mock DB for ExperimentRunner and AssetPackRunner
        self.mock_cursor.fetchone.return_value = {'id': 123} # Project ID
        self.mock_cursor.lastrowid = 10
        
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        
        # 1. Execute one shot
        res1 = runner.run(execute=True, shot_id="shot1")
        self.assertTrue(res1['success'])
        exec_id = res1['execution_id']
        
        # 2. Resume execution
        # For resume to work, get_status must return the previous execution
        # We need to mock get_status to return the job we just "created"
        
        # Before calling resume, we must mock the jobs query in get_status
        self.mock_cursor.fetchall.return_value = [
            {
                "job_id": 10, "job_status": 2, "provider": "gemini", "model": "m1",
                "estimated_cost": Decimal("0.1"), "currency": "USD",
                "created_at": "2026-12-24 11:00:00",
                "input_json": json.dumps({
                    "asset_pack": {
                        "slug": self.pack_slug,
                        "shot_id": "shot1",
                        "execution_id": exec_id
                    }
                }),
                "job_completed_at": "2026-12-24 11:01:00",
                "attempt_id": 10, "attempt_number": 1, "attempt_status": 2,
                "started_at": "2026-12-24 11:00:05", "attempt_completed_at": "2026-12-24 11:01:00",
                "actual_cost": Decimal("0.1"), "image_path": "shot1.png"
            }
        ]
        
        res2 = runner.run(execute=True, resume=True)
        self.assertTrue(res2['success'])
        self.assertEqual(res2['execution_id'], exec_id)
        # Should have run only shot2
        self.assertEqual(len(res2['results']), 1)
        self.assertEqual(res2['results'][0]['shot_id'], 'shot2')
        
        # 3. Query status
        # Update mock to return both jobs
        self.mock_cursor.fetchall.return_value.append({
                "job_id": 11, "job_status": 2, "provider": "gemini", "model": "m1",
                "estimated_cost": Decimal("0.1"), "currency": "USD",
                "created_at": "2026-12-24 11:05:00",
                "input_json": json.dumps({
                    "asset_pack": {
                        "slug": self.pack_slug,
                        "shot_id": "shot2",
                        "execution_id": exec_id
                    }
                }),
                "job_completed_at": "2026-12-24 11:06:00",
                "attempt_id": 11, "attempt_number": 1, "attempt_status": 2,
                "started_at": "2026-12-24 11:05:05", "attempt_completed_at": "2026-12-24 11:06:00",
                "actual_cost": Decimal("0.1"), "image_path": "shot2.png"
        })
        
        # We need to call validate() manually to fix the bug for now, 
        # or just test that it's NOT fixed yet.
        # But wait, the requirement is to fix it.
        
        # To simulate the CLI 'status' command, we just call get_status()
        status = runner.get_status()
        
        # Check if shots appear correctly
        self.assertEqual(len(status['executions']), 1)
        self.assertEqual(status['executions'][0]['execution_id'], exec_id)
        self.assertEqual(len(status['executions'][0]['shots']), 2)

if __name__ == '__main__':
    unittest.main()

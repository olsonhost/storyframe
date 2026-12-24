import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
import yaml
import json
from decimal import Decimal
from storyframe.assets.runner import AssetPackRunner
from storyframe.providers.base import GenerationResult, ReferenceImage

class TestAssetPacks(unittest.TestCase):
    def setUp(self):
        self.project_slug = "test_project"
        self.pack_slug = "test_pack"
        self.base_dir = os.path.join("projects", self.project_slug)
        self.pack_dir = os.path.join(self.base_dir, "asset-packs")
        os.makedirs(self.pack_dir, exist_ok=True)
        
        # Create a dummy reference image
        self.ref_dir = os.path.join(self.base_dir, "assets", "references")
        os.makedirs(self.ref_dir, exist_ok=True)
        self.ref_path = os.path.join("assets", "references", "ref1.png")
        self.full_ref_path = os.path.join(self.base_dir, self.ref_path)
        
        # Create a tiny valid PNG
        from PIL import Image
        import io
        img = Image.new('RGB', (100, 100), color='red')
        img.save(self.full_ref_path, format='PNG')

        self.pack_file = os.path.join(self.pack_dir, f"{self.pack_slug}.yaml")
        self.definition = {
            "asset_pack_version": 1,
            "project": self.project_slug,
            "slug": self.pack_slug,
            "name": "Test Pack",
            "description": "A test asset pack",
            "provider": "gemini",
            "model": "gemini-3-pro-image",
            "output_directory": "assets/references/test",
            "shared_references": [
                {"path": self.ref_path, "label": "Shared Identity", "role": "identity"}
            ],
            "shared_prompt": "Shared prompt part.",
            "parameters": {
                "aspect_ratio": "16:9",
                "image_size": "1K"
            },
            "shots": [
                {
                    "id": "shot1",
                    "filename": "shot1.png",
                    "prompt": "Shot 1 prompt."
                },
                {
                    "id": "shot2",
                    "filename": "shot2.png",
                    "prompt": "Shot 2 prompt."
                }
            ],
            "budget": {
                "max_requests": 5,
                "max_estimated_cost_usd": 1.0
            }
        }
        with open(self.pack_file, 'w') as f:
            yaml.dump(self.definition, f)
            
        # Mock database connection
        self.db_patcher = patch('storyframe.assets.runner.get_connection')
        self.mock_get_conn = self.db_patcher.start()
        self.mock_conn = MagicMock()
        self.mock_get_conn.return_value = self.mock_conn
        
        # Mock project ID
        self.mock_cursor = self.mock_conn.cursor.return_value
        self.mock_cursor.fetchone.return_value = {'id': 123}
        self.mock_cursor.lastrowid = 1
        
        # Mocking for ExperimentRunner as well
        self.exp_db_patcher = patch('storyframe.experiments.runner.get_connection')
        self.mock_exp_get_conn = self.exp_db_patcher.start()
        self.mock_exp_get_conn.return_value = self.mock_conn

        # Set fake API key
        self.env_patcher = patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"})
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()
        self.db_patcher.stop()
        self.exp_db_patcher.stop()
        if os.path.exists("projects/test_project"):
            shutil.rmtree("projects/test_project")

    def test_load_pack(self):
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        errors = runner.load()
        self.assertEqual(len(errors), 0)
        self.assertEqual(runner.definition['slug'], self.pack_slug)

    def test_validate_success(self):
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        result = runner.validate()
        self.assertTrue(result['success'], f"Validation failed: {result['errors']}")
        self.assertEqual(len(result['info']['shots']), 2)

    def test_resolve_shot(self):
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        shot = runner._resolve_shot(runner.definition['shots'][0])
        self.assertEqual(shot['id'], 'shot1')
        self.assertIn("Shared prompt part.", shot['prompt'])
        self.assertIn("Shot 1 prompt.", shot['prompt'])
        self.assertEqual(len(shot['references']), 1)
        self.assertEqual(shot['references'][0]['path'], self.ref_path)

    def test_path_safety(self):
        # Test output directory escape
        self.definition['output_directory'] = '../../secret'
        with open(self.pack_file, 'w') as f:
            yaml.dump(self.definition, f)
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        result = runner.validate()
        self.assertFalse(result['success'])
        self.assertTrue(any("escapes project directory" in err for err in result['errors']))

    def test_duplicate_shot_ids(self):
        self.definition['shots'].append({"id": "shot1", "filename": "other.png"})
        with open(self.pack_file, 'w') as f:
            yaml.dump(self.definition, f)
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        result = runner.validate()
        self.assertFalse(result['success'])
        self.assertTrue(any("Duplicate shot ID: shot1" in err for err in result['errors']))

    def test_budget_enforcement_plan(self):
        self.definition['budget']['max_estimated_cost_usd'] = 0.01 # Too low
        with open(self.pack_file, 'w') as f:
            yaml.dump(self.definition, f)
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        result = runner.validate()
        self.assertFalse(result['success'])
        self.assertTrue(any("exceeds pack budget" in err for err in result['errors']))

    @patch('storyframe.assets.runner.get_default_registry')
    @patch('storyframe.experiments.runner.get_default_registry')
    def test_run_execute_mock(self, mock_get_registry_exp, mock_get_registry_ap):
        mock_provider = MagicMock()
        mock_provider.validate_parameters.return_value = []
        mock_registry = MagicMock()
        mock_registry.get.return_value = mock_provider
        mock_get_registry_ap.return_value = mock_registry
        mock_get_registry_exp.return_value = mock_registry
        
        mock_result = GenerationResult(
            provider="gemini",
            requested_model="gemini-3-pro-image",
            status="success",
            images=[{
                'data': b'fake_image_data',
                'mime_type': 'image/png'
            }],
            usage={'prompt_token_count': 100, 'candidates_token_count': 1120}
        )
        mock_provider.generate.return_value = mock_result
        
        runner = AssetPackRunner(self.project_slug, self.pack_slug)
        runner.load()
        
        result = runner.run(execute=True)
        self.assertTrue(result['success'], f"Execution failed: {result}")
        self.assertEqual(len(result['results']), 2)
        
        # Verify shot1 and shot2 results
        self.assertEqual(result['results'][0]['shot_id'], 'shot1')
        self.assertTrue(result['results'][0]['result']['success'])

    def test_list_packs(self):
        slugs = AssetPackRunner.discover_pack_slugs(self.project_slug)
        self.assertIn(self.pack_slug, slugs)

if __name__ == '__main__':
    unittest.main()

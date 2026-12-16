import unittest
from unittest.mock import MagicMock, patch
import os
import shutil
import yaml
import json
from decimal import Decimal
from storyframe.experiments.runner import ExperimentRunner
from storyframe.providers.base import GenerationResult
from storyframe.providers.gemini import GeminiProvider

class TestExperiments(unittest.TestCase):
    def setUp(self):
        self.project_slug = "test_project"
        self.exp_slug = "test_exp"
        self.base_dir = os.path.join("projects", self.project_slug)
        self.exp_dir = os.path.join(self.base_dir, "experiments", "definitions")
        os.makedirs(self.exp_dir, exist_ok=True)
        
        self.exp_file = os.path.join(self.exp_dir, f"{self.exp_slug}.yaml")
        self.definition = {
            "experiment_version": 1,
            "project": self.project_slug,
            "slug": self.exp_slug,
            "provider": "gemini",
            "model": "gemini-3.1-flash-image",
            "prompt": "A test prompt",
            "references": [],
            "parameters": {
                "aspect_ratio": "16:9",
                "image_size": "1K"
            },
            "budget": {
                "max_requests": 1,
                "max_estimated_cost_usd": 0.50
            }
        }
        with open(self.exp_file, 'w') as f:
            yaml.dump(self.definition, f)
            
        # Mock database connection
        self.db_patcher = patch('storyframe.experiments.runner.get_connection')
        self.mock_get_conn = self.db_patcher.start()
        self.mock_conn = MagicMock()
        self.mock_get_conn.return_value = self.mock_conn
        
        # Mock project ID
        self.mock_cursor = self.mock_conn.cursor.return_value
        self.mock_cursor.fetchone.return_value = {'id': 123}
        self.mock_cursor.lastrowid = 1
        
        # Set fake API key for provider registration
        self.env_patcher = patch.dict(os.environ, {"GEMINI_API_KEY": "fake_key"})
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()
        self.db_patcher.stop()
        if os.path.exists("projects/test_project"):
            shutil.rmtree("projects/test_project")
        if os.path.exists(f"projects/{self.project_slug}/experiments/results/{self.exp_slug}"):
            shutil.rmtree(f"projects/{self.project_slug}/experiments/results/{self.exp_slug}")

    def test_load_experiment(self):
        runner = ExperimentRunner(self.project_slug, self.exp_slug)
        errors = runner.load()
        self.assertEqual(len(errors), 0)
        self.assertEqual(runner.definition['slug'], self.exp_slug)

    def test_validate_success(self):
        runner = ExperimentRunner(self.project_slug, self.exp_slug)
        runner.load()
        result = runner.validate()
        if not result['success']:
            print(f"Validation errors: {result['errors']}")
        self.assertTrue(result['success'])
        self.assertEqual(result['info']['cost']['currency'], 'USD')

    def test_validate_missing_file(self):
        runner = ExperimentRunner(self.project_slug, "nonexistent")
        errors = runner.load()
        self.assertIn("Experiment definition not found", errors[0])

    @patch('storyframe.providers.gemini.genai.Client')
    def test_run_dry_run(self, mock_client):
        runner = ExperimentRunner(self.project_slug, self.exp_slug)
        runner.load()
        result = runner.run(execute=False)
        self.assertTrue(result['success'])
        self.assertTrue(result['info']['dry_run'])

    @patch('storyframe.experiments.runner.get_default_registry')
    def test_run_execute_mock(self, mock_get_registry):
        mock_provider = MagicMock()
        mock_provider.validate_parameters.return_value = []
        mock_registry = MagicMock()
        mock_registry.get.return_value = mock_provider
        mock_get_registry.return_value = mock_registry
        
        mock_result = GenerationResult(
            provider="gemini",
            requested_model="gemini-3.1-flash-image",
            status="success",
            images=[{
                'data': b'fake_image_data',
                'mime_type': 'image/png'
            }],
            usage={'prompt_token_count': 100, 'candidates_token_count': 1120}
        )
        mock_provider.generate.return_value = mock_result
        
        runner = ExperimentRunner(self.project_slug, self.exp_slug)
        runner.load()
        
        result = runner.run(execute=True)
        if not result['success']:
            print(f"Execution result: {result}")
            
        self.assertTrue(result['success'])
        self.assertEqual(len(result['images']), 1)
        self.assertTrue(os.path.exists(result['images'][0]))
        
        # Verify database calls
        self.assertTrue(self.mock_cursor.execute.called)
        
    def test_path_traversal_protection(self):
        # Add a reference with a path traversal attempt
        self.definition['references'] = [{'path': '../../secret.txt', 'label': 'evil'}]
        with open(self.exp_file, 'w') as f:
            yaml.dump(self.definition, f)
            
        runner = ExperimentRunner(self.project_slug, self.exp_slug)
        runner.load()
        result = runner.validate()
        self.assertFalse(result['success'])
        self.assertTrue(any("escapes project directory" in err for err in result['errors']))

if __name__ == '__main__':
    unittest.main()

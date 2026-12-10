import unittest
import os
import shutil
import tempfile
import json
from storyframe.manifest import validate_manifest, ManifestError
from storyframe.inspector import get_sha256, inspect_manuscript, inspect_audio

class TestManifest(unittest.TestCase):
    def test_valid_manifest(self):
        data = {
            'manifest_version': 1,
            'project': {'slug': 'test', 'name': 'Test', 'language': 'en'},
            'books': [
                {
                    'sequence': 1, 'slug': 'b1', 'title': 'B1', 
                    'manuscript': 'm.md', 'audio': 'a.mp3'
                }
            ]
        }
        validate_manifest(data, 'test')

    def test_mismatch_slug(self):
        data = {
            'manifest_version': 1,
            'project': {'slug': 'wrong', 'name': 'Test', 'language': 'en'},
            'books': []
        }
        with self.assertRaises(ManifestError):
            validate_manifest(data, 'test')

    def test_duplicate_slug(self):
        data = {
            'manifest_version': 1,
            'project': {'slug': 'test', 'name': 'Test', 'language': 'en'},
            'books': [
                {'sequence': 1, 'slug': 'b1', 'title': 'B1', 'manuscript': 'm1.md', 'audio': 'a1.mp3'},
                {'sequence': 2, 'slug': 'b1', 'title': 'B2', 'manuscript': 'm2.md', 'audio': 'a2.mp3'}
            ]
        }
        with self.assertRaisesRegex(ManifestError, "Duplicate book slug"):
            validate_manifest(data, 'test')

class TestInspector(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.ms_path = os.path.join(self.test_dir, 'test.md')
        with open(self.ms_path, 'w', encoding='utf-8') as f:
            f.write("Hello world. This is a test.")

    def tearDown(self):
        shutil.rmtree(self.test_dir)

    def test_checksum(self):
        c1 = get_sha256(self.ms_path)
        c2 = get_sha256(self.ms_path)
        self.assertEqual(c1, c2)
        self.assertEqual(len(c1), 64)

    def test_manuscript_word_count(self):
        meta = inspect_manuscript(self.ms_path, self.test_dir)
        self.assertEqual(meta['word_count'], 6)
        self.assertEqual(meta['format'], 'md')

if __name__ == '__main__':
    unittest.main()

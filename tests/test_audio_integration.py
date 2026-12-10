import unittest
import os
from storyframe.inspector import inspect_audio

class TestAudioIntegration(unittest.TestCase):
    def test_inspect_real_audio(self):
        # Use one of the lorelei files
        file_path = 'projects/lorelei/audio/01-moving-day.mp3'
        if not os.path.exists(file_path):
            self.skipTest("Lorelei audio file not found")
            
        meta = inspect_audio(file_path, 'projects/lorelei')
        self.assertIn('duration_ms', meta)
        self.assertGreater(meta['duration_ms'], 0)
        self.assertEqual(meta['codec'], 'mp3')

if __name__ == '__main__':
    unittest.main()

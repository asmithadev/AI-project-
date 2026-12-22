from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from setup_sample import complete, fetch


class SampleTests(unittest.TestCase):
    def test_truncated_assets_are_rejected_and_preserved(self):
        with TemporaryDirectory() as folder:
            for key, header in [("wave", b"\x89PNG\r\n\x1a\n"), ("band", b"\xff\xd8"),
                                ("chapter", b"%PDF-1.6")]:
                path = Path(folder) / key
                path.write_bytes(header + bytes(8192))
                self.assertFalse(complete(key, path))
                with self.assertRaises(ValueError):
                    fetch(key, path)
                self.assertEqual(path.read_bytes(), header + bytes(8192))

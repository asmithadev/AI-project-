import unittest

from chunks import chunk_pages


class ChunkTests(unittest.TestCase):
    def test_page_numbers_and_whitespace(self):
        self.assertEqual(list(chunk_pages([" ", "one\ntwo"])),
                         [{"page": 2, "text": "one two"}])

    def test_overlap_without_duplicate_tail(self):
        chunks = list(chunk_pages(["a b c d e"], size=3, overlap=1))
        self.assertEqual([c["text"] for c in chunks], ["a b c", "c d e"])

    def test_invalid_stride(self):
        with self.assertRaises(ValueError):
            list(chunk_pages(["text"], size=2, overlap=2))

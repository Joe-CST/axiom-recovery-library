from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aifeow.retrieval import KnowledgeIndex, chunk_text, html_to_text  # noqa: E402


class RetrievalTests(unittest.TestCase):
    def test_html_excludes_scripts(self) -> None:
        self.assertEqual(html_to_text("<h1>Water</h1><script>bad()</script><p>Boil it.</p>"), "Water\n\nBoil it.")

    def test_chunks_long_text(self) -> None:
        chunks = chunk_text("\n\n".join(["water treatment paragraph " * 20] * 8), target=300, overlap=30)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(chunk.strip() for chunk in chunks))

    def test_index_and_search(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "water.md").write_text(
                "# Safe water\n\nBoiling kills many disease-causing organisms. Store treated water in a clean container.",
                encoding="utf-8",
            )
            index = KnowledgeIndex(root / "index.sqlite3")
            try:
                result = index.index_tree(root)
                self.assertEqual(result["updated"], 1)
                hits = index.search("How should I store treated drinking water?")
                self.assertTrue(hits)
                self.assertEqual(hits[0].source, "water.md")
                self.assertIn("treated water", hits[0].text)
            finally:
                index.close()


if __name__ == "__main__":
    unittest.main()

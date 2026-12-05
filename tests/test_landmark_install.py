import hashlib
import importlib.machinery
import importlib.util
import lzma
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/prepper-download-landmarks"
LOADER = importlib.machinery.SourceFileLoader("install_landmarks", str(SCRIPT))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
INSTALLER = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(INSTALLER)


class LandmarkInstallTest(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.data = Path(directory) / "data"
        self.manifest = Path(directory) / "manifest"
        self.cache = self.data / ".download-test"
        self.cache.mkdir(parents=True)
        (self.manifest / "licenses").mkdir(parents=True)
        (self.manifest / "coverage.json").write_text("{}", encoding="utf-8")
        (self.manifest / "README.md").write_text("Data sources", encoding="utf-8")
        (self.manifest / "licenses" / "notice.txt").write_text("Attribution", encoding="utf-8")
        self.enterContext(patch.object(INSTALLER, "DATA", self.data))
        self.enterContext(patch.object(INSTALLER, "MANIFEST", self.manifest))
        self.enterContext(patch.dict(os.environ, {"PREPPER_RESERVE_GIB": "0"}))
        self.assembled = b"first chunk second chunk"
        self.metadata = {"release": "test", "bytes": len(self.assembled),
                         "sha256": hashlib.sha256(self.assembled).hexdigest(), "parts": []}
        for index, content in enumerate((b"first chunk ", b"second chunk"), 1):
            name = f"part-{index}.xz"
            packed = lzma.compress(content)
            (self.cache / name).write_bytes(packed)
            self.metadata["parts"].append({"name": name, "bytes": len(content), "size": len(packed),
                                           "sha256": hashlib.sha256(packed).hexdigest()})

    def test_assemble_verified_downloads_and_reuse_installed_catalog(self):
        with patch.object(INSTALLER.subprocess, "run") as fetch:
            INSTALLER.install_catalog(self.metadata)
            INSTALLER.install_catalog(self.metadata)
            fetch.assert_not_called()
        self.assertEqual(self.assembled, (self.data / "landmarks.sqlite").read_bytes())
        self.assertEqual(self.metadata["sha256"], (self.data / ".catalog-sha256").read_text().strip())
        self.assertTrue((self.data / "licenses" / "notice.txt").is_file())
        self.assertFalse(self.cache.exists())

    def test_invalid_reconstruction_keeps_previous_catalog(self):
        previous = self.data / "landmarks.sqlite"
        previous.write_bytes(b"existing")
        self.metadata["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "reconstructed catalog"):
            INSTALLER.install_catalog(self.metadata)
        self.assertEqual(b"existing", previous.read_bytes())
        self.assertTrue(self.cache.is_dir())

    def test_space_reserve_is_enforced_before_downloading(self):
        with patch.object(INSTALLER.shutil, "disk_usage") as disk, patch.object(INSTALLER, "download") as fetch:
            disk.return_value.free = len(self.assembled) - 1
            with self.assertRaisesRegex(OSError, "protected storage reserve"):
                INSTALLER.install_catalog(self.metadata)
            fetch.assert_not_called()


if __name__ == "__main__":
    unittest.main()

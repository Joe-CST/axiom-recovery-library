from __future__ import annotations

import csv
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock


PROJECT = Path(__file__).resolve().parents[1]


class IssueRegressionTests(unittest.TestCase):
    def read(self, relative: str) -> str:
        return (PROJECT / relative).read_text(encoding="utf-8")

    def test_autoinstall_has_no_cloud_final_cycle(self) -> None:
        service = self.read("autoinstall/prepper-autoinstall.service")
        self.assertIn("After=network-online.target\n", service)
        self.assertNotIn("cloud-final.service", service)

    def test_autoinstall_is_the_only_download_owner(self) -> None:
        autoinstall = self.read("autoinstall/prepper-autoinstall.sh")
        installer = self.read("install.sh")
        self.assertIn('PREPPER_AUTOINSTALL=true bash "${BUILDER_DIR}/install.sh"', autoinstall)
        self.assertIn("systemctl disable --now prepper-content-download.service", installer)
        self.assertIn('"${PREPPER_AUTOINSTALL:-false}" == true', installer)

    def test_map_download_is_memory_aware_and_retried(self) -> None:
        downloader = self.read("scripts/prepper-download-maps")
        self.assertIn("MAP_MAXZOOM=13", downloader)
        self.assertIn("MAP_MAXZOOM=14", downloader)
        self.assertIn('--maxzoom="${MAP_MAXZOOM}"', downloader)
        self.assertIn("--overfetch=0", downloader)
        self.assertIn("attempt <= MAP_ATTEMPTS", downloader)

    def test_kiwix_plan_uses_current_medical_archive(self) -> None:
        with (PROJECT / "content/kiwix-manifest.csv").open(
            newline="", encoding="utf-8"
        ) as stream:
            rows = list(csv.DictReader(stream))
        collections = {row["collection"] for row in rows}
        self.assertNotIn("wikem", collections)
        self.assertIn("medicine", collections)

    def test_nrc_manual_uses_downloadable_official_endpoint(self) -> None:
        with (PROJECT / "content/documents-manifest.csv").open(
            newline="", encoding="utf-8"
        ) as stream:
            rows = list(csv.DictReader(stream))
        manual = next(
            row for row in rows if row["filename"] == "NRC-Reactor-Concepts-Manual.pdf"
        )
        self.assertEqual(
            manual["url"], "https://www.nrc.gov/docs/ML0230/ML023020519.pdf"
        )
        downloader = self.read("scripts/prepper-download-documents")
        self.assertIn("accepting curl's native identity", downloader)
        self.assertIn("subprocess.run([*curl, url], check=True)", downloader)

    def test_document_download_retries_with_curl_native_identity(self) -> None:
        namespace = runpy.run_path(str(PROJECT / "scripts/prepper-download-documents"))
        download = namespace["download"]
        results = [SimpleNamespace(returncode=1), SimpleNamespace(returncode=22), None]
        with tempfile.TemporaryDirectory() as directory, mock.patch(
            "subprocess.run", side_effect=results
        ) as run:
            download("https://www.nrc.gov/example.pdf", Path(directory) / "manual.pdf")

        browser_curl = run.call_args_list[1].args[0]
        native_curl = run.call_args_list[2].args[0]
        self.assertIn("--user-agent", browser_curl)
        self.assertNotIn("--user-agent", native_curl)
        self.assertTrue(run.call_args_list[2].kwargs["check"])


if __name__ == "__main__":
    unittest.main()

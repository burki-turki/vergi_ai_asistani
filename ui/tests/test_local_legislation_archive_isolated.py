"""Büro mevzuat dizininin paket, sayfa ve kaynak kontrolleri."""

from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.local_legislation_archive import SOURCES, TEBLIG_COPY, build_index, extract_pages, search_index
from ui.tests.test_local_legislation_search_isolated import SweepTestResult


class LocalLegislationArchiveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.index = self.root / "archive.sqlite3"
        self.package = self.root / "package"
        self.package.mkdir()
        self.pages = {
            "213": ["Madde 107 – Ayrı hüküm", "Elektronik tebliğ\nMadde 107/A – Örnek elektronik tebligat"],
            "2577": ["", "Madde 7 – İdari dava süresi örneği"],
            "3065": ["Madde 47 – Olağan madde\nGeçici Madde 47- Örnek istisna"],
            "5604": ["MADDE 1 – Malî tatil örneği"],
            "596": ["MADDE 9- Elektronik tebligat örneği"],
        }
        records = []
        for number, source in SOURCES.items():
            pdf = f"%PDF-{number}".encode()
            filename = f"{number}.pdf"
            (self.package / filename).write_bytes(pdf)
            records.append({"no": number, "title": f"Örnek {number}", "local_files": [{
                "path": filename, "source_url": TEBLIG_COPY if number == "596" else source,
                "text_basis": "as_published_original" if number == "596" else "editorially_consolidated_current",
                "contains_annexes": False, "size_bytes": len(pdf),
                "sha256": sha256(pdf).hexdigest(), "page_count": len(self.pages[number]),
            }]})
        self.manifest = {"documents": records}
        self.manifest_path = self.package / "kaynak-manifesti.json"
        self.write_manifest()

    def write_manifest(self):
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")

    def build(self):
        with patch("src.local_legislation_archive.extract_pages",
                   side_effect=lambda pdf, exe: self.pages[pdf.decode().removeprefix("%PDF-")]):
            return build_index(self.package, self.index, "mock-extractor")

    def test_page_extraction_passes_pdf_bytes_to_local_poppler(self):
        pdf = b"%PDF-synthetic"
        executable = "mock-pdftotext"
        with patch("src.local_legislation_archive.subprocess.run") as run:
            run.return_value.stdout = "İlk sayfa\fİkinci sayfa\f".encode("utf-8")
            pages = extract_pages(pdf, executable)

        run.assert_called_once_with(
            [executable, "-layout", "-enc", "UTF-8", "-", "-"],
            input=pdf,
            capture_output=True,
            check=True,
            timeout=45,
            shell=False,
        )
        self.assertEqual(pages, ["İlk sayfa", "İkinci sayfa"])

    def test_build_preserves_physical_page_and_provenance(self):
        self.assertEqual(self.build()["indexed_pages"], 6)
        result = search_index(self.index, "VUK 107/A")
        self.assertEqual(result["manifest_sha256"], sha256(self.manifest_path.read_bytes()).hexdigest())
        self.assertEqual(result["mode"], "article_heading")
        self.assertEqual(len(result["hits"]), 1)
        hit = result["hits"][0]
        self.assertEqual(hit["pdf_page"], 2)
        self.assertEqual(hit["source_url"], SOURCES["213"])
        self.assertTrue(hit["excerpt"].startswith("Madde 107/A"))
        self.assertEqual(search_index(self.index, "İYUK m. 7")["hits"][0]["pdf_page"], 2)
        self.assertEqual(search_index(self.index, "VUK 108")["hits"], [])

    def test_temporary_and_ordinary_article_headings_are_distinct(self):
        self.build()
        temporary = search_index(self.index, "KDV geçici madde 47")
        ordinary = search_index(self.index, "KDV 47")
        self.assertEqual(temporary["article"], "gecici 47")
        self.assertTrue(temporary["hits"][0]["excerpt"].startswith("Geçici Madde 47"))
        self.assertTrue(ordinary["hits"][0]["excerpt"].startswith("Madde 47"))

    def test_turkish_full_text_is_read_only(self):
        self.build()
        before = self.index.read_bytes()
        response = search_index(self.index, "MALÎ TATİL", limit=1)
        self.assertEqual(response["mode"], "full_text")
        self.assertEqual([row["law_number"] for row in response["hits"]], ["5604"])
        self.assertIn("Malî tatil", response["hits"][0]["excerpt"])
        hits = search_index(self.index, "elektronik tebligat")["hits"]
        vuk_hit = next(row for row in hits if row["law_number"] == "213")
        self.assertTrue(vuk_hit["excerpt"].startswith("Madde 107/A"))
        self.assertEqual(search_index(self.index, '"malî" OR "tatil"')["hits"], [])
        self.assertEqual(self.index.read_bytes(), before)

    def test_teblig_annex_excluded_and_original_url_preserved(self):
        self.manifest["documents"][-1]["local_files"].append({"contains_annexes": True, "path": "annex.pdf"})
        self.write_manifest()
        self.build()
        hit = search_index(self.index, "596 madde 9")["hits"][0]
        self.assertEqual(hit["source_url"], SOURCES["596"])
        self.assertEqual(hit["archive_source_url"], TEBLIG_COPY)
        self.assertEqual(hit["text_basis"], "as_published_original")

    def test_changed_pdf_does_not_publish_incomplete_index(self):
        (self.package / "5604.pdf").write_bytes(b"%PDF-xxxx")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.build()
        self.assertFalse(self.index.exists())
        self.assertFalse(list(self.root.glob(".mevzuat-*")))

    def test_rejects_mismatched_page_count_and_outside_path(self):
        item = self.manifest["documents"][0]["local_files"][0]
        item["page_count"] = 100
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "sayfa sayısı"):
            self.build()
        item["path"] = "../outside.pdf"
        self.write_manifest()
        with self.assertRaisesRegex(ValueError, "dosya adı"):
            self.build()
        self.assertFalse(self.index.exists())

    def test_build_never_replaces_an_existing_index(self):
        self.build()
        before = self.index.read_bytes()
        with self.assertRaises(FileExistsError):
            self.build()
        self.assertEqual(self.index.read_bytes(), before)

    def test_rejects_unrelated_sqlite_database(self):
        db = sqlite3.connect(self.index)
        db.close()
        with self.assertRaisesRegex(ValueError, "dizin"):
            search_index(self.index, "tatil")

    def test_cli_search(self):
        self.build()
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-m", "src.local_legislation_archive", "search",
             "--index", str(self.index), "İYUK 7"], check=True, capture_output=True,
        )
        self.assertEqual(json.loads(result.stdout)["hits"][0]["pdf_page"], 2)


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LocalLegislationArchiveTests)
    result = unittest.TextTestRunner(resultclass=SweepTestResult).run(suite)
    outcomes = result.outcomes
    if not outcomes:
        outcomes.append(("FAIL", "no test cases executed"))
    elif not result.wasSuccessful() or result.skipped or result.expectedFailures:
        if all(outcome == "PASS" for outcome, _ in outcomes):
            outcomes.append(("FAIL", "unittest suite did not complete cleanly"))

    for outcome, test_id in outcomes:
        print(f"{outcome} {test_id}")
    passed = sum(outcome == "PASS" for outcome, _ in outcomes)
    failed = len(outcomes) - passed
    print(f"--- test_local_legislation_archive_isolated: {passed} passed, {failed} failed ---")
    return int(failed != 0)


if __name__ == "__main__":
    sys.exit(main())

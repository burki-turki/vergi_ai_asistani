"""Çevrimdışı madde, sürüm ve metin araması için sentetik kontroller."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from src.local_legislation_search import search


def record(law_number, article, version_id, valid_from, text, *, valid_through=None):
    return {
        "law_number": law_number,
        "article": article,
        "title": "Sentetik düzenleme",
        "version_id": version_id,
        "valid_from": valid_from,
        "valid_through": valid_through,
        "source_url": f"https://mevzuat.example.invalid/{version_id}",
        "text": text,
    }


class LocalLegislationSearchTests(unittest.TestCase):
    def setUp(self):
        self.old = record("213", "107/A", "eski", "2025-01-01", "Elektronik tebligat deneme metni.",
                          valid_through="2026-06-30")
        self.new = record("213", "107/A", "yeni", "2026-07-01", "Elektronik bildirim deneme metni.")
        self.other_article = record("213", "107", "madde-107", "2025-01-01", "Farklı madde deneme metni.")
        self.procedure = record("2577", "3", "iyuk-deneme", "2025-01-01", "İşlem, ıslah ve deliller.")
        self.payload = {"synthetic": True, "records": [self.old, self.new, self.other_article, self.procedure]}

    def test_direct_short_and_long_references(self):
        queries = ("İYUK m. 3", "IYUK madde 3", "2577 sayılı Kanunun 3. maddesi", "Kanun No: 2577, Madde 3")
        for query in queries:
            with self.subTest(query=query):
                result = search(self.payload, query)
                self.assertEqual(result["mode"], "direct")
                self.assertEqual(result["hits"], [self.procedure])

    def test_lettered_article_does_not_match_base_article(self):
        for query in ("VUK 107/A", "213 sayılı Kanunun 107/A maddesi"):
            with self.subTest(query=query):
                result = search(self.payload, query)
                self.assertEqual(result["hits"], [self.old, self.new])
                self.assertIsNone(result["as_of"])

    def test_date_filters_each_boundary_and_pre_history(self):
        cases = (("2026-06-30", [self.old]), ("2026-07-01", [self.new]), ("2024-12-31", []))
        for day, expected in cases:
            with self.subTest(day=day):
                result = search(self.payload, "VUK 107/A", as_of=day)
                self.assertEqual(result["as_of"], day)
                self.assertEqual(result["hits"], expected)

    def test_text_search_normalizes_turkish_case_and_preserves_original_text(self):
        result = search(self.payload, "ISLAH")
        self.assertEqual(result["mode"], "full_text")
        self.assertEqual(result["hits"], [self.procedure])

    def test_text_search_does_not_substitute_older_keyword_match(self):
        self.assertEqual(search(self.payload, "tebligat", as_of="2026-06-30")["hits"], [self.old])
        self.assertEqual(search(self.payload, "tebligat", as_of="2026-07-01")["hits"], [])

    def test_text_search_uses_bm25_for_ranking(self):
        more = record("999", "1", "sik", "2025-01-01", "tarhiyat tarhiyat tarhiyat")
        less = record("999", "2", "seyrek", "2025-01-01", "tarhiyat işlem belge")
        result = search({"synthetic": True, "records": [less, more]}, "tarhiyat")
        self.assertEqual(result["hits"], [more, less])

    def test_overlapping_versions_block_direct_and_keyword_results(self):
        conflict = record("213", "107/A", "cakisan", "2026-06-01", "Ayrı sentetik ifadeler.")
        self.payload["records"].append(conflict)
        for query in ("VUK 107/A", "tebligat"):
            with self.subTest(query=query):
                result = search(self.payload, query, as_of="2026-06-30")
                self.assertEqual(result["hits"], [])
                self.assertEqual(result["version_conflicts"], [{"law_number": "213", "article": "107/A"}])

    def test_requires_explicitly_synthetic_input(self):
        for flag in ({}, {"synthetic": False}, {"synthetic": 1}, {"synthetic": "true"}):
            with self.subTest(flag=flag):
                with self.assertRaisesRegex(ValueError, "sentetik"):
                    search({**flag, "records": [self.old]}, "VUK 107/A")

    def test_rejects_duplicate_version_and_invalid_dates(self):
        with self.assertRaisesRegex(ValueError, "tekrarlanıyor"):
            search({"synthetic": True, "records": [self.old, self.old]}, "VUK 107/A")
        with self.assertRaises(ValueError):
            search(self.payload, "VUK 107/A", as_of="20260230")

    def test_punctuation_cannot_inject_fts_operators(self):
        self.assertEqual(search(self.payload, '"tebligat" OR "*"')["hits"], [])
        with self.assertRaises(ValueError):
            search(self.payload, ' "*.? " ')

    def test_module_cli_accepts_stdin_and_returns_source_metadata(self):
        command = [
            sys.executable, "-B", "-X", "utf8", "-m", "src.local_legislation_search",
            "VUK 107/A", "--as-of", "2026-07-01",
        ]
        completed = subprocess.run(
            command, input=json.dumps(self.payload).encode("utf-8"),
            capture_output=True, cwd=Path(__file__).resolve().parents[2], check=True,
        )
        result = json.loads(completed.stdout)
        self.assertEqual(result["hits"], [self.new])
        self.assertEqual(completed.stderr, b"")


class SweepTestResult(unittest.TextTestResult):
    """Record one sweep outcome per unittest case."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = []

    def startTest(self, test):
        super().startTest(test)
        self.outcomes.append(("FAIL", test.id()))

    def addSuccess(self, test):
        super().addSuccess(test)
        # unittest reports success only after the case and its subtests pass.
        self.outcomes[-1] = ("PASS", test.id())


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LocalLegislationSearchTests)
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
    print(f"--- test_local_legislation_search_isolated: {passed} passed, {failed} failed ---")
    return int(failed != 0)


if __name__ == "__main__":
    sys.exit(main())

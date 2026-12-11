"""Yerel arama ekranının ve PDF bağlantılarının doğrulaması."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from src.local_legislation_archive import SOURCES, TEBLIG_COPY, build_index
from ui.local_legislation_preview import PUBLIC_FILES, create_app, is_local, read_article

DRAFT_LABEL = "Taslak açıklama · avukat onaylı değil"
EXTRACTION_NOTICE = "Otomatik çıkarılmış metin:"
BOUNDARY = "Sürelerle ilgili genel esaslar"


def article_db(pages):
    """Return an in-memory page table shaped like the archive index for read_article."""
    db = sqlite3.connect(":memory:")
    db.executescript("""
        CREATE TABLE pages (id INTEGER PRIMARY KEY, law_number TEXT, pdf_page INTEGER, text TEXT);
        CREATE TABLE headings (article TEXT, page_id INTEGER);
    """)
    for number, text in pages:
        page_id = db.execute("INSERT INTO pages (law_number, pdf_page, text) VALUES ('2577', ?, ?)",
                             (number, text)).lastrowid
        if "Madde 7 –" in text:
            db.execute("INSERT INTO headings VALUES ('7', ?)", (page_id,))
    return db


def local_request(host, client="127.0.0.1"):
    headers = {} if host is None else {"host": host}
    return SimpleNamespace(headers=headers, client=None if client is None else SimpleNamespace(host=client))


class LocalLegislationPreviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.package = Path(temporary.name)
        self.index = self.package / "mevzuat.sqlite3"
        self.pages = {
            "213": [
                "Madde 93 – Örnek usul\n        Posta veya ilan usulü.\nTebliğ yapılacak kimseler:\nMadde 94 – Ayrı hüküm.",
                "Madde 107/A – Örnek düzenleme\n        Elektronik tebligat örneği ve <etiket> kontrolü.\n"
                "        93 üncü maddede sayılan usuller.\nHatalı tebliğler:\nMadde 108 – Ayrı hüküm.",
                "Geçici Madde 38 – Örnek geçiş\n        107/A maddesi kapsamında geçiş.\n"
                "Ceza hükümlerinde uygulama:\nEk Geçici Madde 1 – Ayrı hüküm.",
                "Mükerrer Madde 257 – Yetki.\n        Birinci sayfa.\n77\nEditoryal dipnot.",
                "İkinci sayfada devam eden hüküm.\nÜÇÜNCÜ KİTAP\nMadde 258 – Ayrı hüküm.",
            ],
            "2577": [
                "Madde 7 – 1. Örnek dava açma süresi\nsonraki satırda tamamlanır.\n        2. Başlangıç örneği.",
                "Sürelerle ilgili genel esaslar\nMadde 8 – 1. Örnek süre hesabı\n"
                "        2. Çalışmaya ara verme örneği.\nGörevli olmayan yerlere başvurma:\n"
                "Madde 9 – Görevsizlikten sonraki süre örneği.\nİdari makamların sükutu:\n"
                "Madde 10 – Cevapsız başvuru örneği.\nÜst makamlara başvurma:\n"
                "Madde 11 – Üst makama başvuru örneği.\n7\nBaşka maddeye ait editoryal dipnot.",
                "        Sürenin yeniden işlemesi örneği.\nİptal ve tam yargı davaları:\n"
                "Madde 12 – İptal ve tam yargı davası örneği.\nİdareye başvurma hakkı saklıdır.\n"
                "Doğrudan doğruya tam yargı davası açılması:\nMadde 13 – 1. İdari eylem örneği.\n"
                "        2. Ön başvuru istisnası örneği.\nDilekçeler üzerine ilk inceleme:\n"
                "Madde 14 – İlk inceleme örneği.\n        Süre aşımı incelemesi örneği.\n8\nEditoryal dipnot.",
                "        İlk incelemenin devamı.\nİlk inceleme üzerine verilecek karar:\n"
                "Madde 15 – İlk inceleme kararı örneği.\nMadde 61 – Çalışmaya ara verme ilk satır.",
                "        Çalışma arası devam metni.\nNöbetçi mahkemenin görevleri:\nMadde 62 – Ayrı hüküm.",
            ],
            "5604": [
                "Madde 1 – (1) Malî tatil örneği.\n        (7) İlk sayfanın son hükmü.\n1\nEditoryal dipnot.",
                "        (8) İkinci sayfada devam eder.\n        (9) Son fıkra.\nMadde 2 – Ayrı hüküm.",
            ],
            "3065": ["Geçici Madde 47 – Örnek"],
            "596": ["\n".join([
                "Madde 1 – Örnek amaç.",
                "Madde 2 – 107/A maddesinin altıncı fıkrası ile mükerrer 257 nci maddenin dördüncü fıkrası.",
                *(f"Madde {number} – Elektronik tebligat örneği." for number in range(3, 9)),
                "Madde 9 – (1) Elektronik tebligat örneği.",
                "        (2) e-\nDevlet erişimi örneği.",
                "        (6) Delil kayıtları örneği.",
                "Bilgilendirme",
                *(f"Madde {number} – Elektronik tebligat örneği." for number in range(10, 18)),
                "Geçici Madde 1 – Örnek geçiş hükmü.",
            ])],
        }
        documents = []
        for number, url in SOURCES.items():
            filename = PUBLIC_FILES[number]
            data = f"%PDF-{number}".encode()
            (self.package / filename).write_bytes(data)
            files = [{"path": filename, "source_url": TEBLIG_COPY if number == "596" else url,
                      "text_basis": "as_published_original" if number == "596" else "editorially_consolidated_current",
                      "contains_annexes": False, "size_bytes": len(data), "sha256": sha256(data).hexdigest(),
                      "page_count": len(self.pages[number])}]
            if number == "596":
                filename = PUBLIC_FILES["596-ekler"]
                data = b"%PDF-annex"
                (self.package / filename).write_bytes(data)
                files.append({"path": filename, "contains_annexes": True,
                              "size_bytes": len(data), "sha256": sha256(data).hexdigest()})
            documents.append({"no": number, "title": f"Örnek mevzuat {number}", "local_files": files})
        self.manifest = self.package / "kaynak-manifesti.json"
        self.manifest.write_text(json.dumps({"documents": documents}), encoding="utf-8")
        with patch("src.local_legislation_archive.extract_pages",
                   side_effect=lambda pdf, exe: self.pages[pdf.decode().removeprefix("%PDF-")]):
            build_index(self.package, self.index, "fixture")
        self.app = create_app(self.index, self.package)
        self.client = TestClient(self.app, base_url="http://127.0.0.1", client=("127.0.0.1", 5000))
        self.addCleanup(self.client.close)

    def test_home_displays_search_and_all_source_files(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="q"', response.text)
        for key in PUBLIC_FILES:
            self.assertIn(f'href="/pdf/{key}"', response.text)
        self.assertIn("default-src 'none'", response.headers["content-security-policy"])
        self.assertEqual(response.headers["cache-control"], "no-store")

    def test_article_search_opens_page_and_links_to_official_source(self):
        before = sha256(self.index.read_bytes()).hexdigest()
        response = self.client.get("/", params={"q": "VUK 107/A"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("/pdf/213#page=2", response.text)
        self.assertIn('href="/madde/vuk-107-a">Maddeye git', response.text)
        self.assertIn(SOURCES["213"], response.text)
        self.assertNotIn(str(self.package), response.text)
        self.assertIn("&lt;etiket&gt;", response.text)
        self.assertEqual(sha256(self.index.read_bytes()).hexdigest(), before)

    def test_article_opens_at_107a_and_excludes_the_next_article(self):
        page = self.client.get("/madde/vuk-107-a")
        self.assertEqual(page.status_code, 200)
        self.assertIn('id="madde-107-a">Madde 107/A', page.text)
        self.assertIn('aria-current="page">Kanun maddesi', page.text)
        self.assertIn("93 üncü maddede sayılan usuller", page.text)
        self.assertIn("/pdf/213#page=2", page.text)
        self.assertNotIn("Hatalı tebliğler:", page.text)
        self.assertNotIn("Madde 108", page.text)

    def test_related_sections_open_in_the_same_article_view(self):
        related = self.client.get("/madde/vuk-107-a", params={"sekme": "maddeler"})
        self.assertEqual(related.status_code, 200)
        self.assertIn('aria-current="page">İlgili maddeler', related.text)
        for heading in ("VUK Madde 93", "VUK Geçici Madde 38", "VUK Mükerrer Madde 257"):
            self.assertIn(heading, related.text)
        self.assertIn("İkinci sayfada devam eden hüküm", related.text)
        for outside in ("Editoryal dipnot", "Madde 94", "Madde 258", "Ceza hükümlerinde uygulama:"):
            self.assertNotIn(outside, related.text)

        communique = self.client.get("/madde/vuk-107-a", params={"sekme": "tebligler"})
        self.assertEqual(communique.status_code, 200)
        self.assertIn('aria-current="page">İlgili tebliğler', communique.text)
        self.assertIn("596 sayılı Vergi Usul Kanunu Genel Tebliği", communique.text)
        self.assertIn("Madde 17", communique.text)
        self.assertIn("/pdf/596-ekler", communique.text)

    def test_out_of_scope_articles_and_sections_are_unavailable(self):
        self.assertEqual(self.client.get("/madde/vuk-108").status_code, 404)
        self.assertEqual(self.client.get("/madde/vuk-107-a", params={"sekme": "ozelgeler"}).status_code, 404)
        other = self.client.get("/", params={"q": "İYUK m. 15"})
        self.assertIn('href="/pdf/2577#page=4"', other.text)
        self.assertNotIn('class="article-link"', other.text)

    def test_iyuk_results_open_the_requested_article_and_keep_the_first_paragraph(self):
        for number, pdf_page, expected in ((7, 1, "1. Örnek dava açma süresi sonraki satırda tamamlanır."),
                                           (8, 2, "1. Örnek süre hesabı")):
            with self.subTest(number=number):
                path = f"/madde/iyuk-{number}"
                search = self.client.get("/", params={"q": f"İYUK m. {number}"})
                self.assertIn(f'href="{path}">Maddeye git', search.text)
                article = self.client.get(path)
                self.assertEqual(article.status_code, 200)
                self.assertIn(f'id="madde-{number}">Madde {number}', article.text)
                self.assertIn(f'<p>{expected}</p>', article.text)
                self.assertIn(f"/pdf/2577#page={pdf_page}", article.text)
                self.assertNotIn(f"Madde {number + 1} –", article.text)

    def test_iyuk_related_provisions_open_inline_with_cross_page_continuations(self):
        article7 = self.client.get("/madde/iyuk-7", params={"sekme": "maddeler"})
        self.assertEqual(article7.status_code, 200)
        for number in (8, 9, 10, 11):
            self.assertIn(f"<summary>İYUK Madde {number} ·", article7.text)
        article11_card = article7.text.split("<summary>İYUK Madde 11 ·", 1)[1].split("</details>", 1)[0]
        self.assertIn("Sürenin yeniden işlemesi örneği.", article11_card)
        self.assertNotIn("İptal ve tam yargı davası örneği.", article11_card)

        article8 = self.client.get("/madde/iyuk-8", params={"sekme": "maddeler"})
        self.assertEqual(article8.status_code, 200)
        self.assertIn("<summary>İYUK Madde 7 ·", article8.text)
        self.assertIn("<summary>İYUK Madde 61 ·", article8.text)
        self.assertIn("Çalışma arası devam metni.", article8.text)
        self.assertNotIn("Madde 62 –", article8.text)
        self.assertNotIn("İlgili tebliğler", article8.text)

    def test_iyuk_article_61_opens_directly_and_links_back_to_article_8(self):
        search = self.client.get("/", params={"q": "İYUK m. 61"})
        self.assertIn('href="/madde/iyuk-61">Maddeye git', search.text)
        article = self.client.get("/madde/iyuk-61")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-61">Madde 61', article.text)
        self.assertIn("Çalışma arası devam metni.", article.text)
        self.assertIn('href="/pdf/2577#page=4"', article.text)
        self.assertNotIn("Madde 62", article.text)

        for start, end, number, page, body in (
            ("iyuk-8", "iyuk-61", 61, 4, "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-8", 8, 2, "Örnek süre hesabı"),
        ):
            with self.subTest(start=start, end=end):
                related = self.client.get(f"/madde/{start}?sekme=maddeler")
                self.assertEqual(related.status_code, 200)
                card = related.text.split(f"<summary>İYUK Madde {number} ·", 1)[1].split("</details>", 1)[0]
                self.assertIn(body, card)
                self.assertIn(f'href="/madde/{end}"', card)
                self.assertIn(f'href="/pdf/2577#page={page}"', card)

    def test_iyuk_article_9_opens_directly(self):
        search = self.client.get("/", params={"q": "İYUK m. 9"})
        self.assertEqual(search.status_code, 200)
        self.assertIn('href="/madde/iyuk-9">Maddeye git', search.text)
        self.assertIn("Görevsizlikten sonraki süre örneği.", search.text)
        self.assertNotIn("Cevapsız başvuru örneği.", search.text)

        article = self.client.get("/madde/iyuk-9")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-9">Madde 9', article.text)
        self.assertIn("Görevsizlikten sonraki süre örneği.", article.text)
        self.assertNotIn("Cevapsız başvuru örneği.", article.text)
        self.assertIn('href="/pdf/2577#page=2"', article.text)

    def test_iyuk_article_10_opens_directly(self):
        search = self.client.get("/", params={"q": "İYUK m. 10"})
        self.assertEqual(search.status_code, 200)
        self.assertIn('href="/madde/iyuk-10">Maddeye git', search.text)
        self.assertIn("Cevapsız başvuru örneği.", search.text)
        self.assertNotIn("Üst makama başvuru örneği.", search.text)

        article = self.client.get("/madde/iyuk-10")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-10">Madde 10', article.text)
        self.assertIn("Cevapsız başvuru örneği.", article.text)
        self.assertNotIn("Üst makama başvuru örneği.", article.text)
        self.assertIn('href="/pdf/2577#page=2"', article.text)

    def test_iyuk_article_11_opens_directly_and_links_to_article_7(self):
        search = self.client.get("/", params={"q": "İYUK m. 11"})
        self.assertIn('href="/madde/iyuk-11">Maddeye git', search.text)
        self.assertNotIn('href="/madde/iyuk-8"', search.text)
        self.assertIn("Sürenin yeniden işlemesi örneği.", search.text)
        self.assertNotIn("Başka maddeye ait editoryal dipnot.", search.text)
        keyword = self.client.get("/", params={"q": "üst makama başvuru"})
        self.assertIn('href="/madde/iyuk-8">Madde 8', keyword.text)
        self.assertIn('href="/madde/iyuk-11">Madde 11', keyword.text)
        self.assertNotIn(">Maddeye git", keyword.text)

        article = self.client.get("/madde/iyuk-11")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-11">Madde 11', article.text)
        self.assertIn("Sürenin yeniden işlemesi örneği.", article.text)
        self.assertNotIn("Madde 12", article.text)
        self.assertIn('href="/pdf/2577#page=2"', article.text)

        from_seven = self.client.get("/madde/iyuk-7?sekme=maddeler")
        self.assertIn("<summary>İYUK Madde 11 · Üst makamlara başvurma</summary>", from_seven.text)
        self.assertIn('href="/madde/iyuk-11"', from_seven.text)
        from_eleven = self.client.get("/madde/iyuk-11?sekme=maddeler")
        self.assertIn("<summary>İYUK Madde 7 · Dava açma süresi</summary>", from_eleven.text)
        self.assertIn("Örnek dava açma süresi", from_eleven.text)
        self.assertIn('href="/madde/iyuk-7"', from_eleven.text)
        self.assertIn('href="/pdf/2577#page=1"', from_eleven.text)

    def test_iyuk_article_12_opens_directly(self):
        search = self.client.get("/", params={"q": "İYUK m. 12"})
        self.assertEqual(search.status_code, 200)
        self.assertIn('href="/madde/iyuk-12">Maddeye git', search.text)
        self.assertIn("İptal ve tam yargı davası örneği.", search.text)
        self.assertNotIn("İdari eylem örneği.", search.text)

        article = self.client.get("/madde/iyuk-12")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-12">Madde 12', article.text)
        self.assertIn("İptal ve tam yargı davası örneği. İdareye başvurma hakkı saklıdır.", article.text)
        self.assertNotIn("İdari eylem örneği.", article.text)
        self.assertIn('href="/pdf/2577#page=3"', article.text)

    def test_iyuk_article_13_opens_directly(self):
        search = self.client.get("/", params={"q": "İYUK m. 13"})
        self.assertEqual(search.status_code, 200)
        self.assertIn('href="/madde/iyuk-13">Maddeye git', search.text)
        self.assertIn("1. İdari eylem örneği.", search.text)
        self.assertNotIn("İlk inceleme örneği.", search.text)

        article = self.client.get("/madde/iyuk-13")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-13">Madde 13', article.text)
        self.assertIn("1. İdari eylem örneği.", article.text)
        self.assertIn("2. Ön başvuru istisnası örneği.", article.text)
        self.assertNotIn("Dilekçeler üzerine ilk inceleme:", article.text)
        self.assertNotIn("İlk inceleme örneği.", article.text)
        self.assertIn('href="/pdf/2577#page=3"', article.text)

    def test_iyuk_article_14_opens_directly(self):
        search = self.client.get("/", params={"q": "İYUK m. 14"})
        self.assertEqual(search.status_code, 200)
        self.assertIn('href="/madde/iyuk-14">Maddeye git', search.text)
        self.assertIn("İlk inceleme örneği.", search.text)
        self.assertNotIn("İlk inceleme kararı örneği.", search.text)

        article = self.client.get("/madde/iyuk-14")
        self.assertEqual(article.status_code, 200)
        self.assertIn('id="madde-14">Madde 14', article.text)
        self.assertIn("Süre aşımı incelemesi örneği.", article.text)
        self.assertIn("İlk incelemenin devamı.", article.text)
        self.assertNotIn("Editoryal dipnot.", article.text)
        self.assertNotIn("İlk inceleme kararı örneği.", article.text)
        self.assertIn('href="/pdf/2577#page=3"', article.text)

    def test_5604_article_opens_from_search_and_both_iyuk_topics(self):
        search = self.client.get("/", params={"q": "5604 m. 1"})
        self.assertIn('href="/madde/5604-1">Maddeye git', search.text)
        main = self.client.get("/madde/5604-1")
        self.assertEqual(main.status_code, 200)
        self.assertIn('id="madde-1">Madde 1', main.text)
        self.assertIn("(9) Son fıkra.", main.text)
        self.assertNotIn("Madde 2 – Ayrı hüküm.", main.text)
        self.assertNotIn("Editoryal dipnot.", main.text)
        self.assertIn("/pdf/5604#page=1", main.text)

        for number in (7, 8):
            with self.subTest(number=number):
                related = self.client.get(f"/madde/iyuk-{number}", params={"sekme": "maddeler"})
                self.assertIn("<summary>5604 Madde 1 · Malî tatil</summary>", related.text)
                self.assertIn("(8) İkinci sayfada devam eder.", related.text)
                self.assertIn('href="/madde/5604-1"', related.text)
                self.assertIn('href="/pdf/5604#page=1"', related.text)

        related = self.client.get("/madde/5604-1", params={"sekme": "maddeler"})
        self.assertIn("<summary>İYUK Madde 7 ·", related.text)
        self.assertIn("<summary>İYUK Madde 8 ·", related.text)
        self.assertIn('href="/pdf/2577#page=2"', related.text)

    def test_topic_links_open_articles_in_both_directions(self):
        links = (
            ("vuk-107-a", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("vuk-107-a", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2, "Örnek süre hesabı"),
            ("iyuk-7", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2, "Elektronik tebligat örneği"),
            ("iyuk-8", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2, "Elektronik tebligat örneği"),
            ("596-9", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("596-9", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2, "Örnek süre hesabı"),
            ("iyuk-7", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1, "Delil kayıtları örneği"),
            ("iyuk-8", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1, "Delil kayıtları örneği"),
            ("5604-1", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2, "Elektronik tebligat örneği"),
            ("5604-1", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1, "Delil kayıtları örneği"),
            ("vuk-107-a", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("596-9", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("iyuk-61", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("5604-1", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-7", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("iyuk-61", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2, "Elektronik tebligat örneği"),
            ("iyuk-61", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1, "Delil kayıtları örneği"),
            ("vuk-107-a", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("596-9", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-8", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2,
             "Örnek süre hesabı"),
            ("iyuk-11", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("5604-1", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2,
             "Elektronik tebligat örneği"),
            ("vuk-107-a", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1,
             "Delil kayıtları örneği"),
            ("596-9", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-7", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("iyuk-8", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2,
             "Örnek süre hesabı"),
            ("iyuk-10", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("5604-1", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2,
             "Elektronik tebligat örneği"),
            ("vuk-107-a", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1,
             "Delil kayıtları örneği"),
            ("596-9", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-7", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("iyuk-8", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2,
             "Örnek süre hesabı"),
            ("iyuk-9", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("5604-1", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2,
             "Elektronik tebligat örneği"),
            ("vuk-107-a", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1,
             "Delil kayıtları örneği"),
            ("596-9", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-7", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("iyuk-8", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2,
             "Örnek süre hesabı"),
            ("iyuk-12", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("5604-1", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2,
             "Elektronik tebligat örneği"),
            ("vuk-107-a", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1,
             "Delil kayıtları örneği"),
            ("596-9", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-7", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("iyuk-8", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2,
             "Örnek süre hesabı"),
            ("iyuk-13", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "5604-1", "5604 Madde 1 · Malî tatil", "5604", 1, "(9) Son fıkra."),
            ("5604-1", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "vuk-107-a", "VUK Madde 107/A · Elektronik ortamda tebliğ", "213", 2,
             "Elektronik tebligat örneği"),
            ("vuk-107-a", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "596-9", "596 sayılı Tebliğ Madde 9 · Elektronik tebligat", "596", 1,
             "Delil kayıtları örneği"),
            ("596-9", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "iyuk-12", "İYUK Madde 12 · İptal ve tam yargı davaları", "2577", 3,
             "İdareye başvurma hakkı saklıdır."),
            ("iyuk-12", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "iyuk-11", "İYUK Madde 11 · Üst makamlara başvurma", "2577", 2,
             "Sürenin yeniden işlemesi örneği."),
            ("iyuk-11", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "iyuk-10", "İYUK Madde 10 · İdari makamların sükutu", "2577", 2,
             "Cevapsız başvuru örneği."),
            ("iyuk-10", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-13", "iyuk-9", "İYUK Madde 9 · Görevli olmayan yerlere başvurma", "2577", 2,
             "Görevsizlikten sonraki süre örneği."),
            ("iyuk-9", "iyuk-13", "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması", "2577", 3,
             "2. Ön başvuru istisnası örneği."),
            ("iyuk-7", "iyuk-14", "İYUK Madde 14 · Dilekçeler üzerine ilk inceleme", "2577", 3,
             "İlk incelemenin devamı."),
            ("iyuk-14", "iyuk-7", "İYUK Madde 7 · Dava açma süresi", "2577", 1, "Örnek dava açma süresi"),
            ("iyuk-8", "iyuk-14", "İYUK Madde 14 · Dilekçeler üzerine ilk inceleme", "2577", 3,
             "İlk incelemenin devamı."),
            ("iyuk-14", "iyuk-8", "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "2577", 2,
             "Örnek süre hesabı"),
            ("iyuk-14", "iyuk-61", "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)", "2577", 4,
             "Çalışma arası devam metni."),
            ("iyuk-61", "iyuk-14", "İYUK Madde 14 · Dilekçeler üzerine ilk inceleme", "2577", 3,
             "İlk incelemenin devamı."),
        )
        for start, destination, label, law, page, body in links:
            with self.subTest(start=start, destination=destination):
                related = self.client.get(f"/madde/{start}", params={"sekme": "maddeler"})
                self.assertEqual(related.status_code, 200)
                card = related.text.split(f"<summary>{label}</summary>", 1)[1].split("</details>", 1)[0]
                self.assertIn("Konu bağlantısı", card)
                self.assertIn(body, card)
                self.assertIn(f'href="/madde/{destination}"', card)
                self.assertIn(f'href="/pdf/{law}#page={page}"', card)
                self.assertEqual(self.client.get(f"/madde/{destination}").status_code, 200)

    def test_teblig_article_9_opens_directly_and_links_back_to_vuk(self):
        search = self.client.get("/", params={"q": "596 m. 9"})
        self.assertIn('href="/madde/596-9">Maddeye git', search.text)
        result = self.client.get("/madde/596-9")
        self.assertEqual(result.status_code, 200)
        self.assertIn('id="madde-9">Madde 9', result.text)
        self.assertIn('aria-current="page">Tebliğ maddesi', result.text)
        self.assertIn("(2) e-Devlet erişimi örneği.", result.text)
        self.assertIn("(6) Delil kayıtları örneği.", result.text)
        self.assertIn("/pdf/596#page=1", result.text)
        self.assertNotIn("Bilgilendirme", result.text)
        self.assertNotIn("Madde 10", result.text)

        vuk_path = "/madde/vuk-107-a"
        related = self.client.get(vuk_path, params={"sekme": "maddeler"})
        self.assertIn("<summary>596 sayılı Tebliğ Madde 9 · Elektronik tebligat</summary>", related.text)
        self.assertIn('href="/madde/596-9"', related.text)
        self.assertIn("Uygulama bağlantısı", related.text)
        tebligler = self.client.get(vuk_path, params={"sekme": "tebligler"})
        self.assertIn('href="/madde/596-9">9. maddeye git', tebligler.text)

        reverse = self.client.get("/madde/596-9", params={"sekme": "maddeler"})
        self.assertIn("<summary>VUK Madde 107/A · Elektronik ortamda tebliğ</summary>", reverse.text)
        self.assertIn(f'href="{vuk_path}"', reverse.text)
        self.assertIn('href="/pdf/213#page=2"', reverse.text)
        self.assertIn("Dayanak bağlantısı", reverse.text)

    def test_search_empty_and_invalid_results(self):
        no_results = self.client.get("/", params={"q": "VUK 9876"})
        self.assertEqual(no_results.status_code, 200)
        self.assertIn("uyan sayfa bulunamadı", no_results.text)
        invalid = self.client.get("/", params={"q": "!!!"})
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('role="alert"', invalid.text)
        self.assertEqual(self.client.get("/", params={"q": "a" * 301}).status_code, 400)

    def test_keyword_results_and_pdf_bytes(self):
        response = self.client.get("/", params={"q": "elektronik tebligat"})
        self.assertIn("/pdf/213#page=2", response.text)
        self.assertIn("/pdf/596#page=1", response.text)
        pdf = self.client.get("/pdf/596-ekler")
        self.assertEqual(pdf.content, b"%PDF-annex")
        self.assertEqual(pdf.headers["content-type"], "application/pdf")
        self.assertIn("inline;", pdf.headers["content-disposition"])
        self.assertEqual(self.client.get("/pdf/unknown").status_code, 404)
        self.assertEqual(self.client.post("/").status_code, 405)

    def test_loopback_requires_both_local_client_and_host(self):
        bad_host = self.client.get("/", headers={"host": "other.example"})
        self.assertEqual(bad_host.status_code, 403)
        with TestClient(self.app, base_url="http://127.0.0.1", client=("192.0.2.8", 5000)) as outside:
            self.assertEqual(outside.get("/pdf/213", headers={"x-forwarded-for": "127.0.0.1"}).status_code, 403)

    def test_corrupt_pdf_or_changed_manifest_fails_at_startup(self):
        manifest = self.manifest.read_bytes()
        self.manifest.write_bytes(manifest + b"\n")
        with self.assertRaisesRegex(ValueError, "Arama dizini"):
            create_app(self.index, self.package)
        self.manifest.write_bytes(manifest)
        (self.package / PUBLIC_FILES["213"]).write_bytes(b"%PDF-modified")
        with self.assertRaisesRegex(ValueError, "PDF’si kaynak kaydıyla"):
            create_app(self.index, self.package)

    def test_unknown_text_basis_fails_at_startup(self):
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["documents"][0]["local_files"][0]["text_basis"] = "unknown_basis"
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "metin türü"):
            create_app(self.index, self.package)

    def test_article_pages_warn_about_extraction_and_name_the_source(self):
        package_id = sha256(self.manifest.read_bytes()).hexdigest()[:12]
        clean = self.client.get("/madde/iyuk-7")
        self.assertEqual(clean.status_code, 200)
        self.assertIn(EXTRACTION_NOTICE, clean.text)
        self.assertIn("Derlenmiş güncel metin. Resmî Gazete yayını değildir.", clean.text)
        self.assertIn("Yerel PDF www.mevzuat.gov.tr sitesinden alındı.", clean.text)
        self.assertIn("Yürürlük ve sürüm ayrıca kontrol edilmelidir.", clean.text)
        self.assertIn(f"Paket kimliği: {package_id}.", clean.text)
        self.assertNotIn('class="skipped-warning"', clean.text)

        skipped = self.client.get("/madde/5604-1")
        self.assertEqual(skipped.status_code, 200)
        self.assertIn('class="skipped-warning"', skipped.text)
        self.assertIn("PDF sayfa 1 içinde dipnot sanılan satırlar gösterilmedi", skipped.text)

        teblig = self.client.get("/madde/596-9")
        self.assertIn("Yayımlandığı hâliyle ilk metin. Sonraki değişiklikleri içermez.", teblig.text)
        self.assertIn("Yerel PDF www.asmmmo.org.tr sitesinden alındı (kopya).", teblig.text)
        self.assertIn("PDF sayfa 1 (yerel kopya: www.asmmmo.org.tr)</a>", teblig.text)

    def test_related_cards_mark_explanations_as_unapproved_drafts(self):
        for slug in ("vuk-107-a", "iyuk-7", "iyuk-61", "5604-1", "596-9"):
            with self.subTest(slug=slug):
                related = self.client.get(f"/madde/{slug}", params={"sekme": "maddeler"})
                cards = related.text.split('<details class="relation-card">')[1:]
                self.assertTrue(cards)
                for card in cards:
                    card = card.split("</details>", 1)[0]
                    self.assertIn(f'<span class="draft-label">{DRAFT_LABEL}</span>', card)
                    self.assertIn(EXTRACTION_NOTICE, card)
        vuk = self.client.get("/madde/vuk-107-a", params={"sekme": "maddeler"})
        card = vuk.text.split("<summary>VUK Mükerrer Madde 257 · Yetki</summary>", 1)[1].split("</details>", 1)[0]
        self.assertIn("PDF sayfa 4 içinde dipnot sanılan satırlar gösterilmedi", card)
        communique = self.client.get("/madde/vuk-107-a", params={"sekme": "tebligler"})
        self.assertIn(DRAFT_LABEL, communique.text)
        self.assertIn(EXTRACTION_NOTICE, communique.text)
        self.assertIn("Resmî Gazete (resmî yayın)</a>", communique.text)
        self.assertIn("Tebliğ PDF (yerel kopya: www.asmmmo.org.tr)</a>", communique.text)

    def test_official_links_name_what_they_open(self):
        for slug, label in (("vuk-107-a", "GİB’de maddeyi aç"), ("iyuk-7", "GİB’de maddeyi aç"),
                            ("iyuk-8", "GİB kanun sayfası (genel, maddeye gitmez)"),
                            ("5604-1", "GİB kanun sayfası (genel, maddeye gitmez)"),
                            ("596-9", "GİB’de tebliği aç")):
            with self.subTest(slug=slug):
                page = self.client.get(f"/madde/{slug}")
                self.assertIn(f">{label}</a>", page.text)
                self.assertNotIn("GİB’de kaynağı aç", page.text)

    def test_search_excerpt_warns_when_article_text_skipped_lines(self):
        skipped = self.client.get("/", params={"q": "5604 m. 1"})
        self.assertEqual(skipped.status_code, 200)
        self.assertIn("(9) Son fıkra.", skipped.text)
        self.assertIn("<strong>Alıntı eksik olabilir:</strong>", skipped.text)
        self.assertIn("PDF sayfa 1 içinde dipnot sanılan satırlar atlandı", skipped.text)
        # Excerpts built from raw page text, or from articles without skipped lines, carry no such warning.
        for query in ("VUK 107/A", "elektronik tebligat", "İYUK m. 15"):
            with self.subTest(query=query):
                clean = self.client.get("/", params={"q": query})
                self.assertEqual(clean.status_code, 200)
                self.assertNotIn("Alıntı eksik olabilir", clean.text)

    def test_home_marks_the_local_teblig_pdf_as_a_copy(self):
        home = self.client.get("/")
        self.assertEqual(home.text.count("(yerel kopya: www.asmmmo.org.tr)"), 1)
        search = self.client.get("/", params={"q": "596 m. 9"})
        self.assertIn("PDF sayfa 1 (yerel kopya: www.asmmmo.org.tr)", search.text)
        other = self.client.get("/", params={"q": "İYUK m. 7"})
        self.assertNotIn("PDF sayfa 1 (yerel kopya", other.text.split("Mevzuat belgeleri", 1)[0])

    def test_read_article_reports_skipped_lines_or_refuses_uncertain_text(self):
        clean = [(1, f"Madde 7 – 1. Birinci fıkra.\n        2. İkinci fıkra.\n{BOUNDARY}\nMadde 8 – x")]
        with closing(article_db(clean)) as db:
            result = read_article(db, "2577", "7", BOUNDARY)
        self.assertEqual(result["paragraphs"], ["1. Birinci fıkra.", "2. İkinci fıkra."])
        self.assertEqual(result["skipped_pages"], [])

        # A lone number inside the article still drops the rest of that page; the page must be reported.
        mid_article = [(1, "Madde 7 – 1. Birinci fıkra.\n        2\n        3. Atlanan fıkra.\n"),
                       (2, f"        4. Son fıkra.\n{BOUNDARY}\nMadde 8 – x")]
        with closing(article_db(mid_article)) as db:
            result = read_article(db, "2577", "7", BOUNDARY)
        self.assertNotIn("3. Atlanan fıkra.", " ".join(result["paragraphs"]))
        self.assertEqual(result["skipped_pages"], [1])

        refused = {
            "missing boundary": [(1, "Madde 7 – 1. Birinci fıkra.\n        2. İkinci fıkra.")],
            "unexpected heading": [(1, f"Madde 7 – 1. Birinci fıkra.\nMadde 8 – x\n{BOUNDARY}")],
            "page gap": [(1, "Madde 7 – 1. Birinci fıkra.\n"), (3, f"        2. Fıkra.\n{BOUNDARY}")],
            "number hides boundary": [(1, f"Madde 7 – 1. Birinci fıkra.\n        60\n{BOUNDARY}\nMadde 8 – x")],
        }
        for name, pages in refused.items():
            with self.subTest(name=name), closing(article_db(pages)) as db:
                self.assertIsNone(read_article(db, "2577", "7", BOUNDARY))

    def test_local_check_rejects_foreign_hosts_and_clients(self):
        for host, client in (("127.0.0.1:8769", "127.0.0.1"), ("localhost:8769", "127.0.0.1"),
                             ("[::1]:8769", "::1")):
            with self.subTest(host=host, client=client):
                self.assertTrue(is_local(local_request(host, client)))
        for host, client in (("127.0.0.1.evil.example", "127.0.0.1"), ("evil.example@127.0.0.1", "127.0.0.1"),
                             ("127.0.0.1@evil.example", "127.0.0.1"), ("", "127.0.0.1"), (None, "127.0.0.1"),
                             ("[::1", "::1"), ("localhost.", "127.0.0.1"), ("127.0.0.1", "192.0.2.8"),
                             ("127.0.0.1", None)):
            with self.subTest(host=host, client=client):
                self.assertFalse(is_local(local_request(host, client)))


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
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LocalLegislationPreviewTests)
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
    print(f"--- test_local_legislation_preview_isolated: {passed} passed, {failed} failed ---")
    return int(failed != 0)


if __name__ == "__main__":
    sys.exit(main())

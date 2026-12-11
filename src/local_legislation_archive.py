"""Çevrimdışı, sayfa düzeyinde büro mevzuat araması."""

# Arşiv, yerel PDF paketi ve SQLite diziniyle çalışır.
# Kaynak adresleri yalnız referans metadatasıdır.

import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import tempfile

from .local_legislation_search import LAW_NUMBERS, REFERENCE, search_text
from .query_parser import normalize_text


SOURCES = {
    "213": "https://www.mevzuat.gov.tr/MevzuatMetin/1.4.213.pdf",
    "2577": "https://www.mevzuat.gov.tr/MevzuatMetin/1.5.2577.pdf",
    "3065": "https://www.mevzuat.gov.tr/MevzuatMetin/1.5.3065.pdf",
    "5604": "https://www.mevzuat.gov.tr/MevzuatMetin/1.5.5604.pdf",
    "596": "https://www.resmigazete.gov.tr/eskiler/2026/10/20261011-4.htm",
}
TEBLIG_COPY = (
    "https://www.asmmmo.org.tr/storage/Files/News/Documents/"
    "10-11-Vergi%20Usul%20Kanunu%20Genel%20Tebli%C4%9Fi%20%28S%C4%B1ra%20No%20596%29.pdf"
)
APP_ID = 0x564D4152
SCHEMA_VERSION = 1
PDF_LIMIT = 15 * 1024 * 1024
ARTICLE_ID = r"[0-9]+(?:[ \t]*/[ \t]*[a-z])?"
ARTICLE_KIND = r"(?:gecici|mukerrer|ek)"
HEADING = re.compile(
    rf"^[ \t]*(?:(?P<prefix>{ARTICLE_KIND})[ \t]+)?madde[ \t]+"
    rf"(?P<article>{ARTICLE_ID})[ \t]*[-–—]",
    re.MULTILINE,
)
SPECIAL_REFERENCE = re.compile(
    rf"(?P<law>iyuk|vuk|kdvk?|[0-9]{{3,5}})\s+"
    rf"(?P<prefix>{ARTICLE_KIND})\s+(?:m\.?\s*|madde\s+)?(?P<article>{ARTICLE_ID})[.?]?"
)


def article_key(prefix, article):
    number = re.sub(r"\s+", "", article).upper()
    return f"{prefix} {number}" if prefix else number


def read_limited(path, limit):
    with path.open("rb") as stream:
        content = stream.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f"Dosya boyut sınırını aşıyor ({path.name}).")
    return content


def extract_pages(pdf, executable):
    # Poppler'a manifestten doğrulanan baytları ilet; PDF bağlantıları takip edilmez.
    result = subprocess.run(
        [executable, "-layout", "-enc", "UTF-8", "-", "-"],
        input=pdf, capture_output=True, check=True, timeout=45, shell=False,
    )
    return result.stdout.decode("utf-8").removesuffix("\f").split("\f")


def verified_sources(package, manifest_bytes):
    manifest = json.loads(manifest_bytes)
    records = manifest["documents"]
    numbers = [doc["no"] for doc in records]
    if len(numbers) != len(SOURCES) or set(numbers) != SOURCES.keys():
        raise ValueError("Beklenen beş mevzuat kaydı manifestte tam olarak birer kez bulunmalı.")
    seen = set()
    for doc in records:
        number = doc["no"]
        selected = [item for item in doc["local_files"] if item["contains_annexes"] is False]
        if len(selected) != 1:
            raise ValueError(f"{number} için tek bir ana metin PDF’si gerekli.")
        source = selected[0]
        source_url = SOURCES[number]
        origin = TEBLIG_COPY if number == "596" else source_url
        basis = "as_published_original" if number == "596" else "editorially_consolidated_current"
        if source["source_url"] != origin or source["text_basis"] != basis:
            raise ValueError(f"{number} için kaynak adresi veya metin türü beklenen kayıtla uyuşmuyor.")
        filename = source["path"]
        if not re.fullmatch(r"[a-z0-9-]+\.pdf", filename) or filename in seen:
            raise ValueError("PDF dosya adı geçersiz veya tekrarlanıyor.")
        literal_path = package / filename
        if literal_path.resolve(strict=True) != literal_path:
            raise ValueError("PDF doğrudan paket klasöründe bulunmalı.")
        seen.add(filename)
        pdf = read_limited(literal_path, PDF_LIMIT)
        digest = sha256(pdf).hexdigest()
        if not pdf.startswith(b"%PDF-") or len(pdf) != source["size_bytes"] or digest != source["sha256"]:
            raise ValueError(f"PDF boyutu veya SHA-256 özeti uyuşmuyor ({filename}).")
        yield doc, source, literal_path, source_url, pdf


def build_index(package, output, executable):
    package = Path(package).resolve(strict=True)
    output = Path(output)
    target = output.parent.resolve(strict=True) / output.name
    if target.exists() or target.is_symlink():
        raise FileExistsError("Dizin dosyası zaten var. Yeni bir dosya adı kullanın.")
    manifest_path = package / "kaynak-manifesti.json"
    if manifest_path.resolve(strict=True) != manifest_path:
        raise ValueError("Kaynak manifesti doğrudan paket klasöründe bulunmalı.")
    manifest_bytes = read_limited(manifest_path, 128 * 1024)
    # Önce geçici veritabanını tamamla, sonra aynı dizinde üzerine yazmadan yayımla.
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".mevzuat-") as temporary:
        staged = Path(temporary) / "mevzuat.sqlite3"
        with closing(sqlite3.connect(staged)) as db, db:
            db.executescript(f"""
                PRAGMA application_id = {APP_ID};
                PRAGMA user_version = {SCHEMA_VERSION};
                CREATE TABLE metadata (manifest_sha256 TEXT NOT NULL);
                CREATE TABLE documents (
                    law_number TEXT PRIMARY KEY, title TEXT NOT NULL, local_pdf TEXT NOT NULL,
                    source_url TEXT NOT NULL, archive_source_url TEXT NOT NULL,
                    text_basis TEXT NOT NULL, pdf_sha256 TEXT NOT NULL
                );
                CREATE TABLE pages (
                    id INTEGER PRIMARY KEY, law_number TEXT NOT NULL, pdf_page INTEGER NOT NULL,
                    text TEXT NOT NULL, UNIQUE (law_number, pdf_page)
                );
                CREATE TABLE headings (
                    article TEXT NOT NULL, page_id INTEGER NOT NULL, PRIMARY KEY (article, page_id)
                );
                CREATE VIRTUAL TABLE page_search USING fts5(title, text);
            """)
            db.execute("INSERT INTO metadata VALUES (?)", (sha256(manifest_bytes).hexdigest(),))
            for doc, source, path, url, pdf in verified_sources(package, manifest_bytes):
                pages = extract_pages(pdf, executable)
                if len(pages) != source["page_count"] or not any(page.strip() for page in pages):
                    raise ValueError(f"PDF sayfa sayısı uyuşmuyor veya metin yok ({path.name}).")
                number, title = doc["no"], doc["title"]
                db.execute("INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?, ?)", (
                    number, title, str(path), url, source["source_url"], source["text_basis"], source["sha256"],
                ))
                for page_number, page in enumerate(pages, 1):
                    if not page.strip():
                        continue
                    page_id = db.execute(
                        "INSERT INTO pages (law_number, pdf_page, text) VALUES (?, ?, ?)",
                        (number, page_number, page),
                    ).lastrowid
                    normalized_page = search_text(page)
                    db.execute("INSERT INTO page_search (rowid, title, text) VALUES (?, ?, ?)",
                               (page_id, search_text(title), normalized_page))
                    articles = {article_key(match["prefix"], match["article"])
                                for match in HEADING.finditer(normalized_page)}
                    db.executemany("INSERT INTO headings VALUES (?, ?)",
                                   ((article, page_id) for article in sorted(articles)))
            result = {
                "documents": db.execute("SELECT count(*) FROM documents").fetchone()[0],
                "indexed_pages": db.execute("SELECT count(*) FROM pages").fetchone()[0],
                "index": str(target),
            }
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("SQLite bütünlük kontrolü başarısız.")
        os.link(staged, target)
    return result


def query_reference(normalized):
    if match := SPECIAL_REFERENCE.fullmatch(normalized):
        return LAW_NUMBERS.get(match["law"], match["law"]), article_key(match["prefix"], match["article"])
    if match := REFERENCE.fullmatch(normalized):
        return match["number"] or LAW_NUMBERS[match["alias"]], article_key(None, match["article"])
    return None


def excerpt(text, terms, article):
    lines = [normalize_text(line) for line in text.splitlines() if line.strip()]
    start = 0
    if article:
        for index, line in enumerate(lines):
            heading = HEADING.match(search_text(line))
            if heading and article_key(heading["prefix"], heading["article"]) == article:
                start = index
                break
    else:
        first_partial = None
        for index, line in enumerate(lines):
            words = set(re.findall(r"[^\W_]+", search_text(line)))
            if words.issuperset(terms):
                start = index
                break
            if first_partial is None and words.intersection(terms):
                first_partial = index
        else:
            start = first_partial or 0
    return " ".join(lines[start:])[:460]


def search_index(index, query, limit=12):
    if not 1 <= limit <= 50:
        raise ValueError("Sonuç sınırı 1–50 arasında olmalı.")
    normalized = search_text(normalize_text(query))
    if not normalized or len(normalized) > 300:
        raise ValueError("Sorgu 1–300 karakter arasında olmalı.")
    reference = query_reference(normalized)
    terms = re.findall(r"[^\W_]+", normalized)
    article = reference[1] if reference else None
    base_query = """
        SELECT d.*, p.pdf_page, p.text
        FROM pages p JOIN documents d USING (law_number)
    """
    uri = Path(index).resolve(strict=True).as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        if (db.execute("PRAGMA application_id").fetchone()[0] != APP_ID
                or db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION):
            raise ValueError("Dosya desteklenen büro mevzuat dizini biçiminde değil.")
        if reference:
            rows = db.execute(base_query + """
                JOIN headings h ON h.page_id = p.id
                WHERE p.law_number = ? AND h.article = ?
                ORDER BY p.pdf_page LIMIT ?
            """, (*reference, limit))
        else:
            if not terms:
                raise ValueError("Sorgu en az bir harf veya sayı içermeli.")
            match = " AND ".join(f'"{term}"' for term in terms)
            rows = db.execute(base_query + """
                JOIN page_search ON page_search.rowid = p.id
                WHERE page_search MATCH ?
                ORDER BY bm25(page_search), p.law_number, p.pdf_page LIMIT ?
            """, (match, limit))
        hits = []
        for row in rows:
            hit = dict(row)
            hit["excerpt"] = excerpt(hit.pop("text"), terms, article)
            hits.append(hit)
        manifest_sha256 = db.execute("SELECT manifest_sha256 FROM metadata").fetchone()[0]
    return {"mode": "article_heading" if reference else "full_text", "article": article,
            "manifest_sha256": manifest_sha256, "hits": hits}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog=(
            "Manifest ve PDF kontrolleri paket bütünlüğüyle sınırlıdır. Resmî metinle "
            "eşdeğerlik, yürürlük ve sürüm ayrı hukuki inceleme gerektirir."
        ),
    )
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Paket PDF’lerinden yeni bir yerel dizin oluştur.")
    build.add_argument("--package", required=True, type=Path, help="Yerel manifest ve PDF klasörü.")
    build.add_argument("--output", required=True, type=Path, help="Yeni yerel SQLite dizininin dosya yolu.")
    build.add_argument("--pdftotext", help="Güvenilir yerel Poppler pdftotext çalıştırılabilir dosyası.")
    search = commands.add_parser("search", help="PDF sayfalarında çevrimdışı arama yap.")
    search.add_argument("--index", required=True, type=Path, help="Yerel SQLite dizininin dosya yolu.")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=12)
    args = parser.parse_args(argv)
    try:
        if args.command == "search":
            result = search_index(args.index, args.query, args.limit)
        else:
            executable = args.pdftotext or shutil.which("pdftotext")
            if not executable:
                raise ValueError("Yerel pdftotext programı bulunamadı.")
            result = build_index(args.package, args.output, executable)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, subprocess.SubprocessError) as error:
        parser.exit(2, f"Mevzuat dizini işlemi durdu: {error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

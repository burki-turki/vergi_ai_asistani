"""Çevrimdışı sentetik mevzuat araması.

Kullanım: python -m src.local_legislation_search "VUK 107/A" --input ornek.json
Girdi, synthetic=true ve records dizisi içeren bir JSON nesnesidir.
Kayıt alanları: law_number, article, title, version_id, valid_from,
valid_through (tarih veya null), source_url, text. Tarihler ISO biçimindedir.
source_url yalnız girdi metadatasıdır ve ağ üzerinden doğrulanmaz.
Sürüm seçiciye verilen verified alanları sentetik varsayımları temsil eder.
"""

import argparse
from collections import defaultdict
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata
from urllib.parse import urlsplit

from .provision_version_policy import select_provision_versions
from .query_parser import normalize_text


LAW_NUMBERS = {"vuk": "213", "iyuk": "2577", "kdv": "3065", "kdvk": "3065"}
ARTICLE = re.compile(r"[0-9]+(?:/[A-Z])?")
REFERENCE = re.compile(
    r"(?:(?:kanun\s+no\s*:?\s*)?(?P<number>[0-9]{3,5})"
    r"(?:\s+sayili\s+kanun(?:un)?)?|(?P<alias>iyuk|vuk|kdvk?))"
    r"[\s,:]+(?:(?:m\.?|madde)\s*)?(?P<article>[0-9]+(?:\s*/\s*[a-z])?)"
    r"(?:\s*\.?\s*maddesi)?[.?]?"
)


def search_text(value: str) -> str:
    letters = unicodedata.normalize("NFKD", value.casefold().replace("ı", "i"))
    return "".join(char for char in letters if not unicodedata.combining(char))


def iso_date(value: str) -> date:
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError("Tarih YYYY-AA-GG biçiminde olmalı.")
    return result


@dataclass(frozen=True)
class LegislationRecord:
    law_number: str
    article: str
    title: str
    version_id: str
    valid_from: str
    valid_through: str | None
    source_url: str
    text: str

    @property
    def key(self) -> tuple[str, str]:
        return self.law_number, self.article

    def validate(self) -> None:
        for name in ("law_number", "article", "title", "version_id", "valid_from", "source_url", "text"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} boş olmayan bir metin olmalı.")
        if not re.fullmatch(r"[0-9]{3,5}", self.law_number) or not ARTICLE.fullmatch(self.article):
            raise ValueError("Kanun numarası veya madde biçimi geçersiz.")
        start = iso_date(self.valid_from)
        if self.valid_through is not None and iso_date(self.valid_through) < start:
            raise ValueError("Bitiş tarihi başlangıç tarihinden önce olamaz.")
        url = urlsplit(self.source_url)
        if url.scheme != "https" or not url.hostname or url.username is not None:
            raise ValueError("Kaynak bağlantısı geçerli bir HTTPS adresi olmalı.")

    def version_candidate(self) -> dict:
        return {
            "provision_id": f"{self.law_number}:{self.article}",
            "provision_version_id": self.version_id,
            "verification_state": "verified",
            # Bu tarihler sentetik girdinin beyan ettiği test koşullarıdır.
            "formal": {
                "verified": True,
                "status": "active",
                "valid_from": self.valid_from,
                "valid_through": self.valid_through,
            },
        }


def search(payload: dict, query: str, *, as_of: str | None = None) -> dict:
    """Tam madde eşleşmesi veya BM25 ile sıralanmış kaynak kayıtları döndürür."""
    if not isinstance(payload, dict) or payload.get("synthetic") is not True:
        raise ValueError("Girdi açıkça sentetik olarak işaretlenmeli.")
    rows = payload.get("records")
    if not isinstance(rows, list):
        raise ValueError("Girdide bir records dizisi olmalı.")

    records = []
    groups = defaultdict(dict)
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(LegislationRecord.__dataclass_fields__):
            raise ValueError("Mevzuat kaydının alanları geçersiz.")
        record = LegislationRecord(**row)
        record.validate()
        versions = groups[record.key]
        if record.version_id in versions:
            raise ValueError("Bir maddeye ait sürüm kimliği tekrarlanıyor.")
        versions[record.version_id] = record
        records.append(record)

    if as_of is not None:
        iso_date(as_of)
    normalized = search_text(normalize_text(query))
    reference = REFERENCE.fullmatch(normalized)
    if reference:
        law_number = reference["number"] or LAW_NUMBERS[reference["alias"]]
        article = re.sub(r"\s+", "", reference["article"]).upper()
        mode = "direct"
        candidates = list(groups.get((law_number, article), {}).values())
    else:
        terms = re.findall(r"[^\W_]+", normalized)
        if not terms:
            raise ValueError("Sorgu en az bir harf veya sayı içermeli.")
        mode = "full_text"
        match = " AND ".join(f'"{term}"' for term in terms)
        with closing(sqlite3.connect(":memory:")) as connection:
            connection.execute("CREATE VIRTUAL TABLE terms USING fts5(title, text)")
            connection.executemany(
                "INSERT INTO terms(rowid, title, text) VALUES (?, ?, ?)",
                ((i, search_text(row.title), search_text(row.text)) for i, row in enumerate(records, 1)),
            )
            matches = connection.execute(
                "SELECT rowid FROM terms WHERE terms MATCH ? ORDER BY bm25(terms), rowid", (match,)
            )
            candidates = [records[rowid - 1] for (rowid,) in matches]

    unresolved = []
    if as_of is not None:
        selected = {}
        for key in dict.fromkeys(record.key for record in candidates):
            versions = groups[key]
            selection = select_provision_versions(
                [record.version_candidate() for record in versions.values()],
                temporal_mode="historical_date",
                query_date=as_of,
            )
            selected[key] = {item["provision_version_id"] for item in selection["selected_candidates"]}
            if selection["selection_status"] == "version_conflict":
                unresolved.append({"law_number": key[0], "article": key[1]})
        candidates = [record for record in candidates if record.version_id in selected[record.key]]

    return {
        "synthetic": True,
        "mode": mode,
        "as_of": as_of,
        "hits": [asdict(record) for record in candidates],
        "version_conflicts": unresolved,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Sentetik mevzuat kayıtlarında yerel arama.")
    parser.add_argument("query", help="Madde referansı veya aranacak kelimeler.")
    parser.add_argument("--input", default="-", help="Sentetik JSON dosyası veya standart girdi için '-'.")
    parser.add_argument("--as-of", help="Sürüm karşılaştırma tarihi (YYYY-AA-GG).")
    args = parser.parse_args(argv)
    try:
        if args.input == "-":
            payload = json.load(sys.stdin)
        else:
            with Path(args.input).open(encoding="utf-8-sig") as stream:
                payload = json.load(stream)
        result = search(payload, args.query, as_of=args.as_of)
    except (OSError, TypeError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"Arama girdisi veya yerel indeks kullanılamadı ({type(error).__name__}).\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

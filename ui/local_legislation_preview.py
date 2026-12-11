"""Büro pilotunun yerel mevzuat aramasını tarayıcıda açar."""

import argparse
from contextlib import closing
from hashlib import sha256
import ipaddress
import json
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse, Response
from fastapi.templating import Jinja2Templates
import uvicorn

from src.local_legislation_archive import HEADING, SOURCES, article_key, read_limited, search_index, search_text


PUBLIC_FILES = {
    "2577": "2577-idari-yargilama-usulu-kanunu.pdf",
    "213": "213-vergi-usul-kanunu.pdf",
    "5604": "5604-mali-tatil-kanunu.pdf",
    "3065": "3065-katma-deger-vergisi-kanunu.pdf",
    "596": "596-vuk-genel-tebligi-ana-metin.pdf",
    "596-ekler": "596-vuk-genel-tebligi-ekleri.pdf",
}
EXAMPLES = ("VUK 107/A", "İYUK m. 7", "İYUK m. 8", "5604 m. 1", "596 m. 9", "elektronik tebligat", "Malî tatil")
RESULT_LIMIT = 12
ALLOWED_HOSTS = {"127.0.0.1", "localhost", "::1"}
ARTICLE_SECTIONS = {"metin": "Kanun maddesi", "maddeler": "İlgili maddeler"}
TEXT_BASIS_LABELS = {
    "editorially_consolidated_current": "Derlenmiş güncel metin. Resmî Gazete yayını değildir.",
    "as_published_original": "Yayımlandığı hâliyle ilk metin. Sonraki değişiklikleri içermez.",
}
ARTICLE_TOPICS = {
    "vuk-107-a": ("213", "107/A", "VUK 107/A", "213 sayılı Vergi Usul Kanunu", "Elektronik ortamda tebliğ",
                   "https://gib.gov.tr/mevzuat/kanun/434/madde/7635"),
    "iyuk-7": ("2577", "7", "İYUK m. 7", "2577 sayılı İdari Yargılama Usulü Kanunu", "Dava açma süresi",
               "https://gib.gov.tr/mevzuat/kanun/452/madde/7595"),
    "iyuk-8": ("2577", "8", "İYUK m. 8", "2577 sayılı İdari Yargılama Usulü Kanunu", "Sürelerle ilgili genel esaslar",
               "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-9": ("2577", "9", "İYUK m. 9", "2577 sayılı İdari Yargılama Usulü Kanunu", "Görevli olmayan yerlere başvurma",
               "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-10": ("2577", "10", "İYUK m. 10", "2577 sayılı İdari Yargılama Usulü Kanunu", "İdari makamların sükutu",
                "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-11": ("2577", "11", "İYUK m. 11", "2577 sayılı İdari Yargılama Usulü Kanunu", "Üst makamlara başvurma",
                "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-12": ("2577", "12", "İYUK m. 12", "2577 sayılı İdari Yargılama Usulü Kanunu", "İptal ve tam yargı davaları",
                "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-13": ("2577", "13", "İYUK m. 13", "2577 sayılı İdari Yargılama Usulü Kanunu",
                "Doğrudan doğruya tam yargı davası açılması", "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-14": ("2577", "14", "İYUK m. 14", "2577 sayılı İdari Yargılama Usulü Kanunu",
                "Dilekçeler üzerine ilk inceleme", "https://gib.gov.tr/mevzuat/kanun/452"),
    "iyuk-61": ("2577", "61", "İYUK m. 61", "2577 sayılı İdari Yargılama Usulü Kanunu", "Çalışmaya ara verme",
                "https://gib.gov.tr/mevzuat/kanun/452"),
    "5604-1": ("5604", "1", "5604 m. 1", "5604 sayılı Malî Tatil İhdas Edilmesi Hakkında Kanun", "Malî tatil",
               "https://gib.gov.tr/mevzuat/kanun/457"),
    "596-9": ("596", "9", "596 m. 9", "596 sayılı Vergi Usul Kanunu Genel Tebliği",
              "Elektronik tebligatın gönderilmesi ve muhataba iletilmesi",
              "https://gib.gov.tr/mevzuat/kanun/434/teblig/11884"),
}
ARTICLE_ENDS = {
    "213": {"107/A": "Hatalı tebliğler:", "93": "Tebliğ yapılacak kimseler:",
            "gecici 38": "Ceza hükümlerinde uygulama:", "mukerrer 257": "ÜÇÜNCÜ KİTAP"},
    "2577": {"7": "Sürelerle ilgili genel esaslar", "8": "Görevli olmayan yerlere başvurma:",
             "9": "İdari makamların sükutu:", "10": "Üst makamlara başvurma:",
             "11": "İptal ve tam yargı davaları:", "12": "Doğrudan doğruya tam yargı davası açılması:",
             "13": "Dilekçeler üzerine ilk inceleme:", "14": "İlk inceleme üzerine verilecek karar:",
             "61": "Nöbetçi mahkemenin görevleri:"},
    "5604": {"1": "2"},
    "596": {"9": "Bilgilendirme"},
}
MALI_TATIL_RELATION = (
    ("5604", "1"), "5604 Madde 1 · Malî tatil",
    "Konu bağlantısı · Vergiyle ilgili dava açma süreleri ve malî tatil hakkındaki düzenleme.",
)
ELEKTRONIK_TEBLIGAT_RELATION = (
    ("213", "107/A"), "VUK Madde 107/A · Elektronik ortamda tebliğ",
    "Konu bağlantısı · Elektronik ortamda tebliğin ne zaman yapılmış sayıldığına ilişkin düzenleme.",
)
TEBLIG_9_RELATION = (
    ("596", "9"), "596 sayılı Tebliğ Madde 9 · Elektronik tebligat",
    "Konu bağlantısı · Elektronik tebligatın muhataba iletilmesi ve tebliğ edilmiş sayılması.",
)
DAVA_ACMA_SURESI_RELATION = (
    ("2577", "7"), "İYUK Madde 7 · Dava açma süresi",
    "Konu bağlantısı · Dava açma süresi ve sürenin başlangıcı.",
)
SURE_HESABI_RELATION = (
    ("2577", "8"), "İYUK Madde 8 · Sürelerle ilgili genel esaslar",
    "Konu bağlantısı · Tebliğden sonra sürenin başlaması ve süre hesabının genel esasları.",
)
ADLI_TATIL_RELATION = (
    ("2577", "61"), "İYUK Madde 61 · Çalışmaya ara verme (adli tatil)",
    "Konu bağlantısı · İdari yargıda çalışmaya ara verme hükmü.",
)
GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION = (
    ("2577", "9"), "İYUK Madde 9 · Görevli olmayan yerlere başvurma",
    "Konu bağlantısı · Görevsizlik kararından sonra başvuru süresi.",
)
IDARI_MAKAMLARIN_SUKUTU_RELATION = (
    ("2577", "10"), "İYUK Madde 10 · İdari makamların sükutu",
    "Konu bağlantısı · İdareye yapılan başvuruya cevap verilmemesi hâlinde dava açma süresi.",
)
UST_MAKAMA_BASVURMA_RELATION = (
    ("2577", "11"), "İYUK Madde 11 · Üst makamlara başvurma",
    "Konu bağlantısı · Üst makama başvurunun dava açma süresine etkisi.",
)
IPTAL_VE_TAM_YARGI_RELATION = (
    ("2577", "12"), "İYUK Madde 12 · İptal ve tam yargı davaları",
    "Konu bağlantısı · İdari işlemden doğan iptal ve tam yargı davaları ile tam yargı davasının açılabileceği süre.",
)
DOGRUDAN_TAM_YARGI_RELATION = (
    ("2577", "13"), "İYUK Madde 13 · Doğrudan doğruya tam yargı davası açılması",
    "Konu bağlantısı · İdari eylemden doğan zararlar için idareye başvurma ve dava açma süreleri.",
)
ILK_INCELEME_RELATION = (
    ("2577", "14"), "İYUK Madde 14 · Dilekçeler üzerine ilk inceleme",
    "Konu bağlantısı · Dilekçelerin süre aşımı yönünden ilk incelemesi.",
)
ARTICLE_RELATIONS = {
    ("213", "107/A"): (
        (("596", "9"), "596 sayılı Tebliğ Madde 9 · Elektronik tebligat",
         "Uygulama bağlantısı · Tebliğin 9. maddesi, elektronik tebligatın gönderilmesi ve muhatabına iletilmesini düzenler."),
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
        (("213", "93"), "VUK Madde 93 · Tebliğ esasları", "107/A, tebliğ usullerini düzenleyen 93. maddeye atıf yapar."),
        (("213", "gecici 38"), "VUK Geçici Madde 38 · Geçiş hükmü",
         "Geçici 38. madde, 107/A kapsamında sisteme daha önce dâhil olanları düzenler."),
        (("213", "mukerrer 257"), "VUK Mükerrer Madde 257 · Yetki",
         "596 sayılı Tebliğin 2. maddesi, 107/A ile birlikte mükerrer 257. maddenin dördüncü fıkrasını dayanak gösterir."),
    ),
    ("2577", "7"): (
        (("2577", "8"), "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "Sürenin başlangıcı, tatil günleri ve son gün hesabı."),
        ADLI_TATIL_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ILK_INCELEME_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("2577", "8"): (
        (("2577", "7"), "İYUK Madde 7 · Dava açma süresi", "Dava açma süresini ve başlangıcını düzenler."),
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ILK_INCELEME_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        (("2577", "61"), "İYUK Madde 61 · Çalışmaya ara verme", "8. maddenin üçüncü fıkrasında geçen çalışma arası 61. maddede düzenlenir."),
        MALI_TATIL_RELATION,
    ),
    ("2577", "9"): (
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("2577", "10"): (
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("2577", "11"): (
        DAVA_ACMA_SURESI_RELATION,
        (("2577", "8"), "İYUK Madde 8 · Sürelerle ilgili genel esaslar",
         "Konu bağlantısı · Sürenin başlangıcı, tatil günleri ve son gün hesabı."),
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("2577", "12"): (
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("2577", "13"): (
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("2577", "14"): (
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        ADLI_TATIL_RELATION,
    ),
    ("2577", "61"): (
        DAVA_ACMA_SURESI_RELATION,
        (("2577", "8"), "İYUK Madde 8 · Sürelerle ilgili genel esaslar",
         "Konu bağlantısı · 8. maddenin üçüncü fıkrası, çalışmaya ara verme dönemine rastlayan süreleri düzenler."),
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ILK_INCELEME_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
        MALI_TATIL_RELATION,
    ),
    ("5604", "1"): (
        ADLI_TATIL_RELATION,
        (("2577", "7"), "İYUK Madde 7 · Dava açma süresi", "Dava açma süresi ve başlangıcına ilişkin genel düzenleme."),
        (("2577", "8"), "İYUK Madde 8 · Sürelerle ilgili genel esaslar", "Süre hesabına ilişkin genel düzenleme."),
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ELEKTRONIK_TEBLIGAT_RELATION,
        TEBLIG_9_RELATION,
    ),
    ("596", "9"): (
        (("213", "107/A"), "VUK Madde 107/A · Elektronik ortamda tebliğ",
         "Dayanak bağlantısı · Tebliğin 2. maddesi, VUK 107/A’nın altıncı fıkrasını dayanak gösterir."),
        DAVA_ACMA_SURESI_RELATION,
        SURE_HESABI_RELATION,
        GOREVLI_OLMAYAN_YERLERE_BASVURMA_RELATION,
        IDARI_MAKAMLARIN_SUKUTU_RELATION,
        UST_MAKAMA_BASVURMA_RELATION,
        IPTAL_VE_TAM_YARGI_RELATION,
        DOGRUDAN_TAM_YARGI_RELATION,
        ADLI_TATIL_RELATION,
        MALI_TATIL_RELATION,
    ),
}


def layout_paragraphs(lines):
    paragraphs = []
    continuation = False
    for line in lines:
        text = " ".join(line.split())
        if not text:
            continuation = False
        elif continuation and not line[0].isspace():
            separator = "" if paragraphs[-1].endswith("-") else " "
            paragraphs[-1] += separator + text
        else:
            paragraphs.append(text)
            continuation = True
    return paragraphs


def read_article(db, law_number, key, next_boundary):
    locations = db.execute("""
        SELECT p.pdf_page FROM headings h JOIN pages p ON h.page_id = p.id
        WHERE p.law_number = ? AND h.article = ?
    """, (law_number, key)).fetchall()
    if len(locations) != 1:
        return None
    start_page = locations[0][0]
    pages = db.execute("""
        SELECT pdf_page, text FROM pages WHERE law_number = ? AND pdf_page BETWEEN ? AND ?
        ORDER BY pdf_page
    """, (law_number, start_page, start_page + 7))
    body = []
    heading = None
    # Dipnot sanılarak atlanan satırların bulunduğu PDF sayfaları; ekranda uyarı olarak gösterilir.
    skipped_pages = []
    for expected, (page, content) in enumerate(pages, start=start_page):
        if expected != page:
            break
        for line in content.splitlines():
            if re.fullmatch(r"\s*[0-9]{1,3}\s*", line):
                # Tek başına duran sayı dipnot işareti sayılır; sayfanın kalanı atlanır.
                # Bu bir tahmindir: madde metni de olabilir, bu yüzden sessiz bırakılmaz.
                if heading is not None:
                    skipped_pages.append(page)
                break
            match = HEADING.match(search_text(line))
            line_key = article_key(match["prefix"], match["article"]) if match else None
            if heading is None:
                if line_key == key:
                    heading, first_line = re.split(r"\s*[-–—]\s*", " ".join(line.split()), maxsplit=1)
                    if first_line and re.fullmatch(r"(?:\([^()]*\)\s*)+", first_line):
                        heading = f"{heading} – {first_line}"
                    elif first_line:
                        body.append(first_line)
            elif line.strip() == next_boundary or line_key == next_boundary:
                paragraphs = layout_paragraphs(body)
                if not paragraphs:
                    return None
                return {"heading": heading, "paragraphs": paragraphs, "page": start_page,
                        "skipped_pages": skipped_pages}
            elif match:
                return None
            else:
                body.append(line)
    return None


def read_teblig(db):
    rows = db.execute("SELECT pdf_page, text FROM pages WHERE law_number = '596' ORDER BY pdf_page").fetchall()
    lines = []
    for _, text in rows:
        lines.extend(line for line in text.splitlines() if line.strip() != "Ekleri için tıklayınız.")
    headings = {article_key(match["prefix"], match["article"]) for line in lines
                if (match := HEADING.match(search_text(line)))}
    if headings != {*(str(number) for number in range(1, 18)), "gecici 1"}:
        return None
    return layout_paragraphs(lines)


def official_link_label(url):
    # Bağlantı adı, adresin gerçekten neyi açtığını söylemeli; GİB yerel metnin kaynağı değildir.
    path = urlsplit(url).path
    if "/madde/" in path:
        return "GİB’de maddeyi aç"
    if "/teblig/" in path:
        return "GİB’de tebliği aç"
    return "GİB kanun sayfası (genel, maddeye gitmez)"


def read_article_topics(index):
    with closing(sqlite3.connect(index.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        articles = {(law, key): read_article(db, law, key, end)
                    for law, bounds in ARTICLE_ENDS.items() for key, end in bounds.items()}
        teblig = read_teblig(db)
    teblig_text = search_text(" ".join(teblig or []))
    has_596_relation = "107/a maddesinin altinci fikrasi ile mukerrer 257" in teblig_text
    paths = {(law, key): f"/madde/{slug}" for slug, (law, key, *_) in ARTICLE_TOPICS.items()
             if articles[law, key] is not None}
    topics = {}
    for slug, (law, key, query, document_title, subtitle, official_url) in ARTICLE_TOPICS.items():
        primary = articles[law, key]
        if primary is None:
            continue
        related = []
        for (related_law, related_key), label, reason in ARTICLE_RELATIONS[law, key]:
            item = articles[related_law, related_key]
            if item is None:
                continue
            if {law, related_law} == {"213", "596"} and not has_596_relation:
                continue
            if related_key == "93" and "93 uncu maddede" not in search_text(" ".join(primary["paragraphs"])):
                continue
            if related_key == "gecici 38" and "107/a maddesi kapsaminda" not in search_text(" ".join(item["paragraphs"])):
                continue
            if related_key == "mukerrer 257" and not has_596_relation:
                continue
            related.append(dict(item, law=related_law, label=label, reason=reason,
                                path=paths.get((related_law, related_key))))
        tabs = dict(ARTICLE_SECTIONS)
        if law == "596":
            tabs["metin"] = "Tebliğ maddesi"
        communique = teblig if law == "213" and has_596_relation else None
        if communique:
            tabs["tebligler"] = "İlgili tebliğler"
        topics[slug] = {"law": law, "key": key, "query": query, "document_title": document_title,
                        "subtitle": subtitle, "official_url": official_url,
                        "official_label": official_link_label(official_url), "primary": primary,
                        "related": related, "teblig": communique, "tabs": tabs, "path": paths[law, key],
                        "anchor": f"madde-{key.lower().replace('/', '-')}"}
    return topics


def load_package(package):
    root = Path(package).resolve(strict=True)
    manifest_path = root / "kaynak-manifesti.json"
    if manifest_path.resolve(strict=True) != manifest_path:
        raise ValueError("Kaynak manifesti paket klasöründe bulunmalı.")
    raw_manifest = read_limited(manifest_path, 128 * 1024)
    manifest = json.loads(raw_manifest)
    documents = manifest["documents"]
    numbers = [doc["no"] for doc in documents]
    if len(numbers) != len(SOURCES) or set(numbers) != SOURCES.keys():
        raise ValueError("Beklenen beş mevzuat kaydı bulunamadı.")

    pdfs = {}
    origins = {}
    for doc in documents:
        number = doc["no"]
        for file in doc["local_files"]:
            if file["contains_annexes"] is False:
                # Ana metnin türü ve yerel PDF'in geldiği site ekranda gösterilir.
                basis = TEXT_BASIS_LABELS.get(file["text_basis"])
                host = urlsplit(file["source_url"]).hostname
                if basis is None or not host or number in origins:
                    raise ValueError("Mevzuat PDF’sinin metin türü veya kaynağı tanınmıyor.")
                origins[number] = {"basis": basis, "host": host,
                                   "is_copy": host != urlsplit(SOURCES[number]).hostname}
            key = "596-ekler" if number == "596" and file["contains_annexes"] is True else number
            filename = PUBLIC_FILES[key]
            if file["path"] != filename or key in pdfs:
                raise ValueError("Mevzuat paketindeki PDF kaydı geçersiz.")
            path = root / filename
            if path.resolve(strict=True) != path:
                raise ValueError("Mevzuat PDF’si paket klasöründe bulunmalı.")
            data = read_limited(path, 15 * 1024 * 1024)
            if (not data.startswith(b"%PDF-") or len(data) != file["size_bytes"]
                    or sha256(data).hexdigest() != file["sha256"]):
                raise ValueError("Mevzuat PDF’si kaynak kaydıyla uyuşmuyor.")
            pdfs[key] = data

    if pdfs.keys() != PUBLIC_FILES.keys() or origins.keys() != SOURCES.keys():
        raise ValueError("Beklenen PDF dosyalarının tamamı bulunamadı.")
    return documents, pdfs, origins, sha256(raw_manifest).hexdigest()


def is_local(request):
    if request.client is None:
        return False
    try:
        authority = urlsplit("//" + request.headers.get("host", ""))
        return (authority.hostname in ALLOWED_HOSTS and authority.username is None
                and ipaddress.ip_address(request.client.host).is_loopback)
    except ValueError:
        return False


def create_app(index, package):
    index = Path(index).resolve(strict=True)
    documents, pdfs, origins, manifest_hash = load_package(package)
    package_id = manifest_hash[:12]
    # Dizin ve sunulan PDF'ler aynı kaynak paketine bağlı olmalı.
    if search_index(index, "VUK 107/A", limit=1)["manifest_sha256"] != manifest_hash:
        raise ValueError("Arama dizini ile kaynak paketi uyuşmuyor.")
    topics = read_article_topics(index)
    topics_by_article = {(topic["law"], topic["key"]): topic for topic in topics.values()}
    topics_by_page = {}
    for topic in topics.values():
        topics_by_page.setdefault((topic["law"], topic["primary"]["page"]), []).append(topic)

    app = FastAPI(title="Vergi AI · Mevzuat Arama", docs_url=None, redoc_url=None, openapi_url=None)
    templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

    @app.middleware("http")
    async def restrict_local(request: Request, call_next):
        if not is_local(request):
            return PlainTextResponse("Bu ekran yalnızca bu bilgisayardan kullanılabilir.", status_code=403)
        response = await call_next(request)
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        if response.headers.get("content-type", "").startswith("text/html"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; "
                "base-uri 'none'; frame-ancestors 'none'"
            )
        return response

    @app.get("/")
    def home(request: Request, q: str = ""):
        query = q.strip()
        hits = []
        error = None
        status = 200
        if query:
            try:
                result = search_index(index, query, limit=RESULT_LIMIT)
                if result["manifest_sha256"] != manifest_hash:
                    raise OSError("The index no longer matches the source package")
                hits = result["hits"]
                for hit in hits:
                    law = hit["law_number"]
                    if result["mode"] == "article_heading":
                        matched_topic = topics_by_article.get((law, result["article"]))
                        if matched_topic:
                            hit["article_path"] = matched_topic["path"]
                            primary = matched_topic["primary"]
                            hit["excerpt"] = " ".join((primary["heading"], *primary["paragraphs"]))[:460]
                            # Alıntı ayıklanmış metinden geliyor; atlanan satır varsa sonuçta da söylenmeli.
                            hit["skipped_pages"] = primary["skipped_pages"]
                    else:
                        options = topics_by_page.get((law, hit["pdf_page"]), [])
                        if len(options) == 1:
                            hit["article_path"] = options[0]["path"]
                        else:
                            hit["article_options"] = options
            except ValueError:
                status = 400
                error = "Sorguyu kontrol edin. En fazla 300 karakter kullanın ve en az bir harf veya sayı girin."
            except (OSError, sqlite3.Error):
                status = 503
                error = "Mevzuat dizinine şu anda erişilemiyor."
        return templates.TemplateResponse(request=request, name="local_legislation_preview.html", status_code=status,
                                          context={"query": query[:300], "hits": hits, "error": error,
                                                   "examples": EXAMPLES, "documents": documents, "sources": SOURCES,
                                                   "origins": origins, "result_limit": RESULT_LIMIT})

    @app.get("/madde/{slug}")
    def article(request: Request, slug: str, sekme: str = "metin"):
        topic = topics.get(slug)
        if topic is None or sekme not in topic["tabs"]:
            raise HTTPException(status_code=404, detail="Madde içeriği bulunamadı.")
        return templates.TemplateResponse(request=request, name="local_legislation_preview.html",
                                          context={"topic": topic, "article_section": sekme,
                                                   "teblig_article_path": topics.get("596-9", {}).get("path"),
                                                   "teblig_source": SOURCES["596"], "origins": origins,
                                                   "package_id": package_id})

    @app.get("/pdf/{key}")
    def pdf(key: str):
        if key not in pdfs:
            raise HTTPException(status_code=404, detail="Mevzuat PDF’si bulunamadı.")
        return Response(pdfs[key], media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="{PUBLIC_FILES[key]}"'})

    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--port", type=int, default=8769)
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Port 1024 ile 65535 arasında olmalı.")
    try:
        app = create_app(args.index, args.package)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(2, f"Mevzuat ekranı başlatılamadı: {error}\n")
    uvicorn.run(app, host="127.0.0.1", port=args.port, proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()

# ============================================================
# DEMO P2 - ui/services/demo_p2_report.py İZOLE TESTİ
#
#   - P2 bölümleri: "Hukuki mesele adayları" ve "Kanun atıfları"; ikisi de "Sistem çıkardı"
#   - adayın bağlandığı P1 bulgusu KENDİ hazırlayan etiketini korur; P1 bulgu bloğuna yalnız
#     etiketsiz bir gezinme satırı eklenir
#   - kayıt durumu YALNIZ sabit ifadelerle; yazılım hukuki sonuç cümlesi üretmez
#   - her atıf KENDİ fiziksel sayfasının metninde, KENDİ aralığında vurgulanır
#   - sessiz düşme yok: ayrıştırılamayan dayanak bulgusu ve bulgusuz atıf ayrı gösterilir
#   - statik, dış kaynaksız, betiksiz HTML; tüm metin kaçışlı; belirlenimci
# ============================================================

import copy
import dataclasses
import html as _html
import re
import shutil
import sys
import tempfile
from pathlib import Path

UI_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = UI_DIR.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

passed = 0
failed = 0
skipped = 0


def check(label, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"PASS {label}")
    else:
        failed += 1
        print(f"FAIL {label} {detail}")


def summarize_and_exit():
    print(f"--- test_demo_p2_report_isolated: {passed} passed, {failed} failed, {skipped} skipped ---")
    sys.exit(1 if failed else 0)


from ui.services import demo_p1_facts as F  # noqa: E402
from ui.services import demo_p1_intake as I  # noqa: E402
from ui.services import demo_p1_report as P  # noqa: E402
from ui.services import demo_p1_spec as S  # noqa: E402
from ui.services import demo_p2_legal as L  # noqa: E402
from ui.services import demo_p2_report as R  # noqa: E402

import issue_spotting_policy  # noqa: E402  (src/; Row 9 - yalnız içe aktarma)

CIT_2577 = "2577 sayılı İdari Yargılama Usulü Kanunu m.7/1"
YEAR_LINE = "2025 yılında tebliğ edilen ihbarnameye karşı İYUK m.7/1 uyarınca dava açılır."
G3_TEXT = "Atıftan önce bir sayı veya ifade var. Yazılım bunun atıfla ilişkisini güvenle ayırt edemedi."
NASTY_TITLE = 'İhbarname <script>alert(1)</script> & "q"'
TEXTS = {
    "ihbarname.pdf": (
        "SAYFA-BIR\n<i>önce</i> & işaret.\nDava yolu: " + CIT_2577 + " hükmüne bakınız.\n"
        "Ayrıca İYUK m.7 uyarınca işlem yapılmıştır.\n"
        "Benzer: 7777 sayılı Çift Kayıtlı Kanun m.3.\n<img src=x onerror=alert(1)>\n"
        "Dipnot: ilgili mevzuat hükümleri (bkz. Tebliğ B-12).\n"
        "Çelişki: 6183 sayılı İYUK m.7/1 uyarınca.\n" + YEAR_LINE + "\f"
        "SAYFA-IKI\nDayanak: 213 sayılı Vergi Usul Kanunu m.341 ve 3065 sayılı Katma Değer Vergisi Kanunu\nm.29.\n"
        "Tekrar: " + CIT_2577 + " hükmü; yine " + CIT_2577 + ".\f"),
    "tebligat.pdf": "Tebliğ tarihi: 10.02.2026\f",
    "vir.pdf": "Rapor Tarihi: 20.01.2026\fBu sayfada atıf yok.\f",
}
REF = lambda *values: [{"value_type": "reference", "label": "Atıf", "value": v} for v in values]  # noqa: E731


def finding(fact_id, doc, page, excerpt, kind, statement, origin="ornek", values=None):
    item = {"fact_id": fact_id, "doc_id": doc, "page": page, "excerpt": excerpt, "fact_kind": kind,
            "statement": statement, "origin": origin}
    if values:
        item["degerler"] = values
    return item


SPEC_RAW = {
    "schema_version": 1, "demo_id": "demo_001",
    "belgeler": [
        {"doc_id": "ihbarname_001", "file_name": "ihbarname.pdf", "document_type": "vergi_ceza_ihbarnamesi",
         "title": NASTY_TITLE, "declared_page_count": 2},
        {"doc_id": "tebligat_001", "file_name": "tebligat.pdf", "document_type": "teblig_mazbatasi",
         "title": "Tebliğ mazbatası (sentetik)", "declared_page_count": 1},
        {"doc_id": "ek_001", "file_name": "vir.pdf", "document_type": "vergi_inceleme_raporu",
         "title": "Vergi inceleme raporu (Ek-1, sentetik)", "declared_page_count": 2},
    ],
    "bulgular": [
        finding("f_dayanak", "ihbarname_001", 2,
                "213 sayılı Vergi Usul Kanunu m.341 ve 3065 sayılı Katma Değer Vergisi Kanunu m.29.",
                "legal_reference", "Dayanak atfı <b>örnek</b> & ifade", values=REF("m.341", "m.29")),
        finding("f_avukat", "ihbarname_001", 1, "Ayrıca İYUK m.7 uyarınca işlem yapılmıştır.", "legal_reference",
                "Avukatın girdiği dayanak", origin="avukat", values=REF("m.7")),
        finding("f_dipnot", "ihbarname_001", 1, "ilgili mevzuat hükümleri (bkz. Tebliğ B-12)", "legal_reference",
                "Tanınmayan biçimde dayanak", values=REF("B-12")),
        finding("f_tarih", "tebligat_001", 1, "Tebliğ tarihi: 10.02.2026", "date_fact", "Tebliğ tarihi",
                values=[{"value_type": "date", "label": "Tarih", "value": "2026-02-10"}]),
    ],
    "eksik_atiflar": [],
}

TMP = Path(tempfile.mkdtemp(prefix="vergi_p2_report_"))


def build_case(root_name, spec_raw=SPEC_RAW, texts=TEXTS):
    root = TMP / root_name
    (root / "belgeler").mkdir(parents=True)
    for name in texts:
        (root / "belgeler" / name).write_bytes(b"%PDF-1.4\n% sentetik " + name.encode() + b"\n")
    spec = S.validate_spec(copy.deepcopy(spec_raw))
    docs = I.analyze_documents(root, spec, extractor=lambda p: texts[Path(p).name])
    findings, refs = F.evaluate(spec, docs)
    case_dir = I.write_case(root, spec, docs)
    F.write_facts(case_dir, spec, findings, refs)
    F.write_result_record(case_dir, F.build_result_record(spec, docs, findings, refs, resolver_info={}))
    return root, case_dir


FOUND_RESULT = {
    "finding_status": "provision_resolved_version_unknown",
    "resolved_provision_ids": ["kanun_2577_m7_f1"],
    "selected_provision": {"provision_id": "kanun_2577_m7_f1", "document_id": "kanun_2577",
                           "verification_state": "verified", "locator": {"madde": "7", "fikra": "1", "bent": None}},
}
NOT_FOUND = {"finding_status": "not_found", "resolved_provision_ids": [], "selected_provision": None}
DOCUMENTS = {
    "kanun_2577": {"document_id": "kanun_2577", "kanun_no": "2577", "title": "İdari Yargılama Usulü Kanunu",
                   "short_title": "2577 sayılı İYUK <test>"},
    "kanun_7777_a": {"document_id": "kanun_7777_a", "kanun_no": "7777", "short_title": "7777 (a)"},
    "kanun_7777_b": {"document_id": "kanun_7777_b", "kanun_no": "7777", "short_title": "7777 (b)"},
}


def make_engine():
    def resolve(document_id, madde, fikra, bent):
        if (document_id, madde, fikra, bent) == ("kanun_2577", "7", "1", None):
            return copy.deepcopy(FOUND_RESULT)
        return dict(NOT_FOUND)

    return L.LegalEngine(
        resolve=resolve, documents_index=dict(DOCUMENTS),
        prefix_table={"IYUK": "kanun_2577", "VUK": "kanun_213", "KDVK": "kanun_3065"},
        issue_rule=issue_spotting_policy.apply_rule_legal_reference_fact,
        finalize=issue_spotting_policy.finalize_candidates,
        versions={"issue_policy": "1", "research_policy": "1"},
        digest=lambda: {"provisions_sha256": "a" * 64, "documents_sha256": "b" * 64},
    )


def section(html_text, section_id):
    start = html_text.index(f'id="{section_id}"')
    start = html_text.rfind("<section", 0, start)
    end = html_text.index("</section>", start) + len("</section>")
    return html_text[start:end]


def preparer(block):
    return re.search(r'<dt>Hazırlayan</dt><dd class="hazirlayan">([^<]*)</dd>', block).group(1)


def visible_text(html_text):
    """<pre> (sayfa metni) ve <q> (alıntı) DIŞINDA kalan görünür metin."""
    stripped = re.sub(r"<pre>.*?</pre>|<q>.*?</q>", " ", html_text, flags=re.S)
    return re.sub(r"<[^>]+>", " ", stripped)


try:
    root, case_dir = build_case("kok ş p2")
    data = P.load_report_data(case_dir)
    analysis = L.analyze(case_dir, data, make_engine())
    ext = R.build_extension(data, analysis)
    page = P.render_html(data, ext)
    plain = P.render_html(data)
    K = {c.cit_id: c for c in analysis.citations}
    IDS = [c.cit_id for c in analysis.citations]
    check("fixture sanity: 9 citations and 3 candidates",
          IDS == ["k_ihbarname_001_s1_1", "k_ihbarname_001_s1_2", "k_ihbarname_001_s1_3", "k_ihbarname_001_s1_4",
                  "k_ihbarname_001_s1_5", "k_ihbarname_001_s2_1", "k_ihbarname_001_s2_2", "k_ihbarname_001_s2_3",
                  "k_ihbarname_001_s2_4"] and len(analysis.issues) == 3, str(IDS))
    check("fixture sanity: statuses are found / no provision / 3 x BELIRSIZ / 2 x no law / 2 x found",
          [K[c].status for c in IDS] == [L.STATUS_FOUND, L.STATUS_NO_PROVISION] + [L.STATUS_AMBIGUOUS] * 3
          + [L.STATUS_NO_LAW] * 2 + [L.STATUS_FOUND] * 2, str([(K[c].status, K[c].reasons) for c in IDS]))

    # ================= yapı / güvenlik
    check("the page is a complete static HTML document with the DEMO — SENTETİK banner",
          page.startswith("<!DOCTYPE html>") and page.rstrip().endswith("</html>") and "DEMO — SENTETİK" in page)
    check("no script, no external resource: no <script, <link, <img, <iframe, <object, @import, url(, http(s)://",
          not re.search(r"<script|<link|<img\b|<iframe|<object|<embed|@import|url\(|https?://", page, re.I))
    real_tags = re.findall(r"<[a-zA-Z][^>]*>", page)
    check("no real tag carries an event-handler attribute", bool(real_tags) and not [t for t in real_tags if re.search(r"\son\w+\s*=", t, re.I)])
    hrefs = re.findall(r'href="([^"]*)"', page)
    check("every link is an in-page anchor (#bulgu- #atif- #mesele- #kanun- #bolum-) or a file:/// PDF link",
          bool(hrefs) and all(h.startswith(("#bulgu-", "#atif-", "#mesele-", "#kanun-", "#bolum-", "file:///")) for h in hrefs), str(hrefs[:5]))
    anchors = set(re.findall(r'id="([^"]+)"', page))
    check("every in-page link points at an id that exists in the page",
          all(h[1:] in anchors for h in hrefs if h.startswith("#")), str([h for h in hrefs if h.startswith("#") and h[1:] not in anchors]))
    check("P2-13: rendering is deterministic (same data -> same bytes)",
          page == P.render_html(data, R.build_extension(data, L.analyze(case_dir, data, make_engine()))))
    check("both new sections and the audit table exist, AFTER the P1 sections",
          page.index("<h2>Sunulan dosyalarda bulunan atıflar</h2>") < page.index('<h2 id="bolum-meseleler">Hukuki mesele adayları</h2>')
          < page.index('<h2 id="bolum-kanun">Kanun atıfları (dayanak denetimi)</h2>') < page.index('<h2 id="bolum-denetim">Denetim bilgisi</h2>'))

    # ================= kaçış
    check("the nasty document title, page text and statement are escaped inside the new sections too",
          "<script" not in page and "<img" not in page and "<b>" not in page
          and "&lt;b&gt;örnek&lt;/b&gt; &amp; ifade" in section(page, "mesele-issue_001")
          and "&lt;script&gt;alert(1)&lt;/script&gt;" in section(page, "kanun-k_ihbarname_001_s1_1"))
    check("a law title coming from the register is escaped", "2577 sayılı İYUK &lt;test&gt;" in section(page, "kanun-k_ihbarname_001_s1_1"))
    first_block = section(page, "kanun-k_ihbarname_001_s1_1")
    check("L-6: page text BEFORE the highlight is escaped, and page text AFTER it too (both sides of <mark>)",
          "<i>" not in page and "&lt;i&gt;önce&lt;/i&gt; &amp; işaret" in first_block.split("<mark>")[0].split("<pre>")[1]
          and "&lt;img src=x onerror=alert(1)&gt;" in first_block.split("</mark>")[1])
    forms_part = page.split("<strong>Tanınan yazım biçimleri</strong>")[1].split("</div>")[0]
    form_values = {"abbreviations": "İYUK, KDVK, VUK", "suffixes": ", ".join("'" + s for s in L.CASE_SUFFIXES),
                   "words": ", ".join(L.ALLOWED_NEXT_WORDS)}
    check("the explanation is printed in its five groups, in order, each with its own heading",
          [h for h, _ in L.RECOGNIZED_FORMS] == [
              "“Kayıtta bulundu” ne demektir", "“Kayıtta bulundu” için gerekenler",
              "“Belirsiz — insan incelemesi gerekir” gösterilenler", "Raporda hiç görünmeyenler",
              "Yazılımın ayırt edemediği durumlar"]
          and re.findall(r"<p><strong>(.*?)</strong></p>", forms_part) == [_html.escape(h, quote=True) for h, _ in L.RECOGNIZED_FORMS])
    check("EVERY sentence of the explanation is printed exactly (escaped), 15 sentences, none left out",
          re.findall(r"<li>(.*?)</li>", forms_part, flags=re.S)
          == [_html.escape(s.format(**form_values), quote=True) for _, sentences in L.RECOGNIZED_FORMS for s in sentences]
          and sum(len(sentences) for _, sentences in L.RECOGNIZED_FORMS) == 15)
    check("the explanation prints the two closed lists in full: all 31 approved words and all 32 case suffixes",
          all(re.search(r"(?<![\w'])" + re.escape(word) + r"(?![\w'])", _html.unescape(forms_part)) for word in L.ALLOWED_NEXT_WORDS)
          and all("'" + suffix + "," in _html.unescape(forms_part) or "'" + suffix + ")" in _html.unescape(forms_part)
                  for suffix in L.CASE_SUFFIXES))
    check("the explanation says what 'Kayıtta bulundu' means (a match with the software's source register, nothing more)",
          "yazılımın kaynak kaydındaki tek bir hükümle birebir eşleştiği anlamına gelir" in forms_part
          and "Başka bir anlam taşımaz" in forms_part)
    check("the explanation states the exact-unit rule, the approved-ending rule, the before-the-citation rule and the limits",
          "yazılım üst fıkrayı onun yerine göstermez" in forms_part and "Atfın hemen ardından yalnız şunlar gelebilir" in forms_part
          and "çıplak bir sayı (tarihin ya da tutarın parçası olmayan)" in forms_part
          and "ardından boş satır gelmiyorsa sonraki satır aynı cümleden sayılır" in forms_part
          and "Atfın cümlesinde (atıftan önce ya da sonra) “fıkra”, “bent”, “paragraf”, “cümle” sözcüğü varsa" in forms_part
          and "(“(b) uyarınca”, “(b)&#x27;ye göre”, “(1-b) uyarınca”)" in forms_part
          and "“Kanun” / “Yasa” / “Anayasa” sözcüğü" in forms_part and "en az iki harfli bir sözcük" in forms_part
          and "noktalı “İ” ile noktasız “I” ayrı harflerdir" in forms_part
          and "Sonraki bağımsız cümlede yalnız “(1)” gibi bir işaret" in forms_part
          and "yazılımın gözünden kaçabilir" in forms_part)
    limit_parts = forms_part.split("Yazılımın ayırt edemediği durumlar")
    limits = _html.unescape(limit_parts[1]) if len(limit_parts) == 2 else ""  # başlık yoksa adlı FAIL (çökme değil)
    check("the explanation prints EVERY limit the scope package requires (and the ones this round left open)",
          all(phrase in limits for phrase in (
              "“m.7/1 uyarınca ilgili b alt ayrımı”", "“m.7/1 uyarınca fkra 2”", "“m.7/1'a göre”", "iki cümle sonra",
              "sonraki sayfada süren bir yazım", "bir–iki haneli ya da yazıyla yazılmış kanun numaraları", "“No.2577”",
              "“GVK yanında İYUK m.7/1”", "“GVK: İYUK m.7/1”", "“Gvk ve İYUK m.7/1”", "“Gelir Vergisi ve İYUK m.7/1”",
              "satır sonunda tiresiz bölünmüş", "cümle sonu işaretiyle ya da boş satırla ayrılmış sıralamalar")),
          limits)
    check("the retired sentences of the old explanation are gone (they were false for some inputs)",
          "yazılım cümleyi sürüyor sayar" not in page and "yalnız ilki tanınır" not in page and "atıf tanınmaz" not in page)

    # ================= etiketler
    check("P2-4: every candidate block and every citation block carries 'Hazırlayan: Sistem çıkardı'",
          all(preparer(section(page, f"mesele-{i.issue_id}")) == "Sistem çıkardı" for i in analysis.issues)
          and all(preparer(section(page, f"kanun-{c}")) == "Sistem çıkardı" for c in IDS))
    check("P2-4: the P1 finding blocks KEEP their own preparer (ornek -> 'Önceden hazırlanmış örnek', avukat -> 'Avukat girdisi')",
          preparer(section(page, "bulgu-f_dayanak")) == "Önceden hazırlanmış örnek"
          and preparer(section(page, "bulgu-f_dipnot")) == "Önceden hazırlanmış örnek"
          and preparer(section(page, "bulgu-f_avukat")) == "Avukat girdisi")
    check("P2-4: the words 'Sistem çıkardı' never appear inside a P1 finding block (the added row is label-free navigation)",
          all("Sistem çıkardı" not in section(page, f"bulgu-{f}") for f in ("f_dayanak", "f_avukat", "f_dipnot", "f_tarih")))
    issue1 = section(page, "mesele-issue_001")
    issue2 = section(page, "mesele-issue_002")
    check("P2-4: inside the candidate block the source finding is shown WITH ITS OWN preparer (example vs lawyer)",
          '<a href="#bulgu-f_dayanak">' in issue1 and 'class="kaynak-hazirlayan">Önceden hazırlanmış örnek<' in issue1
          and '<a href="#bulgu-f_avukat">' in issue2 and 'class="kaynak-hazirlayan">Avukat girdisi<' in issue2)
    check("inside a citation block the linked prepared finding is shown with its own preparer",
          'class="kaynak-hazirlayan">Önceden hazırlanmış örnek<' in section(page, "kanun-k_ihbarname_001_s2_1")
          and 'class="kaynak-hazirlayan">Avukat girdisi<' in section(page, "kanun-k_ihbarname_001_s1_2"))
    for fact_id in ("f_dayanak", "f_avukat", "f_dipnot", "f_tarih"):
        with_ext, without = section(page, f"bulgu-{fact_id}"), section(plain, f"bulgu-{fact_id}")
        row = ext.finding_rows.get(fact_id, "")
        check(f"P2-12: the P1 block of {fact_id} is byte-identical to the P1 rendering except for the one added navigation row",
              with_ext.replace(row, "", 1) == without and (bool(row) == (fact_id != "f_tarih")))
    check("the added navigation row links the finding to its candidate and its citations",
          '<a href="#mesele-issue_001">Hukuki mesele adayı 1</a>' in section(page, "bulgu-f_dayanak")
          and '<a href="#kanun-k_ihbarname_001_s2_1">' in section(page, "bulgu-f_dayanak")
          and '<a href="#kanun-k_ihbarname_001_s2_2">' in section(page, "bulgu-f_dayanak"))

    # ================= mesele adayları
    check("P2-5: a candidate shows the state 'aday', the Row 9 rule id and the rule's own title and text",
          "aday — insan incelemesi gerekir (hukuki sonuç değildir)" in issue1
          and f"<dd>{issue_spotting_policy.RULE_LEGAL_REFERENCE_FACT}</dd>" in issue1
          and "Belgede atıf yapılan hukuki dayanağın uygulanabilirliği değerlendirilmelidir" in issue1
          and "tek başına göstermez" in issue1)
    check("a candidate lists the citations of its own finding with their register state",
          '<a href="#kanun-k_ihbarname_001_s2_1">213 sayılı Vergi Usul Kanunu m.341</a>' in issue1
          and issue1.count("Bu kanun yazılımın kaynak kaydında yok") == 2
          and "Kanun kayıtlı; bu madde/fıkra için kayıt yok" in issue2)
    issue3 = section(page, "mesele-issue_003")
    check("P2-6: the candidate whose finding has no recognizable citation says so (not dropped, no empty list)",
          "Bu alıntıda tanınan biçimde bir kanun atfı bulunamadı." in issue3 and "<ul>" not in issue3)
    unparsed_part = page.split("<h3>Tanınan biçimde atıf bulunamayan dayanak bulguları</h3>")[1].split("<h2")[0]
    check("P2-6: that finding is ALSO listed under its own heading, with a link and its preparer",
          '<a href="#bulgu-f_dipnot">' in unparsed_part and "Önceden hazırlanmış örnek" in unparsed_part and "<p>Yok.</p>" not in unparsed_part)
    check("the section note says a candidate is not a legal conclusion and not a canonical record",
          "hukuki sonuç değildir" in page and "onaylanmış (canonical) bir kayıt değildir" in page)

    # ================= kanun atıfları: durum metinleri
    found = section(page, "kanun-k_ihbarname_001_s1_1")
    check("P2-3: a registered provision shows 'Kayıtta bulundu', the provision id, the record's locator and record state",
          '<dd class="durum">Kayıtta bulundu</dd>' in found and "kanun_2577_m7_f1" in found
          and "madde 7 · fıkra 1 · bent —" in found and "Kaynak kaydının doğrulama durumu: doğrulanmış" in found)
    check("P2-3: 'Kayıtta bulundu' always comes with the fixed disclaimer (not in force / not applicable is NOT claimed)",
          R.FOUND_DISCLAIMER in found and "sürüm ve yürürlük bu raporda değerlendirilmedi" in found)
    check("'Kayıtta bulundu' says in its own block that it is a match with the software's source register",
          R.FOUND_MEANING == "“Kayıtta bulundu”: atıfta yazılan kanun, madde, fıkra ve bent, yazılımın kaynak kaydındaki bu "
                             "hükümle eşleşti."
          and f'<dd class="uyari-not">{R.FOUND_MEANING} {R.FOUND_DISCLAIMER}</dd>' in found
          and all((R.FOUND_MEANING in section(page, f"kanun-{c}")) == (K[c].status == L.STATUS_FOUND) for c in IDS))
    check("the section note says the same: 'Kayıtta bulundu' = the cited unit matches a provision of the source register",
          "“Kayıtta bulundu”, atıfta yazılan kanun, madde, fıkra ve bendin yazılımın kaynak kaydındaki bir hükümle eşleştiği "
          "anlamına gelir" in page and "gerekçesiyle gösterir" in page)
    no_fikra = section(page, "kanun-k_ihbarname_001_s1_2")
    check("P2-7: 'İYUK m.7' shows 'Kanun kayıtlı; bu madde/fıkra için kayıt yok' plus the no-paragraph note; the law is named",
          '<dd class="durum">Kanun kayıtlı; bu madde/fıkra için kayıt yok</dd>' in no_fikra and R.NO_FIKRA_NOTE in no_fikra
          and "kısaltma IYUK (kayıtta: 2577 sayılı İYUK &lt;test&gt;)" in no_fikra and "fıkra —" in no_fikra)
    check("the paragraph note is the approved sentence about what the SOFTWARE read (it claims nothing about the document)",
          R.NO_FIKRA_NOTE == "Yazılım bu atıfta fıkra tanımadı. Yazılım fıkra seçmez."
          and '<dd class="uyari-not">Yazılım bu atıfta fıkra tanımadı. Yazılım fıkra seçmez.</dd>' in no_fikra
          and "Atıfta fıkra belirtilmemiş" not in page)
    with_fikra = dataclasses.replace(analysis, citations=tuple(
        dataclasses.replace(c, fikra="2", text="İYUK m.7/2") if c.cit_id == "k_ihbarname_001_s1_2" else c for c in analysis.citations))
    fikra_block = section(P.render_html(data, R.build_extension(data, with_fikra)), "kanun-k_ihbarname_001_s1_2")
    check("L-b: when a paragraph WAS read ('m.7/2', no such record) the state is shown WITHOUT the paragraph note",
          '<dd class="durum">Kanun kayıtlı; bu madde/fıkra için kayıt yok</dd>' in fikra_block and R.NO_FIKRA_NOTE not in fikra_block
          and "madde 7 · fıkra 2 · bent —" in fikra_block)
    ambiguous = section(page, "kanun-k_ihbarname_001_s1_3")
    check("an ambiguous law number shows 'Belirsiz — insan incelemesi gerekir' and no provision id",
          '<dd class="durum">Belirsiz — insan incelemesi gerekir</dd>' in ambiguous and "Kayıttaki hüküm" not in ambiguous)
    check("a BELIRSIZ citation carries neither the paragraph note nor the 'found' disclaimer",
          R.NO_FIKRA_NOTE not in ambiguous and R.FOUND_DISCLAIMER not in ambiguous)

    # ================= "Belirsiz": gerekçe satırı (sabit cümleler)
    def reason_lines(block):
        part = re.search(r'<dt>Gerekçe</dt><dd class="gerekce"><ul>(.*?)</ul></dd>', block, flags=re.S)
        return None if part is None else [_html.unescape(x) for x in re.findall(r"<li>(.*?)</li>", part.group(1))]

    year_block = section(page, "kanun-k_ihbarname_001_s1_5")
    check("owner's example ('2025 yılında … İYUK m.7/1'): the block shows the state 'Belirsiz — insan incelemesi gerekir'",
          K["k_ihbarname_001_s1_5"].text == "İYUK m.7/1" and K["k_ihbarname_001_s1_5"].status == L.STATUS_AMBIGUOUS
          and '<dd class="durum">Belirsiz — insan incelemesi gerekir</dd>' in year_block)
    check("owner's example: the reason shown to the reader is EXACTLY the approved G3 sentence, and it is the only reason",
          reason_lines(year_block) == [G3_TEXT] and R.REASON_TEXT[L.REASON_OTHER_LAW_BEFORE] == G3_TEXT
          and f"<li>{G3_TEXT}</li>" in year_block)
    check("owner's example: no provision is shown, the register line is absent, and the highlight is the citation in that sentence",
          "Kayıttaki hüküm" not in year_block and "kanun_2577_m7_f1" not in year_block
          and "karşı <mark>İYUK m.7/1</mark> uyarınca dava açılır." in year_block)
    conflict_block = section(page, "kanun-k_ihbarname_001_s1_4")
    check("number/abbreviation conflict: the highlight covers the NUMBER too, the reason is the G2 sentence, no law title is shown",
          "<mark>6183 sayılı İYUK m.7/1</mark>" in conflict_block
          and reason_lines(conflict_block) == ["Belgede yazılan kanun numarası ile kısaltma aynı kanunu göstermiyor."]
          and "Kanun: 6183 sayılı · kısaltma IYUK · madde 7 · fıkra 1 · bent —" in conflict_block and "(kayıtta:" not in conflict_block)
    check("several reasons are listed together, in the fixed order (unexpected character, then register ambiguity)",
          reason_lines(ambiguous) == [R.REASON_TEXT[L.REASON_UNEXPECTED_CHARACTER], R.REASON_TEXT[L.REASON_REGISTER_AMBIGUOUS]])
    check("the reason sentences are a closed set: one fixed sentence per code, nine codes, all different",
          tuple(R.REASON_TEXT) == L.REASON_ORDER and len(set(R.REASON_TEXT.values())) == 9
          and all(isinstance(t, str) and t.endswith(".") for t in R.REASON_TEXT.values()))
    all_reason_lines = [line for c in IDS for line in (reason_lines(section(page, f"kanun-{c}")) or [])]
    check("every reason line printed anywhere in the report is one of the nine fixed sentences",
          len(all_reason_lines) == 4 and set(all_reason_lines) <= set(R.REASON_TEXT.values()), str(all_reason_lines))
    check("a 'Gerekçe' row, the fixed 'Belirsiz does not mean wrong' note and the label 'Yazılımın okuyabildiği kısım' appear in "
          "EVERY BELIRSIZ block and in NO other block",
          all((reason_lines(section(page, f"kanun-{c}")) is not None) == (K[c].status == L.STATUS_AMBIGUOUS)
              and (R.AMBIGUOUS_NOTE in section(page, f"kanun-{c}")) == (K[c].status == L.STATUS_AMBIGUOUS)
              and ("<dt>Yazılımın okuyabildiği kısım</dt>" in section(page, f"kanun-{c}")) == (K[c].status == L.STATUS_AMBIGUOUS)
              and ("<dt>Atıftan ayrıştırılan</dt>" in section(page, f"kanun-{c}")) == (K[c].status != L.STATUS_AMBIGUOUS)
              for c in IDS)
          and R.AMBIGUOUS_NOTE == "Belirsiz, atfın yanlış olduğu anlamına gelmez; yazılımın atfı güvenle okuyamadığını gösterir.")
    for code, sentence in (
        (L.REASON_NAME_MISMATCH, "Belgede yazılan kanun adı, bu numaranın kayıttaki adıyla aynı değil."),
        (L.REASON_UNREAD_ENDING, "Atfın hemen ardından yazılımın okumadığı bir yazım geliyor; bu bir fıkra, bent veya başka bir madde olabilir."),
        (L.REASON_SUBUNIT_NEARBY, "Atfın cümlesinde veya hemen sonraki cümlede fıkra ya da bent anlatımı olabilecek bir sözcük ya da "
                                  "işaret var; yazılım bunu okumadı."),
        (L.REASON_SPECIAL_ARTICLE, "Yazılım mükerrer, geçici ve ek madde yazımını okumaz."),
        (L.REASON_UNEXPECTED_CHARACTER, "Atfın çevresinde yazılımın beklemediği bir karakter var."),
        (L.REASON_NAME_CONNECTOR, "Kanun adında bağlaç var ve numara kayıtta yok; yazılım tek kanun mu iki kanun mu olduğunu ayırt etmedi."),
        (L.REASON_REGISTER_AMBIGUOUS, "Kayıt bu atıf için tek bir hüküm göstermedi."),
    ):
        one_reason = dataclasses.replace(analysis, citations=tuple(
            dataclasses.replace(c, reasons=(code,)) if c.cit_id == "k_ihbarname_001_s1_5" else c for c in analysis.citations))
        check(f"reason {code}: the block prints exactly the approved sentence",
              R.REASON_TEXT[code] == sentence
              and reason_lines(section(P.render_html(data, R.build_extension(data, one_reason)), "kanun-k_ihbarname_001_s1_5")) == [sentence])
    unknown_reason = dataclasses.replace(analysis, citations=tuple(
        dataclasses.replace(c, reasons=("G0",)) if c.cit_id == "k_ihbarname_001_s1_5" else c for c in analysis.citations))
    try:
        R.build_extension(data, unknown_reason)
        unknown_outcome = "rendered"
    except KeyError:
        unknown_outcome = "refused"
    check("a reason code outside the closed set is never rendered (no free text can reach the 'Gerekçe' row)", unknown_outcome == "refused")
    no_law = section(page, "kanun-k_ihbarname_001_s2_1")
    check("an unregistered law shows 'Bu kanun yazılımın kaynak kaydında yok' and neither the disclaimer nor the paragraph note",
          '<dd class="durum">Bu kanun yazılımın kaynak kaydında yok</dd>' in no_law and R.FOUND_DISCLAIMER not in no_law
          and R.NO_FIKRA_NOTE not in no_law and "Kanun: 213 sayılı · madde 341" in no_law)
    shown = set(re.findall(r'<dd class="durum">([^<]*)</dd>', page)) | set(re.findall(r'<span class="durum">([^<]*)</span>', page))
    check("P2-3: every register state shown is one of the four FIXED sentences", shown <= set(R.STATUS_TEXT.values()) and len(shown) == 4, str(shown))
    outside = visible_text(page)
    for phrase in ("yürürlüktedir", "uygulanır", "uygulanmalıdır", "geçerlidir", "süre geçmiştir", "dava açılabilir", "hak düşürücü",
                   "zamanaşımı", "kesinleşmiştir", "iptal edilmelidir", "hukuka aykırıdır", "hukuka uygundur", "haklıdır", "kazanır"):
        check(f"P2-3: outside the quoted page text the report never states {phrase!r}", phrase not in outside)
    check("the top note keeps the P1 sentence and adds what a candidate and 'Kayıtta bulundu' mean",
          "Hukuki sonuç, görüş veya karar içermez" in page
          and "“Kayıtta bulundu” yalnız atfın yazılımın kaynak kaydındaki bir hükümle eşleştiğini gösterir." in page)
    check("the recognized writing forms are listed, with the abbreviation list (İ shown) and the closing sentence",
          "Tanınan yazım biçimleri" in page and "İYUK, KDVK, VUK" in page and f"<p>{R.FORMS_TAIL}</p>" in page)

    # ================= vurgu / sayfa / bağlantı
    for cit_id in IDS:
        block = section(page, f"kanun-{cit_id}")
        text = data.pages_by_doc[K[cit_id].doc_id][K[cit_id].page - 1]
        marked = re.findall(r"<mark>(.*?)</mark>", block, flags=re.S)
        check(f"P2-1: {cit_id}: exactly ONE highlight, wrapping exactly the citation's own span of its own page",
              len(marked) == 1 and _html.unescape(marked[0]) == text[K[cit_id].start:K[cit_id].end])
    wrapped = section(page, "kanun-k_ihbarname_001_s2_2")
    check("P2-1: the line-wrapped citation is highlighted across the line break and titled with the collapsed text",
          "<mark>3065 sayılı Katma Değer Vergisi Kanunu\nm.29</mark>" in wrapped
          and "<h3>Kanun atfı: 3065 sayılı Katma Değer Vergisi Kanunu m.29</h3>" in wrapped)
    p1_block, p2_block = section(page, "kanun-k_ihbarname_001_s1_1"), section(page, "kanun-k_ihbarname_001_s2_3")
    check("P2-2: the same citation on two pages: each block links to and shows ITS OWN page (page 1 vs page 2)",
          '#page=1">' in p1_block and '#page=2"' not in p1_block and "SAYFA-BIR" in p1_block and "SAYFA-IKI" not in p1_block
          and '#page=2">' in p2_block and '#page=1"' not in p2_block and "SAYFA-IKI" in p2_block and "SAYFA-BIR" not in p2_block)
    second = section(page, "kanun-k_ihbarname_001_s2_4")
    check("the SECOND occurrence on the same page is highlighted at the second place (the first stays unmarked before it)",
          CIT_2577 in second.split("<mark>")[0].split("<pre>")[1] and CIT_2577 not in second.split("</mark>")[1].split("</pre>")[0]
          and CIT_2577 not in p2_block.split("<mark>")[0].split("<pre>")[1])
    check("P2-1: every citation block shows document title, file name, physical page 'N / total' and a file:/// link",
          all("<dt>Belge</dt>" in section(page, f"kanun-{c}") and "ihbarname.pdf" in section(page, f"kanun-{c}")
              and f"<dt>Fiziksel sayfa</dt><dd>{K[c].page} / 2</dd>" in section(page, f"kanun-{c}")
              and 'href="file:///' in section(page, f"kanun-{c}") for c in IDS))
    check("P2-6: a citation with no prepared finding says so; a citation with one links to it",
          "Bu atıf için önceden hazırlanmış bulgu yok." in p2_block and '<a href="#bulgu-f_dayanak">' in no_law)
    table = page.split('<h2 id="bolum-kanun">')[1].split("</table>")[0]
    check("the citation table has one row per citation with preparer, state and var/yok",
          table.count("<tr><td>") == 9 and table.count("<td>Sistem çıkardı</td>") == 9 and table.count("<td>var</td>") == 3 and table.count("<td>yok</td>") == 6
          and table.count("<td>Belirsiz — insan incelemesi gerekir</td>") == 3 and table.count("<td>Kayıtta bulundu</td>") == 3
          and [c for c in IDS if K[c].linked_fact_ids] == ["k_ihbarname_001_s1_2", "k_ihbarname_001_s2_1", "k_ihbarname_001_s2_2"])

    # ================= özet / gezinme / denetim bilgisi
    check("the summary line keeps the P1 counts and adds the P2 counts (3 candidates; 9 citations; 3 found; 3 BELIRSIZ)",
          "Belge: 3 · Eşleşen bulgu: 4 · Alıntısı eşleşmeyen: 0 · Atıf kaydı: 0 · Hukuki mesele adayı: 3 · "
          "Kanun atfı: 9 (kayıtta bulunan: 3 · belirsiz: 3)" in page)
    check("the navigation line links to the three new parts with counts",
          '<a href="#bolum-meseleler">Hukuki mesele adayları (3)</a>' in page and '<a href="#bolum-kanun">Kanun atıfları (9)</a>' in page
          and '<a href="#bolum-denetim">Denetim bilgisi</a>' in page)
    audit = page.split('<h2 id="bolum-denetim">')[1]
    check("P2-10: the audit table shows both register digests, both versions, the recognizer version and the neutral mode",
          "a" * 64 in audit and "b" * 64 in audit and L.RECOGNIZER_VERSION in audit and "nötr (yazılım tarih seçmez)" in audit
          and "<tr><th>Atıf tanıma sürümü</th><td>demo_p2_v2</td></tr>" in audit
          and audit.count("<td>1</td>") == 2)

    # ================= P1 değişmezliği
    check("P2-12: without an extension the P1 page has none of the P2 parts",
          "bolum-meseleler" not in plain and "bolum-kanun" not in plain and "Bu bulguya bağlanan kayıtlar" not in plain
          and "Hukuki mesele adayı" not in plain)
    p1_part = page.split('<h2 id="bolum-meseleler">')[0]
    check("P2-12: in the P1 part 'Sistem çıkardı' appears nowhere (this fixture has no attachment citation)", "Sistem çıkardı" not in p1_part)

    # ================= PDF yok: bağlantısız gösterim
    pdf_copy = next((case_dir / "documents" / "ihbarname_001").glob("*.pdf"))
    pdf_bytes = pdf_copy.read_bytes()
    pdf_copy.unlink()
    data_nolink = P.load_report_data(case_dir)
    nolink = P.render_html(data_nolink, R.build_extension(data_nolink, L.analyze(case_dir, data_nolink, make_engine())))
    nblock = section(nolink, "kanun-k_ihbarname_001_s2_1")
    check("without the PDF a citation block has no file link but still shows document name, physical page and the page text",
          "Bağlantı yok (PDF bulunamadı)" in nblock and 'href="file:' not in nblock and "ihbarname.pdf" in nblock
          and "<dd>2 / 2</dd>" in nblock and "SAYFA-IKI" in nblock and "<mark>" in nblock)
    pdf_copy.write_bytes(pdf_bytes)

    # ================= boş durumlar
    plain_spec = copy.deepcopy(SPEC_RAW)
    plain_spec["demo_id"] = "demo_bos"
    plain_spec["bulgular"] = [SPEC_RAW["bulgular"][-1]]
    plain_texts = {"ihbarname.pdf": "Bir\fİki\f", "tebligat.pdf": "Tebliğ tarihi: 10.02.2026\f", "vir.pdf": "A\fB\f"}
    root_e, case_e = build_case("kok_bos", plain_spec, plain_texts)
    data_e = P.load_report_data(case_e)
    empty = P.render_html(data_e, R.build_extension(data_e, L.analyze(case_e, data_e, make_engine())))
    check("empty states are explicit: 'Mesele adayı yok.', 'Tanınan biçimde kanun atfı bulunamadı.', and 'Yok.' for unparsed findings",
          "<p>Mesele adayı yok.</p>" in empty and "<p>Tanınan biçimde kanun atfı bulunamadı.</p>" in empty
          and "<p>Yok.</p>" in empty.split("<h3>Tanınan biçimde atıf bulunamayan dayanak bulguları</h3>")[1].split("<h2")[0]
          and "Hukuki mesele adayı: 0 · Kanun atfı: 0 (kayıtta bulunan: 0 · belirsiz: 0)" in empty)
    check("even with no citation the recognized-forms note is shown (the reader knows what was searched for)",
          "Tanınan yazım biçimleri" in empty and R.FORMS_TAIL in empty)
    check("the report module has no write path: build_extension returns a ReportExtension of strings",
          isinstance(ext, P.ReportExtension) and all(isinstance(v, str) for v in (ext.css, ext.intro_note, ext.summary_suffix, ext.nav, ext.sections))
          and not hasattr(R, "write_report"))
finally:
    shutil.rmtree(TMP, ignore_errors=True)

check("the temp tree of this test was removed", not TMP.exists())
summarize_and_exit()

# ============================================================
# VERGİ AI - DEMO P2 - RAPOR BÖLÜMLERİ (hukuki mesele adayları + kanun atıfları)
#
# demo_p1_report.render_html'e verilen `ReportExtension`'ı üretir. Dış kaynak / betik YOK;
# tüm dinamik metin KAÇIŞLIDIR. Kayıt durumu YALNIZ aşağıdaki SABİT ifadelerle yazılır;
# yazılım hukuki sonuç cümlesi ÜRETMEZ.
#
# Etiketler: P2'nin bulduğu atıf ve ürettiği mesele adayı "Sistem çıkardı"dır. Adayın
# bağlandığı P1 bulgusu KENDİ "Hazırlayan" etiketiyle (ör. "Önceden hazırlanmış örnek")
# gösterilir; P1 bulgu bloğuna yalnız bir gezinme satırı eklenir, etiketi DEĞİŞMEZ.
# ============================================================

from __future__ import annotations

from ui.services import demo_p2_legal as L
from ui.services.demo_p1_report import ReportData, ReportExtension, _e, _link
from ui.services.demo_p1_spec import ORIGIN_LABELS

SYSTEM_LABEL = ORIGIN_LABELS["sistem"]

STATUS_TEXT = {
    L.STATUS_FOUND: "Kayıtta bulundu",
    L.STATUS_NO_PROVISION: "Kanun kayıtlı; bu madde/fıkra için kayıt yok",
    L.STATUS_NO_LAW: "Bu kanun yazılımın kaynak kaydında yok",
    L.STATUS_AMBIGUOUS: "Belirsiz — insan incelemesi gerekir",
}
FOUND_MEANING = ("“Kayıtta bulundu”: atıfta yazılan kanun, madde, fıkra ve bent, yazılımın kaynak kaydındaki bu hükümle "
                 "eşleşti.")
FOUND_DISCLAIMER = ("Bu, hükmün yürürlükte veya bu dosyaya uygulanabilir olduğu anlamına gelmez; "
                    "sürüm ve yürürlük bu raporda değerlendirilmedi.")
NO_FIKRA_NOTE = "Yazılım bu atıfta fıkra tanımadı. Yazılım fıkra seçmez."
# "Belirsiz" durumunun SABİT gerekçe cümleleri (kodlar: demo_p2_legal.REASON_ORDER)
REASON_TEXT = {
    L.REASON_NAME_MISMATCH: "Belgede yazılan kanun adı, bu numaranın kayıttaki adıyla aynı değil.",
    L.REASON_ABBREVIATION_CONFLICT: "Belgede yazılan kanun numarası ile kısaltma aynı kanunu göstermiyor.",
    L.REASON_OTHER_LAW_BEFORE: ("Atıftan önce bir sayı veya ifade var. Yazılım bunun atıfla ilişkisini güvenle ayırt "
                                "edemedi."),
    L.REASON_UNREAD_ENDING: ("Atfın hemen ardından yazılımın okumadığı bir yazım geliyor; bu bir fıkra, bent veya başka "
                             "bir madde olabilir."),
    L.REASON_SUBUNIT_NEARBY: ("Atfın cümlesinde veya hemen sonraki cümlede fıkra ya da bent anlatımı olabilecek bir sözcük "
                              "ya da işaret var; yazılım bunu okumadı."),
    L.REASON_SPECIAL_ARTICLE: "Yazılım mükerrer, geçici ve ek madde yazımını okumaz.",
    L.REASON_UNEXPECTED_CHARACTER: "Atfın çevresinde yazılımın beklemediği bir karakter var.",
    L.REASON_NAME_CONNECTOR: ("Kanun adında bağlaç var ve numara kayıtta yok; yazılım tek kanun mu iki kanun mu olduğunu "
                              "ayırt etmedi."),
    L.REASON_REGISTER_AMBIGUOUS: "Kayıt bu atıf için tek bir hüküm göstermedi.",
}
AMBIGUOUS_NOTE = "Belirsiz, atfın yanlış olduğu anlamına gelmez; yazılımın atfı güvenle okuyamadığını gösterir."
UNPARSED_TEXT = "Bu alıntıda tanınan biçimde bir kanun atfı bulunamadı"
NO_PREPARED_TEXT = "Bu atıf için önceden hazırlanmış bulgu yok"
CANDIDATE_STATE = "aday — insan incelemesi gerekir (hukuki sonuç değildir)"
RECORD_STATE_TEXT = {
    "verified": "doğrulanmış",
    "partially_verified": "kısmen doğrulanmış",
    "unverified": "doğrulanmamış",
    "disputed": "ihtilaflı",
    "rejected": "reddedilmiş",
}

INTRO_NOTE = (
    '<div class="not">Bu rapor yalnız sentetik örnek belgelerle çalışır. Hukuki sonuç, görüş veya karar içermez. '
    "Yazılım bu raporda hukuki bir sonuç cümlesi üretmez. “Hukuki mesele adayı” yalnız incelenmesi gerekebilecek "
    "bir noktayı gösterir; “Kayıtta bulundu” yalnız atfın yazılımın kaynak kaydındaki bir hükümle eşleştiğini "
    "gösterir.</div>"
)
ISSUES_NOTE = (
    '<div class="not">Bu bölümdeki adayları yazılım, olgu kaydındaki dayanak bulgularından sabit bir kuralla üretir. '
    "Aday yalnız incelenmesi gerekebilecek bir noktayı gösterir; hukuki sonuç değildir. Bu görünüm demo içindir; "
    "onaylanmış (canonical) bir kayıt değildir. Adayın bağlandığı bulgu kendi “Hazırlayan” bilgisiyle gösterilir.</div>"
)
CITATIONS_NOTE = (
    '<div class="not">Yazılım, her belgenin her fiziksel sayfasında kanun atıflarını arar ve her birini kendi kaynak '
    "kaydıyla karşılaştırır. “Kayıtta bulundu”, atıfta yazılan kanun, madde, fıkra ve bendin yazılımın kaynak "
    f"kaydındaki bir hükümle eşleştiği anlamına gelir: {_e(FOUND_DISCLAIMER[0].lower() + FOUND_DISCLAIMER[1:])} "
    "Yazılım güvenle okuyamadığı atfı “Belirsiz — insan incelemesi gerekir” olarak, gerekçesiyle gösterir. "
    "Madde metni gösterilmez.</div>"
)
FORMS_TAIL = "Bu açıklama, yazılımın neyi okuyup neyi okumadığını raporu okuyana göstermek içindir."

CSS = (
    "section.mesele,section.kanun{border:1px solid #ccc;padding:.6rem 1rem;margin:1rem 0}"
    ".durum{font-weight:700}.gezinme{background:#eef3f8;padding:.4rem .8rem}"
)


def _dash(value) -> str:
    return _e(value) if value not in (None, "") else "—"


def _finding_ref(item: dict, docs: dict) -> str:
    """Kaynak P1 bulgusu: bağlantı + KENDİ hazırlayan etiketi (P2 onu değiştirmez)."""
    doc = docs[item["doc_id"]]
    return (
        f'<a href="#bulgu-{_e(item["fact_id"])}">{_e(item["statement"])}</a> — Hazırlayan: '
        f'<span class="kaynak-hazirlayan">{_e(ORIGIN_LABELS[item["origin"]])}</span>; '
        f'{_e(doc["title"])}, fiziksel sayfa {int(item["page"])}'
    )


def _status_cell(citation) -> str:
    return _e(STATUS_TEXT[citation.status])


def _citation_link(citation) -> str:
    return (f'<a href="#kanun-{_e(citation.cit_id)}">{_e(citation.text)}</a> — '
            f'<span class="durum">{_status_cell(citation)}</span>')


def _locator_text(madde, fikra, bent) -> str:
    return f"madde {_dash(madde)} · fıkra {_dash(fikra)} · bent {_dash(bent)}"


def _issue_block(number: int, issue, findings: dict, citations: dict, docs: dict) -> str:
    source = findings[issue.source_fact_id]
    if issue.citation_ids:
        cited = "<ul>" + "".join(f"<li>{_citation_link(citations[c])}</li>" for c in issue.citation_ids) + "</ul>"
    else:
        cited = _e(UNPARSED_TEXT) + "."
    return (
        f'<section class="mesele" id="mesele-{_e(issue.issue_id)}">'
        f"<h3>Mesele adayı {int(number)}: {_e(issue.title)}</h3><dl>"
        f'<dt>Hazırlayan</dt><dd class="hazirlayan">{_e(SYSTEM_LABEL)}</dd>'
        f"<dt>Durum</dt><dd>{_e(CANDIDATE_STATE)}</dd>"
        f"<dt>Kural</dt><dd>{_e(issue.rule_id)}</dd>"
        "<dt>Açıklama (kuralın sabit metni; içinde bulgunun ifadesi alıntılanır)</dt>"
        f"<dd>{_e(issue.description)}</dd>"
        f"<dt>Kaynak bulgu</dt><dd>{_finding_ref(source, docs)}</dd>"
        f"<dt>Bu bulgunun alıntısındaki kanun atıfları</dt><dd>{cited}</dd>"
        "</dl></section>"
    )


def _citation_block(data: ReportData, citation, findings: dict, docs: dict) -> str:
    doc = docs[citation.doc_id]
    text = data.pages_by_doc[citation.doc_id][citation.page - 1]
    body = (f"{_e(text[:citation.start])}<mark>{_e(text[citation.start:citation.end])}</mark>"
            f"{_e(text[citation.end:])}")
    law_parts = []
    if citation.law_number is not None:
        law_parts.append(f"{_e(citation.law_number)} sayılı")
    if citation.abbreviation is not None:
        law_parts.append(f"kısaltma {_e(citation.abbreviation)}")
    law = " · ".join(law_parts)
    if citation.law_title:
        law += f" (kayıtta: {_e(citation.law_title)})"
    rows = [
        f'<dt>Hazırlayan</dt><dd class="hazirlayan">{_e(SYSTEM_LABEL)}</dd>',
        f'<dt>Kayıt durumu</dt><dd class="durum">{_status_cell(citation)}</dd>',
    ]
    if citation.status == L.STATUS_FOUND:
        state = RECORD_STATE_TEXT.get(citation.record_state, "bilinmiyor")
        madde, fikra, bent = citation.provision_locator
        rows.append(
            f"<dt>Kayıttaki hüküm</dt><dd>{_e(citation.provision_id)} — {_dash(citation.law_title)}, "
            f"{_locator_text(madde, fikra, bent)}. Kaynak kaydının doğrulama durumu: {_e(state)} "
            "(yalnız kaynak kaydına ilişkindir).</dd>"
            f'<dd class="uyari-not">{_e(FOUND_MEANING)} {_e(FOUND_DISCLAIMER)}</dd>'
        )
    elif citation.status == L.STATUS_NO_PROVISION and citation.fikra is None:
        rows.append(f'<dd class="uyari-not">{_e(NO_FIKRA_NOTE)}</dd>')
    elif citation.status == L.STATUS_AMBIGUOUS:
        reasons = "".join(f"<li>{_e(REASON_TEXT[code])}</li>" for code in citation.reasons)
        rows.append(f'<dt>Gerekçe</dt><dd class="gerekce"><ul>{reasons}</ul></dd>'
                    f'<dd class="uyari-not">{_e(AMBIGUOUS_NOTE)}</dd>')
    parsed_label = "Yazılımın okuyabildiği kısım" if citation.status == L.STATUS_AMBIGUOUS else "Atıftan ayrıştırılan"
    rows.append(f"<dt>{parsed_label}</dt><dd>Kanun: {law} · "
                f"{_locator_text(citation.madde, citation.fikra, citation.bent)}</dd>")
    rows.append(f'<dt>Belge</dt><dd>{_e(doc["title"])} <small>(dosya: {_e(doc["file_name"])}; '
                f'kimlik: {_e(doc["doc_id"])})</small></dd>')
    rows.append(f'<dt>Fiziksel sayfa</dt><dd>{int(citation.page)} / {int(doc["page_count"])}</dd>')
    rows.append(f'<dt>Bağlantı</dt>{_link(data, doc["doc_id"], citation.page)}')
    if citation.linked_fact_ids:
        linked = "<ul>" + "".join(f"<li>{_finding_ref(findings[f], docs)}</li>" for f in citation.linked_fact_ids) + "</ul>"
    else:
        linked = _e(NO_PREPARED_TEXT) + "."
    rows.append(f"<dt>Önceden hazırlanmış bulgu</dt><dd>{linked}</dd>")
    return (
        f'<section class="kanun" id="kanun-{_e(citation.cit_id)}">'
        f"<h3>Kanun atfı: {_e(citation.text)}</h3><dl>{''.join(rows)}</dl>"
        f'<details open><summary>Fiziksel sayfa {int(citation.page)} metni — {_e(doc["title"])}</summary>'
        f"<pre>{body}</pre></details></section>"
    )


def build_extension(data: ReportData, analysis) -> ReportExtension:
    record = data.record
    docs = {doc["doc_id"]: doc for doc in record["documents"]}
    findings = {item["fact_id"]: item for item in record["findings"] if item["written"]}
    citations = {citation.cit_id: citation for citation in analysis.citations}
    counts = L.summary_counts(analysis)

    # P1 bulgu bloğuna eklenen gezinme satırı (etiket taşımaz; "Hazırlayan" satırına dokunmaz)
    links_by_fact = {}
    for number, issue in enumerate(analysis.issues, start=1):
        links_by_fact.setdefault(issue.source_fact_id, []).append(
            f'<a href="#mesele-{_e(issue.issue_id)}">Hukuki mesele adayı {int(number)}</a>')
    for citation in analysis.citations:
        for fact_id in citation.linked_fact_ids:
            links_by_fact.setdefault(fact_id, []).append(
                f'<a href="#kanun-{_e(citation.cit_id)}">Kanun atfı: {_e(citation.text)}</a>')
    finding_rows = {
        fact_id: "<dt>Bu bulguya bağlanan kayıtlar</dt><dd>" + " · ".join(links) + "</dd>"
        for fact_id, links in links_by_fact.items()
    }

    parts = ['<h2 id="bolum-meseleler">Hukuki mesele adayları</h2>', ISSUES_NOTE]
    if analysis.issues:
        parts.extend(_issue_block(number, issue, findings, citations, docs)
                     for number, issue in enumerate(analysis.issues, start=1))
    else:
        parts.append("<p>Mesele adayı yok.</p>")

    # kısaltmalar Türkçe yazımıyla gösterilir (tabloda "IYUK"; metinde "İYUK" ve "IYUK" ikisi de tanınır)
    values = {
        "abbreviations": ", ".join(str(key).replace("I", "İ") for key in analysis.engine_info["abbreviations"]),
        "suffixes": ", ".join("'" + suffix for suffix in L.CASE_SUFFIXES),
        "words": ", ".join(L.ALLOWED_NEXT_WORDS),
    }
    forms = "".join(
        f"<p><strong>{_e(heading)}</strong></p><ul>"
        + "".join(f"<li>{_e(sentence.format(**values))}</li>" for sentence in sentences) + "</ul>"
        for heading, sentences in L.RECOGNIZED_FORMS)
    parts.append('<h2 id="bolum-kanun">Kanun atıfları (dayanak denetimi)</h2>')
    parts.append(CITATIONS_NOTE)
    parts.append(f'<div class="not"><strong>Tanınan yazım biçimleri</strong>{forms}<p>{_e(FORMS_TAIL)}</p></div>')
    if analysis.citations:
        parts.append("<table><tr><th>Kanun atfı</th><th>Belge</th><th>Fiziksel sayfa</th><th>Hazırlayan</th>"
                     "<th>Kayıt durumu</th><th>Önceden hazırlanmış bulgu</th></tr>")
        for citation in analysis.citations:
            parts.append(
                f'<tr><td><a href="#kanun-{_e(citation.cit_id)}">{_e(citation.text)}</a></td>'
                f'<td>{_e(docs[citation.doc_id]["title"])}</td><td>{int(citation.page)}</td>'
                f"<td>{_e(SYSTEM_LABEL)}</td><td>{_status_cell(citation)}</td>"
                f'<td>{"var" if citation.linked_fact_ids else "yok"}</td></tr>')
        parts.append("</table>")
        parts.extend(_citation_block(data, citation, findings, docs) for citation in analysis.citations)
    else:
        parts.append("<p>Tanınan biçimde kanun atfı bulunamadı.</p>")

    parts.append("<h3>Tanınan biçimde atıf bulunamayan dayanak bulguları</h3>")
    if analysis.unparsed_fact_ids:
        parts.append("<ul>" + "".join(
            f"<li>{_finding_ref(findings[fact_id], docs)} — {_e(UNPARSED_TEXT)}.</li>"
            for fact_id in analysis.unparsed_fact_ids) + "</ul>")
    else:
        parts.append("<p>Yok.</p>")

    info = analysis.engine_info
    parts.append(
        '<h2 id="bolum-denetim">Denetim bilgisi</h2><table>'
        f'<tr><th>Hüküm kaydı (provisions.json) sha256</th><td>{_e(info["provisions_sha256"])}</td></tr>'
        f'<tr><th>Kanun kaydı (documents.json) sha256</th><td>{_e(info["documents_sha256"])}</td></tr>'
        f'<tr><th>Mesele kuralı sürümü</th><td>{_e(info["issue_policy"])}</td></tr>'
        f'<tr><th>Kayıt karşılaştırma politikası sürümü</th><td>{_e(info["research_policy"])}</td></tr>'
        f'<tr><th>Atıf tanıma sürümü</th><td>{_e(info["recognizer"])}</td></tr>'
        "<tr><th>Sürüm kipi</th><td>nötr (yazılım tarih seçmez)</td></tr></table>"
    )

    nav = (
        '<p class="gezinme">Bu raporda ayrıca: '
        f'<a href="#bolum-meseleler">Hukuki mesele adayları ({counts["issues"]})</a> · '
        f'<a href="#bolum-kanun">Kanun atıfları ({counts["citations"]})</a> · '
        '<a href="#bolum-denetim">Denetim bilgisi</a></p>'
    )
    summary = (f' · Hukuki mesele adayı: {counts["issues"]} · Kanun atfı: {counts["citations"]} '
               f'(kayıtta bulunan: {counts["citations_found"]} · belirsiz: {counts["citations_ambiguous"]})')
    return ReportExtension(css=CSS, intro_note=INTRO_NOTE, summary_suffix=summary, nav=nav,
                           finding_rows=finding_rows, sections="\n".join(parts))

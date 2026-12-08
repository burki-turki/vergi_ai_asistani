# ============================================================
# DEMO P2 - ui/services/demo_p2_legal.py İZOLE TESTİ
#
#   - kanun atfı ADAYI bulma ve TERS KURAL: "bulundu" yalnız kapalı bir güvenli yazım kümesinde;
#     uymayan aday BELIRSIZ + kapalı gerekçe (G1..G9); kabul tablosu; kapalılık (her BMP karakteri)
#   - kayıtla karşılaştırma: dört durum; fıkrasız atıfta yazılım fıkra SEÇMEZ; kayıtlı olmayan
#     kanun için çözümleyici ÇAĞRILMAZ; beklenmeyen motor çıktısı -> kapalı kod
#   - mesele adayları YALNIZ Row 9 kural fonksiyonundan gelir; her dayanak bulgusu için TAM bir aday
#   - bulgu <-> atıf bağlama; bağlama P1 kaydını (hazırlayan etiketi dahil) DEĞİŞTİRMEZ
#   - olgu dosyaları sonuç kaydıyla çapraz denetlenir
#   - gerçek motor: yalnız BİÇİM sözleşmesi (üretim verisi teste gömülmez); yazma yok, ağ yok
# ============================================================

import copy
import json
import os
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
    print(f"--- test_demo_p2_legal_isolated: {passed} passed, {failed} failed, {skipped} skipped ---")
    sys.exit(1 if failed else 0)


from ui.services import demo_p1_facts as F  # noqa: E402
from ui.services import demo_p1_intake as I  # noqa: E402
from ui.services import demo_p1_report as P  # noqa: E402
from ui.services import demo_p1_spec as S  # noqa: E402
from ui.services import demo_p2_legal as L  # noqa: E402

import issue_spotting_policy  # noqa: E402  (src/; Row 9 - yalnız içe aktarma)

PREFIXES = {"IYUK": "kanun_2577", "VUK": "kanun_213", "KDVK": "kanun_3065"}
# Sentetik kayıt: gerçek kaydın BİÇİMİNİ taşır (numara, ad, kısa ad); hüküm kimlikleri uydurmadır ("p_…").
REGISTER = {
    "kanun_2577": {"document_id": "kanun_2577", "kanun_no": "2577", "title": "İdari Yargılama Usulü Kanunu",
                   "short_title": "2577 sayılı İYUK"},
    "kanun_5604": {"document_id": "kanun_5604", "kanun_no": "5604", "title": "Malî Tatil İhdas Edilmesi Hakkında Kanun",
                   "short_title": "5604 sayılı Mali Tatil Kanunu"},
    "kanun_6183": {"document_id": "kanun_6183", "kanun_no": "6183", "title": "Amme Alacaklarının Tahsil Usulü Hakkında Kanun",
                   "short_title": "6183 sayılı AATUHK"},
    "kanun_6736": {"document_id": "kanun_6736", "kanun_no": "6736",
                   "title": "Bazı Alacakların Yeniden Yapılandırılmasına İlişkin Kanun", "short_title": "6736 sayılı Kanun"},
    "bkk_x": {"document_id": "bkk_x", "kanun_no": None, "short_title": "2016/1 sayılı BKK"},
}
F1, F2B, F8, M1, A58, Y53 = "p_2577_7_1", "p_2577_7_2_b", "p_2577_8_1", "p_5604_1", "p_6183_58_1", "p_6736_5_3"
RECORDS = {("kanun_2577", "7", "1", None): F1, ("kanun_2577", "7", "2", "b"): F2B, ("kanun_2577", "8", "1", None): F8,
           ("kanun_5604", "1", None, None): M1, ("kanun_6183", "58", "1", None): A58, ("kanun_6736", "5", "3", None): Y53}
RECOGNIZER = L.build_recognizer(PREFIXES, REGISTER)
G1, G2, G3, G4, G5, G6, G7, G8, G9 = L.REASON_ORDER
SHORT = {L.STATUS_FOUND: "B", L.STATUS_AMBIGUOUS: "BL", L.STATUS_NO_LAW: "KY", L.STATUS_NO_PROVISION: "MY"}
ACCEPT_CALLS = []


def _accept_resolve(document_id, madde, fikra, bent):
    ACCEPT_CALLS.append((document_id, madde, fikra, bent))
    provision_id = RECORDS.get((document_id, madde, fikra, bent))
    if provision_id is None:
        return {"finding_status": "not_found", "resolved_provision_ids": [], "selected_provision": None}
    return {"finding_status": "provision_resolved_version_unknown", "resolved_provision_ids": [provision_id],
            "selected_provision": {"provision_id": provision_id, "document_id": document_id, "verification_state": "verified",
                                   "locator": {"madde": madde, "fikra": fikra, "bent": bent}}}


ACCEPT_ENGINE = L.LegalEngine(
    resolve=_accept_resolve, documents_index=dict(REGISTER), prefix_table=dict(PREFIXES),
    issue_rule=issue_spotting_policy.apply_rule_legal_reference_fact, finalize=issue_spotting_policy.finalize_candidates,
    versions={"issue_policy": "1", "research_policy": "1"},
    digest=lambda: {"provisions_sha256": "a" * 64, "documents_sha256": "b" * 64},
)


def code_of(fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except S.DemoError as error:
        return error.code
    except Exception as error:
        return "UNEXPECTED:" + type(error).__name__
    return None


def cites(text):
    return L.find_citations(text, RECOGNIZER)


def one(text):
    found = cites(text)
    return found[0] if len(found) == 1 else None


def parsed(text):
    c = one(text)
    return None if c is None else (c.law_number, c.abbreviation, c.madde, c.fikra, c.bent)


def units(text):
    return [(c.law_number, c.abbreviation, c.madde, c.fikra, c.bent) for c in cites(text)]


def reasons_of(text):
    return [c.reasons for c in cites(text)]


def results(text):
    """Metindeki her aday için (kısa durum, gerekçeler, hüküm kimliği) - sentetik kayıtla."""
    out = []
    for raw in cites(text):
        looked = L._lookup(ACCEPT_ENGINE, raw)
        out.append((SHORT[looked["status"]], looked["reasons"], looked["provision_id"]))
    return out


def B(provision_id):
    return ("B", (), provision_id)


def BL(*codes):
    return ("BL", tuple(codes), None)


KY, MY = ("KY", (), None), ("MY", (), None)

# ================= aday bulma: yazım biçimleri (çevresi temiz)
for text, want in (
    ("2577 sayılı İdari Yargılama Usulü Kanunu m.7/1", ("2577", None, "7", "1", None)),
    ("2577 sayılı Kanun m. 7", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanun md. 7", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanun madde 7", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanunun 7. maddesi", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanunun 7. maddesinde", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanunu'nun 7 nci maddesine", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanun'un 7 nci maddesi", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanununun 7 nci maddesi", ("2577", None, "7", None, None)),
    ("VUK'un 341 inci maddesi", (None, "VUK", "341", None, None)),
    ("213 sayılı Vergi Usul Kanununun 341 inci maddesi", ("213", None, "341", None, None)),
    ("2577 sayılı Kanunun 7 nci maddesi", ("2577", None, "7", None, None)),
    ("2577 sayılı Kanunun 3 üncü maddesinin", ("2577", None, "3", None, None)),
    ("2577 sayılı Kanunun 6 ncı maddesi", ("2577", None, "6", None, None)),
    ("2577 sayılı Kanunun 9 uncu maddesi", ("2577", None, "9", None, None)),
    ("2577 sayılı Kanunun 40 ıncı maddesi", ("2577", None, "40", None, None)),
    ("2577 sayılı Kanun m.7/2-b", ("2577", None, "7", "2", "b")),
    ("2577 sayılı Kanun m.007", ("2577", None, "7", None, None)),
    ("VUK m.341", (None, "VUK", "341", None, None)),
    ("İYUK m.7/1", (None, "IYUK", "7", "1", None)),
    ("IYUK md. 7", (None, "IYUK", "7", None, None)),
    ("KDVK'nın 29 uncu maddesi", (None, "KDVK", "29", None, None)),
    ("6183 sayılı Amme Alacaklarının Tahsil Usulü Hakkında Kanunun 58 inci maddesi", ("6183", None, "58", None, None)),
    ("2577 sayılı İYUK m.7/1", ("2577", "IYUK", "7", "1", None)),          # numara + kısaltma
    ("2577 sayılı IYUK'un 7 nci maddesi", ("2577", "IYUK", "7", None, None)),
):
    c = one(text)
    check(f"recognized form (clean surroundings, no reason): {text!r} -> {want}",
          parsed(text) == want and c is not None and c.reasons == (), str((parsed(text), c and c.reasons)))

wrapped = "Dayanak: 3065 sayılı Katma Değer Vergisi Kanunu\nm.29. Devam."
c_wrapped = one(wrapped)
check("a citation broken across ONE line end is found; the span covers the line break; the shown text is collapsed",
      c_wrapped is not None and "\n" in wrapped[c_wrapped.start:c_wrapped.end]
      and c_wrapped.text == "3065 sayılı Katma Değer Vergisi Kanunu m.29" and c_wrapped.reasons == ())
check("the span ends at the article number (the sentence period is NOT part of the citation)",
      c_wrapped is not None and wrapped[c_wrapped.end] == "." and wrapped[c_wrapped.start:c_wrapped.start + 4] == "3065")
conflict = one("6183 sayılı İYUK m.7/1 uyarınca.")
check("number + abbreviation: the span covers the NUMBER too (the conflict is visible in the highlight)",
      conflict is not None and conflict.text == "6183 sayılı İYUK m.7/1" and (conflict.law_number, conflict.abbreviation) == ("6183", "IYUK"))
twice = cites("2577 sayılı Kanun m.7/1 hükmü; yine 2577 sayılı Kanun m.7/1.")
check("the same citation written twice on one page gives TWO rows with different spans, both clean",
      len(twice) == 2 and twice[0].start < twice[0].end <= twice[1].start and twice[0].text == twice[1].text
      and [c.reasons for c in twice] == [(), ()])
nbsp = one("2577\u00a0sayılı İdari Yargılama Usulü Kanunu\u00a0m.7/1")
check("a non-breaking space between the words is accepted like a space",
      nbsp is not None and (nbsp.law_number, nbsp.madde, nbsp.fikra, nbsp.reasons) == ("2577", "7", "1", ()))
check("a law name of up to 8 words is a candidate; a 9-word name is not",
      one("1234 sayılı Bir İki Üç Dört Beş Altı Yedi Kanunu m.1") is not None
      and cites("1234 sayılı Bir İki Üç Dört Beş Altı Yedi Sekiz Kanunu m.1") == [])

# ================= aday DEĞİL: raporda hiç görünmez
for text in (
    "Bu konuda m.7 uygulanır",                       # kanun başlığı yok
    "madde 7 hükmü",                                  # kanun başlığı yok
    "3065 sayılı Kanun m.29a",                        # harf ekli madde = başka madde
    "2577 sayılı Kanun m.7/A",                        # tanınmayan bent yazımı
    "2577 sayılı Kanun m.7/1-2",                      # tanınmayan devam
    "2577 sayılı Kanun m.7.1",                        # noktalı devam
    "2577 sayılı Kanunun 7 ve 8 inci maddeleri",      # çoğul
    "2577 sayılı Kanun\n\nm.7",                       # boş satırı aşan
    "2577 sayılı Kanun, m.7",                         # noktalama aşan
    "12577 sayılı Kanun m.7",                         # 5 haneli numara
    "1.2577 sayılı Kanun m.7",                        # sayının devamı
    "2577-6183 sayılı Kanun m.58/1",                  # tireyle bitişik numara
    "XVUK m.341",                                     # kısaltma başka sözcüğün parçası
    "VUKm.341",                                       # boşluksuz
    "2577 SAYILI KANUN MADDE 7",                      # büyük harf yazım (kapalı küme dışı)
    "659 sayılı Kanun Hükmünde Kararname m.5",        # KHK kanun sayılmaz
    "123 sayılı Genel Tebliğ m.5",                    # tebliğ kanun sayılmaz
    "2577 sayılı Kanun ile birlikte madde 5",         # madde kanun adının HEMEN ardında değil
    "2577 sayılı Kanun hükümleri uyarınca m.7",       # araya giren sözcükler
    "6183 sayılı AATUHK m.58",                        # tabloda olmayan kısaltma, 'Kanun' sözcüğü yok
    "2577\u00a0sayılı Kanun\n\nm.7",                    # bölünemez boşluk tanınır ama boş satır yine aşılmaz
    "6183 sayılı Kanunun uygulanmasında Gelir Vergisi Kanunu madde 58",   # ada küçük harfli sözcük giriyor
    "3065 sayılı Kanunla değişik Vergi Usul Kanunu m.7/1",
    "2577 sayılı Yasa ile değişik Usul Kanunu m.7",
    "2577 sayılı Türk Kanuni m.7",                    # son sözcük TAM olarak Kanun / Kanunu / Kanunun / Kanununun olmalı
    "2577 sayılı Kanunlar m.7",
    "2577 sayılı Kanunda m.7",
    "2577 sayılı kanun m.7",                          # küçük harf (kapalı küme dışı)
    "2577 sayılı Kanun m.7/\n1",                      # eğik çizgiden sonra satır sonu
    "2577 sayılı Kanun m.7/",
    "2577 sayılı Kanun m.7-",
    "2577 sayılı Kanun md.7",                         # 'md.' sonrası boşluksuz
    "2577 sayılı Kanun Madde 7",                      # büyük harfli 'Madde'
    "2577 sayılı Kanunun 7.maddesinde",               # bitişik '7.madde'
    "2577 sayılı Kanunun 7'nci maddesi",              # kesme işaretli sıra eki
    "2577 sayılı Kanunun 7nci maddesi",               # bitişik sıra eki
    "2577 sayılı Kanunun 3 üncü Maddesi",             # büyük harfli 'Maddesi'
    "2577 sayılı Kanunun 4 ncü maddesi",              # kümede olmayan sıra eki
    "2577 sayılı Kanunun 9 ncu maddesi",              # kümede olmayan sıra eki
    "2577 sayılı Kanun m.7/1/b",                      # bent '/b' biçiminde
    "2577 sayılı Kanun m.7/b",                        # fıkrasız bent
    "2577 sayılı Kanun m.7-b",                        # fıkrasız bent
    "2577 sayılı Kanun m.\u0667/\u0661",             # Arap-Hint rakamlı madde/fıkra
    "\u0662\u0665\u0667\u0667 sayılı Kanun m.7/1",   # Arap-Hint rakamlı kanun numarası
    "2577 sayılı Kanun m.\uff17",                     # tam genişlikli rakam
):
    check(f"NOT a candidate (never shown in the report): {text!r}", cites(text) == [], str(cites(text)))

# ================= KABUL TABLOSU (kapsam paketi §5): durum + gerekçe + hüküm kimliği BİREBİR
ZW, CYR_A, PAR_B, CIRC_B = chr(0x200B), chr(0x430), chr(0x249D), chr(0x24D1)
K2_PAGE = ("SENTETİK ÖRNEK — RESMÎ BELGE DEĞİLDİR\n\nİHBARNAME EKİ — DAYANAK VE EKLER (SENTETİK)\n"
           "İhbarname No: SNT-IHB-0001\nDayanak (örnek atıf): 213 sayılı Vergi Usul Kanunu m.341 ve 3065 sayılı "
           "Katma Değer Vergisi Kanunu\nm.29.\nDemo için eklenen örnek kanun atfı: 2577 sayılı İdari Yargılama Usulü "
           "Kanunu m.7/1.\nGerekçe Özeti: Vergi inceleme raporunda tespit edilen hususlara dayanılarak tarhiyat "
           "yapılmıştır.\nEkler:\nEk-1: Vergi İnceleme Raporu (VİR-SNT-0001), 20.01.2026.\n")
ROWS = [
    ("K-1..3", K2_PAGE, [KY, KY, B(F1)]),
    ("A-01", "6183 sayılı İYUK m.7/1 uyarınca dava açılır.", [BL("G2")]),
    ("A-02", "5604 sayılı İYUK m.7/1", [BL("G2")]),
    ("A-03", "6736 sayılı İYUK m.8/1", [BL("G2")]),
    ("A-04", "6183 sayılı Kanun İYUK m.7/1", [BL("G3")]),
    ("A-05", "6183 sayılı Kanunun İYUK m.7/1", [BL("G3")]),
    ("A-06", "213 sayılı İYUK m.7/1", [BL("G2")]),
    ("A-07", "2557 sayılı İYUK m.7/1", [BL("G2")]),
    ("A-08", "2577 ya da 6183 sayılı Kanun m.58/1 uyarınca.", [BL("G3")]),
    ("A-09", "2577 veyahut 6183 sayılı Kanun m.58/1 uyarınca.", [BL("G3")]),
    ("A-10", "2577 ve/veya 6183 sayılı Kanun m.58/1 uyarınca.", [BL("G3")]),
    ("A-11", "2577 \u2013 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-12", "2577 - 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-13", "2577 & 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-14", "2577 sayılı ve 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-15", "2577 ve" + ZW + "6183 sayılı Kanun m.58/1", [BL("G3", "G7")]),
    ("A-16", "2577 ve ayrıca 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-17", "2577 ve 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-18", "2577, 6183 sayılı Kanun m.58/1", [BL("G3")]),
    ("A-19", "VUK ve İYUK m.7/1", [BL("G3")]),
    ("A-20", "VUK, İYUK m.7/1", [BL("G3")]),
    ("A-21", "VUK ve 2577 sayılı Kanun m.7/1", [BL("G3")]),
    ("B-01", "6183 sayılı Kanun m.58/1. A bendi uyarınca.", [BL("G5")]),
    ("B-02", "6736 sayılı Kanun m.5/3. C bendi kapsamında başvuru yapılmıştır.", [BL("G5")]),
    ("B-03", "İYUK m.7/1. B bendi uyarınca dava açılır.", [BL("G5")]),
    ("B-04", "İYUK m.7/1. B-bendi uyarınca.", [BL("G5")]),
    ("B-05", "İYUK m.7/1. B. bendi uyarınca.", [BL("G5")]),
    ("B-06", "İYUK m.7/1. \u201c(b) bendi\u201d uyarınca.", [BL("G5")]),
    ("B-07", "İYUK m.7/1. \"b\" bendi uyarınca.", [BL("G5")]),
    ("B-08", "İYUK m.7/1\n\nB bendi uyarınca.", [BL("G5")]),
    ("B-09", "İYUK m.7/2-b. 1 numaralı alt bent uyarınca.", [BL("G5")]),
    ("B-10", "İYUK m.7/2-b. (1) numaralı alt bent uyarınca.", [BL("G5")]),
    ("B-11", "5604 sayılı Kanun m.1. İlk fıkrası uyarınca.", [BL("G5")]),
    ("B-12", "5604 sayılı Kanun m.1. Son fıkrası uyarınca.", [BL("G5")]),
    ("B-13", "5604 sayılı Kanun m.1. III. fıkra uyarınca.", [BL("G5")]),
    ("B-14", "5604 sayılı Kanun m.1 3. f. uyarınca.", [BL("G4")]),
    ("B-15", "5604 sayılı Kanun m.1, 3. fık. uyarınca.", [BL("G4")]),
    ("B-16", "5604 sayılı Kanun m.1 1.f", [BL("G4")]),
    ("B-17", "5604 sayılı Kanun m.1 1 f", [BL("G4")]),
    ("B-18", "5604 sayılı Kanun m.1 1-f", [BL("G4")]),
    ("B-19", "İYUK m.7/1'(b) uyarınca.", [BL("G4")]),
    ("B-20", "İYUK m.7/1\u2019(b) uyarınca.", [BL("G4")]),
    ("B-21", "İYUK m.7/1\u2019 (b) uyarınca.", [BL("G4")]),
    ("B-22", "\u2018İYUK m.7/1\u2019 (b) uyarınca.", [BL("G4")]),
    ("B-23", "'İYUK m.7/1' (b) uyarınca.", [BL("G4")]),
    ("B-24", "İYUK m.7/1'b uyarınca.", [BL("G4")]),
    ("B-25", "6183 sayılı Kanun m.58/1\u2019 (a) uyarınca.", [BL("G4")]),
    ("B-26", "5604 sayılı Mali Tatil Kanunu m.1\u2019 (3) uyarınca.", [BL("G4")]),
    ("B-27", "5604 sayılı Mali Tatil Kanunu m.1'' (3) uyarınca.", [BL("G4")]),
    ("B-28", "5604 sayılı Mali Tatil Kanunu m.1 \u2018a\u2019 uyarınca.", [BL("G4")]),
    ("B-29", "5604 sayılı Mali Tatil Kanunu m.1 a\u2019ya göre.", [BL("G4")]),
    ("B-30", "5604 sayılı Kanun madde 1. Ayrıca (3) numaralı fıkra uyarınca.", [BL("G5")]),
    ("B-31", "5604 sayılı Kanun md. 1. Bu hükmün üçüncü fıkrası uyarınca.", [BL("G5")]),
    ("B-32", "5604 sayılı Kanun m.1 III", [BL("G4")]),
    ("B-33", "5604 sayılı Kanun m.1 / III", [BL("G4")]),
    ("B-34", "5604 sayılı Kanun m.1 <3>", [BL("G4", "G7")]),
    ("B-35", "5604 sayılı Kanun m.1 (3 uyarınca", [BL("G4")]),
    ("B-36a", "İYUK m.7/1 " + PAR_B, [BL("G4", "G7")]),
    ("B-36b", "İYUK m.7/1 " + CIRC_B, [BL("G4", "G7")]),
    ("B-37", "5604 sayılı Kanun m.1 fıkr" + CYR_A, [BL("G4", "G7")]),
    ("B-38", "5604 sayılı Kanun m.1 3. bend", [BL("G4")]),
    ("B-39", "İYUK m.7/2-b, ii", [BL("G4")]),
    ("B-40", "İYUK m.7/1 mükerrer", [BL("G4")]),
    ("C-01", "İYUK m.7/1 ve 6183 sayılı Kanun m.58/1 uyarınca işlem yapılmıştır.", [B(F1), B(A58)]),
    ("C-02", "2577 sayılı İdari Yargılama Usulü Kanunu m.7/1, 6183 sayılı Kanun m.58/1 hükümleri saklıdır.", [B(F1), B(A58)]),
    ("C-03", "VUK md. 341 ve 2577 sayılı Kanun m.7/1 uyarınca.", [KY, B(F1)]),
    ("C-04", "Dayanak: 213 sayılı Vergi Usul Kanunu m.341 ve 3065 sayılı Katma Değer Vergisi Kanunu m.29.", [KY, KY]),
    ("C-05", "İYUK m.7/1 ve m.8/1 uyarınca.", [BL("G4")]),
    ("C-06", "İYUK m.7/1 ve 6183 sayılı Kanun uyarınca.", [BL("G4")]),
    ("D-01", "2577 sayılı İdari Yargılama Usulü Kanunu m.7/1. (1) numaralı ekte liste sunulmuştur.", [B(F1)]),
    ("D-02", "İYUK m.7/1. (1)", [B(F1)]),
    ("D-03", "İYUK m.7/1.\n(1) numaralı ekte liste sunulmuştur.", [B(F1)]),
    ("D-04", "İYUK m.7/1!\n\n(1) numaralı ekte liste sunulmuştur.", [B(F1)]),
    ("D-05", "İYUK m.7/1. (1) numaralı fıkra uyarınca.", [BL("G5")]),
    ("D-06", "İYUK m.7/1 (1) numaralı ekte liste sunulmuştur.", [BL("G4")]),
    ("D-07", "İYUK m.7/1. (b) uyarınca dava açılır.", [BL("G5")]),
    ("E-01", "2577 sayılı Vergi Usul Kanunu m.7/1", [BL("G1")]),
    ("E-02", "5604 sayılı İdari Yargılama Usulü Kanunu m.1", [BL("G1")]),
    ("E-03", "İYUK m.7/1(b)", [BL("G4")]),
    ("E-04", "İYUK m.7/1'in (a) bendi uyarınca.", [BL("G4", "G5")]),
    ("E-05", "2577 sayılı Kanunun 7 nci maddesinin 1 inci fıkrası uyarınca.", [BL("G4", "G5")]),
    ("E-06", "İYUK m.7/1-b uyarınca.", [MY]),
    ("E-07", "İYUK m.7/2-b uyarınca.", [B(F2B)]),
    ("E-08", "İYUK m.7 uyarınca.", [MY]),
    ("E-09", "İYUK m.7/1 uyarınca dava açılır.", [B(F1)]),
    ("E-10", "(İYUK m.7/1)", [B(F1)]),
    ("E-11", "5604 sayılı Kanun m.1 kapsamında işlem yapılır.", [B(M1)]),
    ("E-12", "6736 sayılı Kanun m.5/3 hükmüne göre başvuru yapılmıştır.", [B(Y53)]),
    ("E-13", "2577 sayılı İYUK m.7/1 uyarınca.", [B(F1)]),
    ("E-14", "213 sayılı VUK m.341 uyarınca.", [KY]),
    ("E-15", "5510 sayılı Sosyal Sigortalar ve Genel Sağlık Sigortası Kanunu m.4", [BL("G8")]),
    ("E-16", "VUK mükerrer m.257 uyarınca.", [BL("G6")]),
    ("E-17", "İYUK geçici m.1 uyarınca.", [BL("G6")]),
    ("E-18", "İYUK m.7/1'e göre dava açılır.", [B(F1)]),
    ("G3-yıl", "2025 yılında tebliğ edilen ihbarnameye karşı İYUK m.7/1 uyarınca dava açılır.", [BL("G3")]),
    # paketin 8. bölümü: "Belirsiz" kalacak geçerli atıflar
    ("S-01", "İYUK m.7/1 dava açma süresini düzenler.", [BL("G4")]),
    ("S-02", "İYUK m.7/1'in uygulanması gerekir.", [BL("G4")]),
    ("S-04", "VUK kapsamındaki cezaya karşı İYUK m.7/1 uyarınca dava açılır.", [BL("G3")]),
    ("S-05", "İYUK m.7/1 uyarınca (1) numaralı ekteki liste sunulmuştur.", [BL("G5")]),
    ("S-06", "İYUK m.7/1 uyarınca dava açılır. Aynı Kanunun 8 inci maddesinin birinci fıkrası saklıdır.", [BL("G5")]),
    ("S-09", "Dönem: Kasım 2025\nİYUK m.7/1 uyarınca dava açılır.", [BL("G3")]),
    ("S-10", "\u2022 İYUK m.7/1 uyarınca dava açılır.", [BL("G7")]),
    ("S-11", "DAVA YOLU\nİYUK m.7/1 uyarınca dava açılır.", [BL("G3")]),
    # düzeltme turu (D1-D4): birinci P2-A incelemesinin girdileri
    ("R-01", "İYUK m.7/1. (b)'ye göre işlem yapılır.", [BL("G5")]),
    ("R-02", "İYUK m.7/1. (1)'de sayılan işlemler için dava açılır.", [BL("G5")]),
    ("R-03", "6183 sayılı Kanun m.58/1. (a)'ya göre işlem yapılır.", [BL("G5")]),
    ("R-04", "İYUK m.7/1. (1-b) uyarınca dava açılır.", [BL("G5")]),
    ("R-05", "İYUK m.7/1. (1-b). Bu bent saklıdır.", [BL("G5")]),
    ("R-06", "7. maddenin 1. fıkrasının (b) bendi (İYUK m.7/1) uyarınca dava açılır.", [BL("G5")]),
    ("R-07", "Birinci fıkranın (a) bendi (İYUK m.8/1) uyarınca işlem yapılır.", [BL("G5")]),
    ("R-08", "(a) bendi bakımından 6183 sayılı Kanun m.58/1 uyarınca takip yapılır.", [BL("G5")]),
    ("R-09", "Anayasa ve İYUK m.7/1 uyarınca dava açılır.", [BL("G3")]),
    ("R-10", "GVK + İYUK m.7/1 uyarınca.", [BL("G3")]),
    ("R-11", "02577 ve 6183 sayılı Kanun m.58/1 uyarınca.", [BL("G3")]),
    ("R-12", "Gvk ve İYUK m.7/1 uyarınca.", [B(F1)]),   # KABUL EDİLEN AÇIK (D4): küçük harf karışık kısaltma görülmez
]
for label, text, want in ROWS:
    del ACCEPT_CALLS[:]
    got = results(text)
    shown = "(K2 page text)" if label == "K-1..3" else text
    check(f"acceptance {label}: {shown!r} -> {[w[0] + ''.join(w[1]) for w in want]}", got == want, str(got))
    asked = sum(1 for raw, (status, _, _) in zip(cites(text), want)
                if status in ("B", "MY") or (status == "KY" and raw.law_number is None))
    check(f"acceptance {label}: the register is asked ONLY for clean citations (never for a BELIRSIZ one, never for an "
          "unregistered law number)", len(ACCEPT_CALLS) == asked and (asked > 0 or ACCEPT_CALLS == []), str(ACCEPT_CALLS))
check("the acceptance table has the three K2 citations, 21 wrong-law rows, 41 unit rows, 6 + 7 + 18 scope rows, the owner's year "
      "example, 8 accepted-cost rows and the 12 rows of the remediation round",
      len(ROWS) == 1 + 21 + 41 + 6 + 7 + 18 + 1 + 8 + 12, str(len(ROWS)))
check("the recognizer version is pinned: demo_p2_v2 (reports of the earlier recognizer say demo_p2_v1)",
      L.RECOGNIZER_VERSION == "demo_p2_v2")
year = one("2025 yılında tebliğ edilen ihbarnameye karşı İYUK m.7/1 uyarınca dava açılır.")
year_result = L._lookup(ACCEPT_ENGINE, year)
check("owner's example: '2025 yılında … İYUK m.7/1' is BELIRSIZ with exactly the reason G3, no provision, and the register is not asked",
      year is not None and year.reasons == (G3,) and year_result["status"] == L.STATUS_AMBIGUOUS
      and year_result["reasons"] == (G3,) and year_result["provision_id"] is None)
check("... while the same sentence WITHOUT the bare year is found (the year is the only cause)",
      results("Tebliğ edilen ihbarnameye karşı İYUK m.7/1 uyarınca dava açılır.") == [B(F1)]
      and results("05.02.2025 tarihinde tebliğ edilen ihbarnameye karşı İYUK m.7/1 uyarınca dava açılır.") == [B(F1)])

# ================= önceki üç incelemenin girdileri: HİÇBİRİ "bulundu" veremez (her adayın bir gerekçesi var)
SHY, COMBINING_DOT = chr(0xAD), chr(0x307)
FILLER = "yukarıda ayrıntılı olarak açıklanan ve dava konusu işlemin tesisinde dayanak alınan "
for text in (
    "İYUK m.7/1(b)", "İYUK m.7/1 (b)", "İYUK m.7/1'in (a) bendi", "İYUK m.7/1’in (a) bendi", "İYUK m.7/1, a bendi",
    "İYUK m.7/1 a)", "İYUK m.7/1 b-bendi", "İYUK m.7/1 b", "İYUK m.7/1 b.", "İYUK m.7/1.(b)", "İYUK m.7/1 \u2013 b",
    "İYUK m.7/1\u2013b", "İYUK m.7/1, (b)", "İYUK m.7/1: (b)", "İYUK m.7/1 [b]", "İYUK m.7/1 {b}", "İYUK m.7/1 «b»",
    "İYUK m.7/1 /b", "İYUK m.7/1 -b", "İYUK m.7/1 ( a )", "İYUK m.7/1 (A)", "İYUK m.7/1 BENDİ (A)", "İYUK m.7/1 bent a",
    "İYUK m.7/1 b.a", "İYUK m.7/1\n(a) bendi", "İYUK m.7/1 hükmünün (a) bendi", "İYUK m.7/1; a bendi",
    "İYUK m.7/1 ile (b) bendi", "İYUK m.7/1 ikinci cümlesi", "İYUK m.7/1 (ii)", "İYUK m.7/1 (II)", "İYUK m.7/1 (a-1)", "İYUK m.7/1 (1/a)",
    "İYUK m.7/1\u2009(b)",          # ince boşluk
    "İYUK m.7/1 \uff08b\uff09",     # tam genişlikli parantez
    "İYUK m.7/1 (\u0431)",          # başka alfabeden harf
    "İYUK m.7 (\u0661)",            # başka yazı sisteminden rakam
    "5604 sayılı Kanun m.1 / 3", "5604 sayılı Kanun m.1 /3", "İYUK m.7 f 1", "İYUK m.7 f1",
    "2577 sayılı Kanunun 7. maddesinin 1. fıkrası", "2577 sayılı Kanunun 7 nci maddesinin 1. fıkrası",
    "2577 sayılı Kanunun 7. maddesinin 1. ve 2. fıkraları", "2577 sayılı Kanunun 7 nci maddesinin 1 ve 2 nci fıkraları",
    "2577 sayılı Kanunun 7 nci maddesi, birinci fıkrası", "2577 sayılı Kanunun 7 nci maddesinin\n1 inci fıkrası",
    "2577 sayılı Kanunun 7 nci maddesinin birinci fıkrası", "2577 sayılı Kanunun 7 nci maddesinin (1) numaralı fıkrası",
    "2577 sayılı Kanunun 7 nci maddesinin birinci fıkrasının (a) bendi", "2577 sayılı Kanun m.7 birinci fıkra",
    "İYUK m.7'nin 1. fıkrası", "İYUK m.7, 1. fıkra", "İYUK m.7 f.1", "İYUK m.7 fk.1", "İYUK m.7 f. 1", "İYUK m.7(1)",
    "İYUK m.7 (1)", "İYUK m.7 FIKRA 1", "İYUK m.7 FİKRA 1", "İYUK m.7 Fıkra 1", "İYUK m.7'nin birinci paragrafı",
    "5604 sayılı Kanun m.1 (3)", "5604 sayılı Kanun m.1'in 3 üncü fıkrası",
    "İYUK m.7/1. (a) bendi uyarınca", "İYUK m.7. 1 inci fıkrası", "İYUK m.7. Fıkra 1", "İYUK m.7.\nBirinci fıkrası",
    "İYUK madde 7. (1) fıkrası", "İYUK m.7/1.\n\n(a) bendi ayrıca incelenecektir.",
    "2577 sayılı Kanunun 7. maddesinin 1. Fıkrası",
    "İYUK m.7/1'in, " + FILLER * 3 + "(a) bendi",        # ölçüt uzaklık DEĞİL (250+ karakter sonra)
    "İYUK m.7/1 uyarınca, " + FILLER * 3 + "(a) bendi",  # izinli sözcükten sonra da
    "İYUK m.7/1 (bkz. Danıştay kararı) (a) bendi", "İYUK m.7/1 uyarınca Danıştay 3. Dairesinin kararı ve (a) bendi",
    "İYUK m.7/1 sayılı T.C. Kanunu (a) bendi", "İYUK m.7/1 vd. (a) bendi",
    "İYUK m.7/1 uyarınca yapılan işlem. ayrıca aynı hükmün (a) bendi",
    "İYUK m.7/1" + ZW + "(b)", "İYUK m.7/1 hükmünün (a) ben" + SHY + "di", "İYUK m.7/1 hükmünün (a) ben-\ndi",
    "İYUK m.7'nin birinci fık-\nrası", "İYUK m.7 hükmünün birinci f" + ZW + "ıkrası",
    "İYUK m.7 hükmünün birinci FI" + COMBINING_DOT + "KRASI", "İYUK m.7/1 hükmünün alt-\nbendi",
    # sonraki cümlede / boş satırdan sonra fıkra-bent sözcüğü (artık "Belirsiz")
    "İYUK m.7/1. Bu fıkra uyarınca işlem yapılmıştır.", "İYUK madde 7. Sonraki cümlede bu fıkra anılmıştır.",
    "İYUK m.7/1 hükmü\n\nayrı bir başlık altında fıkra sözcüğü geçmektedir.",
    # izinli sözcük DEĞİL / okunmayan devam
    "İYUK m.7/1 e-tebligat ile bildirilmiştir.", "İYUK m.7/1 (VUK ile birlikte) uygulanmıştır.",
    "İYUK m.7/1'in anıldığı belirtilmiştir.", "İYUK m.7’nin anıldığı belirtilmiştir.",
    "İYUK m.7/1 uyarınca (1) ihbarname ve (2) ekleri gönderilmiştir.", "VUK m.341 ve m.344",
    # numara sıralamaları ve araya giren kanun adları
    "213 ve 2577 sayılı Kanun m.7/1", "213, 2577 sayılı Kanun m.7/1", "213 VE 2577 sayılı Kanun m.7/1",
    "213 ile 2577 sayılı Kanunun 7 nci maddesi", "213 veya\n2577 sayılı İdari Yargılama Usulü Kanunu m.7/1",
    "213, 3065 ve 2577 sayılı Kanun m.7/1", "213 sayılı Kanun ve 2577 sayılı Kanun m.7/1",
    "2577 sayılı İdari Yargılama Usulü Kanunu ile Vergi Usul Kanunu m.7/1", "2577 sayılı Kanun ve Vergi Usul Kanunu m.7/1",
    "2577 sayılı Yasa ve Vergi Usul Kanunu m.7/1", "5604 sayılı Kanun hükümleri saklı kalmak üzere İYUK madde 7 uygulanmıştır",
    "GVK ve İYUK m.7/1", "GVK, İYUK m.7/1", "GVK / İYUK m.7/1", "AATUHK kapsamında ayrıca İYUK m.7/1 uyarınca",
    "Vergi Usul Kanunu ve İYUK m.7/1", "Bu Yasanın yanında İYUK m.7/1 uyarınca",
    # mükerrer / geçici / ek
    "213 sayılı Kanun mükerrer m.298", "2577 sayılı Kanun geçici madde 5", "2577 sayılı Kanunun geçici 5 inci maddesi",
    "2577 sayılı Kanun ek madde 3", "VUK mükerrer m.298", "VUK Mük. m.298", "İYUK GEÇİCİ madde 1",
):
    got = results(text)
    shown = text if len(text) < 90 else text[:40] + " … " + text[-20:]
    check(f"never 'found' (a candidate is shown; every candidate is BELIRSIZ with a reason): {shown!r}",
          len(got) >= 1 and all(status == "BL" and reasons for status, reasons, _ in got), str(got))

# ================= gerekçe ayrıntıları
for text, want in (
    ("5604 sayılı Kanun hükümleri saklı kalmak üzere İYUK madde 7 uygulanmıştır", [(G3, G4)]),
    ("VUK m.341 ve m.344", [(G4,)]),                     # ikinci maddenin kanunu yazılmamış: ilki "Belirsiz", ikincisi aday değil
    ("(1) VUK m.341; (2) KDVK m.29.", [(G4,), ()]),
    # onaysız bitişte (G4) işaret / kısaltma AYRICA "fıkra-bent anlatımı var" (G5) dedirtmez; gerçek SÖZCÜK dedirtir
    ("İYUK m.7/1 (b)", [(G4,)]), ("İYUK m.7/1 (b) bendi", [(G4, G5)]), ("İYUK m.7/1 3. f.", [(G4,)]),
    ("İYUK m.7/1 (1) numaralı ekte liste sunulmuştur.", [(G4,)]),
    ("İYUK m.7/1 dava açılır. (b) uyarınca işlem yapılır.", [(G4,)]),
    ("İYUK m.7/1 dava açılır. İkinci fıkra saklıdır.", [(G4, G5)]),
    ("İYUK m.7/1 uyarınca f. 3 esas alınır.", [(G5,)]), ("İYUK m.7/1 uyarınca işlem yapılır. Ayrıca fk.2 saklıdır.", [(G5,)]),
    ("213 sayılı Kanun mükerrer m.298", [(G6,)]),
    ("2577 sayılı Kanunun geçici 5 inci maddesi uyarınca", [(G6,)]),
    ("İYUK m.7/1 mükerrer", [(G4,)]),
    ("mükerrer İYUK m.7/1 uyarınca", [(G6,)]), ("Geçici\nİYUK m.1 uyarınca", [(G6,)]),   # kanun göstergesinden HEMEN önce
    ("Mükerrer hükümler saklıdır ve İYUK m.7/1 uyarınca", [()]),                          # ... bitişik değilse değil
    ("vergi usul kanunu ve İYUK m.7/1", [(G3,)]), ("ilgili yasa, İYUK m.7/1", [(G3,)]),  # küçük harfli kanun adı, atfa bitişik
    ("V.U.K. ve İYUK m.7/1", [(G3,)]), ("T.C. İYUK m.7/1", [(G3,)]),   # noktalı yazılmış kısaltma
    ("GVK ve İYUK m.7/1", [(G3,)]),                      # tabloda olmayan kısaltma, atfa bağlaçla bitişik
    ("AATUHK kapsamında ayrıca İYUK m.7/1 uyarınca", [(G3,)]),   # kayıttaki kısa addan bilinen kısaltma, uzakta
    ("BKK kapsamında ayrıca İYUK m.7/1 uyarınca", [()]),         # kanun OLMAYAN kaydın kısa adı kısaltma sayılmaz
    ("İYUK m.7/1 uyarınca yapılan işlem (Ek 1) ile bildirilmiştir.", [(G5,)]),
    ("İYUK m.7/1 uyarınca yapılan işlem F. Yılmaz tarafından incelenmiştir.", [(G5,)]),   # "f." kısaltması gibi okunur (güvenli yön)
    ("İYUK m.7/1 § 3", [(G4, G7)]),
    ("\ufb01kir: İYUK m.7/1 uyarınca.", [(G7,)]),        # birleşik harf (fi)
    ("İYUK m.7/1 uyarınca dava açılır. Sonra\u200b gelen konu.", [(G7,)]),   # sonraki cümlede görünmez karakter
    ("İYUK m.7/1 uyarınca dava açılır. İkinci başlık. Üçüncü başlıkta § var.", [()]),  # iki cümle sonrası bakılmaz
):
    check(f"reasons: {text!r} -> {want}", reasons_of(text) == want, str(reasons_of(text)))

# ================= onaylı bitişler: her biri (olumlu) ve yakın-ama-farklı karşılığı (olumsuz)
for text, clean in (
    ("İYUK m.7/1", True), ("İYUK m.7/1 \n", True), ("İYUK m.7/1\n\nYeni bölüm.", True),
    ("İYUK m.7/1.", True), ("İYUK m.7/1. Yeni konu.", True), ("İYUK m.7/1! Yeni konu.", True), ("İYUK m.7/1? Yeni konu.", True),
    ("İYUK m.7/1… Yeni konu.", True), ("İYUK m.7/1. 30 gün içinde cevap verilmiştir.", True),
    ("İYUK m.7/1. küçük harfle süren metin", False),          # nokta + küçük harf: bitiş DEĞİL
    ("İYUK m.7/1... Yeni konu.", True),                       # üç nokta + BÜYÜK harf: bitiş
    ("İYUK m.7/1... (b)", False), ("İYUK m.7/1… (1) numaralı ek", False), ("İYUK m.7/1!? 30 gün", False),
    ("İYUK m.7/1.” Yeni konu.", True), ("İYUK m.7/1.) Yeni konu.", True),   # kapanış işareti cümle sonu işaretinden SONRA
    ("İYUK m.7/1,. Yeni konu.", False),                        # virgülden sonra cümle sonu işareti: bitiş değil
    ("İYUK m.7/1.devam", None),                                # ".x" bitişik: aday bile değil
    ("İYUK m.7/1.(devam)", False),
    ("(İYUK m.7/1)", True), ("“İYUK m.7/1”", True), ("(İYUK m.7/1).", True), ("(İYUK m.7/1) uyarınca", True),
    ("İYUK m.7/1) (b", False),
    ("İYUK m.7/1 uyarınca", True), ("İYUK m.7/1\nuyarınca", True), ("İYUK m.7/1 UYARINCA", True), ("İYUK m.7/1 Uyarınca", True),
    ("İYUK m.7/1  uyarınca", True), ("İYUK m.7/1 uyarıncaki", False), ("İYUK m.7/1 uyarınca-b", False),
    ("İYUK m.7/1\n\nuyarınca", True),                          # boş satır: atıf orada biter (sözcüğe bakılmaz)
    ("İYUK m.7/1 dava", False), ("İYUK m.7/1 ve", False), ("İYUK m.7/1 ile birlikte", False),
    ("İYUK m.7/1, uyarınca", True), ("İYUK m.7/1; uyarınca", True), ("İYUK m.7/1,", True), ("İYUK m.7/1;\n\nYeni.", True),
    ("İYUK m.7/1, ancak", False), ("İYUK m.7/1: uyarınca", False), ("İYUK m.7/1 - uyarınca", False),
    ("İYUK m.7/1'e göre", True), ("İYUK m.7/1'in hükmü", True), ("İYUK m.7/1’nin kapsamında", True),
    ("İYUK m.7/1'deki", True), ("İYUK m.7/1'DE belirtilen", True),
    ("İYUK m.7/1'b uyarınca", False), ("İYUK m.7/1'x", False), ("İYUK m.7/1'ek uyarınca", False), ("İYUK m.7/1'e-b", False),
    ("İYUK m.7/1 ve VUK m.341", True), ("İYUK m.7/1 ile VUK m.341", True), ("İYUK m.7/1 veya VUK m.341", True),
    ("İYUK m.7/1, VUK m.341", True), ("İYUK m.7/1; VUK m.341", True), ("İYUK m.7/1 VE VUK m.341", True),
    ("İYUK m.7/1 ya da VUK m.341", False), ("İYUK m.7/1 ve ayrıca VUK m.341", False), ("İYUK m.7/1 ve (VUK m.341)", False),
    ("İYUK m.7/1 / VUK m.341", False), ("İYUK m.7/1 VUK m.341", False),
):
    found = cites(text)
    got = None if not found else (found[0].reasons == ())
    check(f"approved endings: {text!r} -> first citation clean = {clean}", got == clean, str(reasons_of(text)))

# ================= cümlenin devamı ve hemen sonraki cümle (G5); sonraki bağımsız cümledeki "(1)" atfı etkilemez
for text, want in (
    ("Dayanak: 2577 sayılı İdari Yargılama Usulü Kanunu m.7/1. (1) numaralı ekte hesap tablosu yer almaktadır.", [()]),
    ("İYUK m.7/1.\n(1) Dava açma süresi bu yazıda değerlendirilmemiştir.", [()]),
    ("İYUK m.7/1!\n(a) Ek-1", [()]),
    ("İYUK m.7/1 hükmü.\n\n(a) Ekler listesi aşağıdadır.", [()]),
    ("5604 sayılı Kanun m.1. (3) numaralı ek.", [()]),
    ("İYUK m.7/1. (1)", [()]),
    ("İYUK m.7/1. 1) Birinci ek. 2) İkinci ek.", [()]),
    ("İYUK m.7/1 uyarınca düzenlenen pdf 2 sayfadır.", [()]),            # "f" + rakam yalnız sözcük başında kısaltmadır
    ("İYUK m.7/1 uyarınca 0f3 kodlu belge eklenmiştir.", [()]),
    ("İYUK m.7/1 uyarınca Danıştay 3. Dairesinin kararı eklidir.", [()]),
    ("İYUK m.7/1 hükmü (bkz. Ek-1) uygulanmıştır. (a) Ekler aşağıdadır.", [()]),
    ("İYUK m.7/1 uyarınca (2024/5 sayılı yazı) işlem yapılmıştır.", [()]),  # "5)" bir işaret değil (bölüye bitişik)
    ("İYUK m.7/1. (b) uyarınca dava açılır.", [(G5,)]),                  # işaret + izinli devam sözcüğü
    ("İYUK m.7/1. B) hükmü ayrıca incelenir.", [(G5,)]),
    ("İYUK m.7/1. b) hükmü ayrıca incelenir.", [(G4,)]),                 # nokta + küçük harf: onaylı bitiş değil
    ("İYUK m.7/1. B uyarınca dava açılır.", [(G5,)]),
    ("İYUK m.7/1. III. hükmüne göre.", [(G5,)]),
    ("İYUK m.7/1. Bu hükmü uygulayan idare.", [()]),                     # "Bu" bir işaret değil
    ("İYUK m.7/1. (1) numaralı fıkra uyarınca.", [(G5,)]),
    ("İYUK m.7/1 uyarınca işlem yapılır. Kararın ikinci paragrafı önemlidir.", [(G5,)]),
    ("İYUK m.7/1 uyarınca işlem yapılır. Birinci başlık. İkinci başlıkta bent anılmıştır.", [()]),  # iki cümle sonrası
    ("İYUK m.7/1 uyarınca işlem (a) yapılır.", [(G5,)]),
    ("İYUK m.7/1 uyarınca işlem a) yapılır.", [(G5,)]),
    ("İYUK m.7/1 uyarınca işlem [ii] yapılır.", [(G5,)]),
    ("İYUK m.7/1 uyarınca b alt ayrımı esas alınır.", [(G5,)]),          # izinli sözcüğün HEMEN ardında tek harf
    ("İYUK m.7/1 hükmünün II numaralı ayrımı esas alınır.", [(G5,)]),    # ... ya da Roma rakamı
    ("İYUK m.7/1 uyarınca, b", [(G5,)]), ("İYUK m.7/1 uyarınca \u2013 B ayrımı", [(G5,)]),
    ("İYUK m.7/1 uyarınca “b” esas alınır.", [(G5,)]), ("İYUK m.7/1 uyarınca 'b' esas alınır.", [(G5,)]),
    ("İYUK m.7/1 uyarınca bend b esas alınır.", [(G5,)]),               # yanlış yazılmış "bent"
    ("İYUK m.7/1 uyarınca ilgili ben-\ndi esas alınır.", [(G5,)]),       # satır sonu tiresiyle bölünmüş sözcük
    ("İYUK m.7/1 uyarınca ikinci fık-\nrası esas alınır.", [(G5,)]),
    ("İYUK m.7/1 uyarınca ilgili ben" + SHY + "di esas alınır.", [(G5, G7)]),   # görünmez karakterle bölünmüş sözcük: İKİ gerekçe
    ("İYUK m.7/1 uyarınca ilgili f" + SHY + "k.2 esas alınır.", [(G5, G7)]),    # ... ve bölünmüş kısaltma
    ("İYUK m.7/1 uyarınca o tarihte işlem yapılmıştır.", [(G5,)]),       # tek harfli sözcük de böyle okunur (güvenli yön)
    ("İYUK m.7/1 uyarınca 1. ayrım esas alınır.", [(G5,)]), ("İYUK m.7/1 uyarınca 1 numaralı ayrım esas alınır.", [(G5,)]),
    ("İYUK m.7/1 uyarınca 2 nci ayrım esas alınır.", [(G5,)]), ("İYUK m.7/1 uyarınca.b", [(G5,)]),
    ("İYUK m.7/1 uyarınca 30 gün içinde dava açılır.", [()]),            # düz sayı bir sıra işareti değildir
    ("İYUK m.7/1 uyarınca 10.02.2026 tarihinde işlem yapılmıştır.", [()]),   # tarih de değildir
    ("İYUK m.7/1.\n\n(b)\n\nbendi uyarınca işlem yapılır.", [(G5,)]),   # sonraki cümle yalnız bir işaret: bir sonrakine bakılır
    ("İYUK m.7/1. (1). Bu fıkra saklıdır.", [(G5,)]),
    ("İYUK m.7/1. (1)\n\nEkler listesi aşağıdadır.", [()]),
    ("İYUK m.7/1 uyarınca bu işlem yapılmıştır.", [()]),
    ("İYUK m.7/1 uyarınca ilgili b alt ayrımı esas alınır.", [()]),      # BELGELİ SINIR: araya sözcük girince görülmez
    ("(a) İYUK m.7/1 uyarınca işlem yapılır.", [()]),                    # atıftan ÖNCEKİ yalın işaret bir alt birim değildir
    # D2: atfın KENDİ cümlesinde, atıftan ÖNCE yazılmış fıkra / bent sözcüğü de gerekçedir
    ("Birinci fıkra bakımından değil, İYUK m.7/1 uyarınca işlem yapılır.", [(G5,)]),   # kabul edilen bedel
    ("7. maddenin 1. fıkrasının (b) bendi (İYUK m.7/1) uyarınca dava açılır.", [(G5,)]),
    ("Fıkranın (b) bendi; İYUK m.8/1 kapsamında değerlendirilir.", [(G5,)]), ("(b) bendi, İYUK m.7/1", [(G5,)]),
    ("Üçüncü fıkra hükmü 5604 sayılı Kanun m.1 uyarınca uygulanır.", [(G5,)]),
    ("İYUK m.7/1'in (a) bendi ve VUK m.341 uyarınca.", [(G4, G5), (G5,)]),          # sözcük, cümledeki sonraki atfı da etkiler
    ("Önceki cümlede fıkra geçer. İYUK m.7/1 uyarınca işlem yapılır.", [()]),       # ÖNCEKİ cümledeki sözcük sayılmaz
    # D1: sonraki cümle işaret(ler)le başlıyor ve ardından izinli sözcük geliyor - işaretin her biçimi
    ("İYUK m.7/1. (b)'ye göre işlem yapılır.", [(G5,)]), ("İYUK m.7/1. (b)’ye göre dava açılır.", [(G5,)]),
    ("İYUK m.7/1. (1)'de sayılan işlemler için dava açılır.", [(G5,)]),
    ("İYUK m.7/1. (b)'de belirtilen işlemler için dava açılır.", [(G5,)]),
    ("5604 sayılı Kanun m.1. (3-a) uyarınca işlem yapılır.", [(G5,)]), ("5604 sayılı Kanun m.1. (3.a) uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. (1-b) uyarınca dava açılır.", [(G5,)]), ("İYUK m.7/1. (aa) uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. 1-b uyarınca işlem yapılır.", [(G5,)]), ("İYUK m.7/1. 1/b uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. (b), uyarınca işlem yapılır.", [(G5,)]), ("İYUK m.7/1. (b) (c) uyarınca.", [(G5,)]),
    ("İYUK m.7/1. B'ye göre işlem yapılır.", [(G5,)]), ("İYUK m.7/1\n\n(b)'ye göre işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. B - uyarınca dava açılır.", [(G5,)]), ("İYUK m.7/1. (b) \u2013 uyarınca dava açılır.", [(G5,)]),
    ("İYUK m.7/1. B1 uyarınca dava açılır.", [(G5,)]), ("İYUK m.7/1. (b1) uyarınca dava açılır.", [(G5,)]),
    ("İYUK m.7/1. 30 gün içinde dava açılır.", [()]), ("İYUK m.7/1. A4 boyutunda ek sunulmuştur.", [()]),
    ("İYUK m.7/1. (a) ve (b) uyarınca işlem yapılır.", [(G5,)]), ("İYUK m.7/1. (a) ile (b)'ye göre işlem yapılır.", [(G5,)]),
    # Roma rakamlı işaretler: her uzunlukta tek bir okunuş (1-2 harf harf seçeneğiyle, 3-4 harf Roma seçeneğiyle)
    ("İYUK m.7/1. (i) uyarınca işlem yapılır.", [(G5,)]), ("İYUK m.7/1. (ii) uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. (iii) uyarınca işlem yapılır.", [(G5,)]), ("İYUK m.7/1. (viii)'e göre işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. II. hükmüne göre işlem yapılır.", [(G5,)]), ("İYUK m.7/1. V uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. (ii) (iii) (iv) uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. (1). (b). Bu bent saklıdır.", [(G5,)]), ("İYUK m.7/1. (a) ve (b). Bu bentler saklıdır.", [(G5,)]),
    ("İYUK m.7/1. (1). (b). Ekler listesi aşağıdadır.", [()]),
    # atıftan ÖNCE yazılmış kısaltma da (onaylı bitişte) gerekçedir
    ("fık.2 gereği İYUK m.7/1 uyarınca işlem yapılır.", [(G5,)]), ("f. 3 kapsamında İYUK m.7/1 uyarınca işlem yapılır.", [(G5,)]),
    ("İYUK m.7/1. (1-b). Bu bent saklıdır.", [(G5,)]), ("İYUK m.7/1. (aa). Bu bent saklıdır.", [(G5,)]),
    ("İYUK m.7/1. 1-b. Bu bent saklıdır.", [(G5,)]),
    ("İYUK m.7/1. (1-b) numaralı ekte liste sunulmuştur.", [()]),        # işaret + izinli OLMAYAN sözcük: etkilenmez
    ("İYUK m.7/1. (b)'ye ilişkin ek sunulmuştur.", [()]),
    ("İYUK m.7/1. (1-b). Ekler listesi aşağıdadır.", [()]),
    # izinli sözcüğün hemen ardında bileşik işaret; cümlenin devamında tırnaklı işaret
    ("İYUK m.7/1 uyarınca 1-b alt ayrımı esas alınır.", [(G5,)]), ("İYUK m.7/1 uyarınca 3-5 gün içinde işlem yapılır.", [()]),
    ("İYUK m.7/1 uyarınca işlem “b” yapılır.", [(G5,)]), ("İYUK m.7/1 uyarınca işlem 'b' yapılır.", [(G5,)]),
    ("İYUK m.7/1'e göre işlem VUK'un amacına uygun yapılır.", [()]),      # kesme işaretli ekler bir işaret değildir
    # aynı sayfada iki ayrı cümle: her atıf KENDİ sonraki cümlesine göre değerlendirilir
    ("İYUK m.7/1 uyarınca işlem yapılır. İkinci fıkra saklıdır. VUK m.341 uyarınca işlem yapılır. Ekler aşağıdadır.",
     [(G5,), ()]),
    ("İYUK m.7/1 uyarınca işlem yapılır. Kısa not var. Ayrıca bent de var.", [(G5,)]),  # kuşkulu nokta ("var.") cümleyi bitirmez
):
    check(f"rest of the sentence / next sentence: {text!r} -> {want}", reasons_of(text) == want, str(reasons_of(text)))
long_tail = "İYUK m.7/1 uyarınca " + FILLER * 3 + "işlem yapılmıştır. (1) numaralı ek."
check("no distance criterion: a clean 250+ character sentence stays clean (and a '(1)' in the next sentence does not matter)",
      reasons_of(long_tail) == [()] and len(long_tail) > 250)

# ================= atıftan önce sahipsiz kanun göstergesi (G3)
for text, want in (
    ("VUK md. 341 ve 2577 sayılı Kanun m.7/1", [(), ()]),                # iki TAM atıf
    ("2577 sayılı Kanun madde 7 ve 5604 sayılı Kanun m.1", [(), ()]),
    ("10.02.2026 ve 2577 sayılı Kanun m.7/1", [()]),                     # tarih çıplak sayı değildir
    ("850.000,00 TL için 2577 sayılı Kanun m.7/1", [()]),                # tutar da değildir
    ("2025/123 sayılı yazıya karşı İYUK m.7/1", [(G3,)]),                # "sayılı" sözcüğü
    ("SNT-IHB-0001 numaralı belge ve İYUK m.7/1", [()]),                 # tireye bitişik sayı çıplak değildir
    ("99 gün içinde İYUK m.7/1", [()]), ("12345 numaralı belge için İYUK m.7/1", [()]),   # 2 ve 5 haneli sayı
    ("123 gün içinde İYUK m.7/1", [(G3,)]), ("2025 yılında İYUK m.7/1", [(G3,)]),
    ("(2025) İYUK m.7/1", [(G3,)]), ("2025, İYUK m.7/1", [(G3,)]),
    ("2025. İYUK m.7/1", [(G3,)]),                                       # sayıdan sonraki nokta kuşkuludur: cümle sürer
    ("2025 yılında tebliğ edilmiştir.\nİYUK m.7/1", [()]),               # nokta cümleyi bitirir
    ("2025 yılı\nİYUK m.7/1", [(G3,)]),                                  # nokta ile bitmeyen satır aynı cümle
    ("2025 yılında yapılan işlem. ayrıca İYUK m.7/1 uyarınca", [(G3,)]),  # nokta + küçük harf cümleyi bitirmez
    ("2025 yılında yapılan işlem. Ayrıca İYUK m.7/1 uyarınca", [()]),     # ... nokta + büyük harf bitirir
    ("2025 yılında tebliğ edilmiştir\n\nİYUK m.7/1", [()]),              # boş satır cümleyi bitirir
    ("2025 yılı\n\nİYUK m.7/1", [(G3,)]), ("Dönem: 2025\n\nİYUK m.7/1", [(G3,)]),   # ... sayıyla / kısa sözcükle biten satır hariç
    ("2577\n\n6183 sayılı Kanun m.58/1", [(G3,)]), ("6183 ile\n\n2577 sayılı Kanun m.7/1", [(G3,)]),
    ("2577!\n6183 sayılı Kanun m.58/1", [(G3,)]), ("2577 ve? 6183 sayılı Kanun m.58/1", [(G3,)]),   # "!" / "?" için de aynı
    ("2577 ve ... 6183 sayılı Kanun m.58/1", [(G3,)]), ("2577 ve… 6183 sayılı Kanun m.58/1", [(G3,)]),   # üç nokta bitirmez
    ("2577 ve . 6183 sayılı Kanun m.58/1", [(G3,)]),                     # bağlaçtan sonraki nokta kuşkuludur
    ("2577 sayılı Kanun uygulanır… Ayrıca 6183 sayılı Kanun m.58/1", [()]),          # üç nokta + büyük harf: yeni cümle
    ("2577 sayılı Kanun uygulanır. 6183 sayılı Kanun m.58/1", [()]),     # gerçek cümle sonu: önceki cümle karışmaz
    ("2577 sayılı. 6183 sayılı Kanun m.58/1", [(G3,)]), ("2577 SAYILI!\n6183 sayılı Kanun m.58/1", [(G3,)]),   # "sayılı." bitirmez
    ("kanun yolu açıktır ve İYUK m.7/1", [()]), ("Kanun yolu açıktır ve İYUK m.7/1", [(G3,)]),
    ("yasal süre içinde İYUK m.7/1", [()]), ("Yasal süre içinde İYUK m.7/1", [()]), ("Yasak kapsamında İYUK m.7/1", [()]),
    ("Yasa gereği İYUK m.7/1", [(G3,)]), ("Yasanın amacı gereği İYUK m.7/1", [(G3,)]),
    ("vuk kapsamında İYUK m.7/1", [(G3,)]), ("VUK'un amacı gereği İYUK m.7/1", [(G3,)]),
    ("KDV iadesi için İYUK m.7/1", [()]),                                # KDV bir kanun kısaltması değil; atfa bitişik de değil
    ("KDV, İYUK m.7/1", [(G3,)]), ("TC İYUK m.7/1", [(G3,)]), ("DAVA YOLU\nİYUK m.7/1", [(G3,)]),
    # D4: Anayasa, "+" ve başında sıfır olan numara
    ("Anayasa ve İYUK m.7/1 uyarınca dava açılır.", [(G3,)]), ("anayasa, İYUK m.7/1", [(G3,)]),
    ("Anayasanın amacı gereği İYUK m.7/1", [(G3,)]), ("Kânunu ve İYUK m.7/1", [(G3,)]),
    ("GVK + İYUK m.7/1 uyarınca.", [(G3,)]), ("GVK İle İYUK m.7/1 uyarınca.", [(G3,)]), ("GVK Ve İYUK m.7/1", [(G3,)]),
    ("02577 ve 6183 sayılı Kanun m.58/1 uyarınca.", [(G3,)]),
    # BELGELİ SINIRLAR (açıklamada yazılı): küçük harf karışık kısaltma, tek harf, kısaltmaya bitişik numara
    ("Gvk ve İYUK m.7/1 uyarınca.", [()]), ("A ve İYUK m.7/1 uyarınca.", [()]),
    ("No.2577 ve 6183 sayılı Kanun m.58/1 uyarınca.", [()]),
    ("DAVA YOLU:\nİYUK m.7/1", [()]),                                    # araya iki nokta giriyor: bitişik değil
    ("İYUK m.7/1 ve VUK m.341 uyarınca 2025 yılında KDVK m.29", [(), (), (G3,)]),   # aralık bir önceki atfın bittiği yerden başlar
):
    check(f"before the citation: {text!r} -> {want}", reasons_of(text) == want, str(reasons_of(text)))

# ================= KAPALILIK: sayılmamış bir yazım "temiz" olamaz (BMP'deki her karakter)
APPROVED_ALONE = set(" \t\r\f\n\u00a0)]\"”’'».!?…,;")
APPROVED_BEFORE_WORD = set(" \t\n\u00a0)]\"”’'»,;")
leaks = {"alone": [], "word": [], "mark": [], "letter": []}
for code in range(0x10000):
    if 0xD800 <= code <= 0xDFFF:
        continue
    ch = chr(code)
    for kind, text in (("alone", "İYUK m.7/1" + ch), ("word", "İYUK m.7/1" + ch + " uyarınca"),
                       ("mark", "İYUK m.7/1" + ch + "(b)"), ("letter", "İYUK m.7/1" + ch + "b")):
        for c in cites(text):
            if c.reasons:
                continue
            absorbed = c.end > len("İYUK m.7/1")          # karakter atfın PARÇASI oldu (ör. "m.7/12", "m.7/1-b")
            if kind == "alone" and not (absorbed or ch in APPROVED_ALONE):
                leaks[kind].append(code)
            elif kind == "word" and not (absorbed or ch in APPROVED_BEFORE_WORD):
                leaks[kind].append(code)
            elif kind == "mark":
                leaks[kind].append(code)
            elif kind == "letter" and not (c.bent == "b" and ch == "-"):
                leaks[kind].append(code)
check("closure: with ANY single character after the citation, the citation alone is clean only for an approved ending",
      leaks["alone"] == [], str(leaks["alone"][:10]))
check("closure: ANY single character + ' uyarınca' is clean only for an approved separator", leaks["word"] == [], str(leaks["word"][:10]))
check("closure: ANY single character + '(b)' is NEVER clean (65,000+ variants)", leaks["mark"] == [], str(leaks["mark"][:10]))
check("closure: ANY single character + 'b' is NEVER clean, except '-b' which is READ as the bent", leaks["letter"] == [], str(leaks["letter"][:10]))
check("closure control: the approved endings themselves ARE clean (the test can see a clean citation)",
      all(reasons_of("İYUK m.7/1" + ch) == [()] for ch in APPROVED_ALONE)
      and all(reasons_of("İYUK m.7/1" + ch + " uyarınca") == [()] for ch in APPROVED_BEFORE_WORD))
TOKENS = ("3. f.", "1.f", "1 f", "1-f", "III", "/ III", "<3>", "(3", "ii", "aa", "bb", "mükerrer", "mük.", "3. bend", "fkra 1",
          "bnt. a", "alt bent", "b alt ayrımı", "numaralı", "1", "12", "a", "A", "(a)", "a)", "[a]", "{a}", "‘a’", "\"a\"",
          "a’ya", "ve m.8/1", "ile m.8", "- b", "\u2013 b", ": b", "§ 3", "f.1", "fk. 2", "1 inci", "birinci", "İlk", "Son",
          "ek", "geçici", "vd.", "vb.", "bkz.", "sayılı", "Kanun", "hüküm", "hükmünce", "uyarınc", "kapsam", "Uyar")
for separator in (" ", "\n", ", ", "; ", "'in ", ") ", "” "):
    bad = [token for token in TOKENS if any(not c.reasons for c in cites("İYUK m.7/1" + separator + token + " uyarınca dava açılır."))]
    check(f"closure: after {separator!r}, none of {len(TOKENS)} unapproved tokens leaves the citation clean", bad == [], str(bad))
for word in L.ALLOWED_NEXT_WORDS:
    check(f"closure control: the approved word {word!r} keeps the citation clean, its near-miss does not",
          reasons_of("İYUK m.7/1 " + word + " işlem yapılır.") == [()] and reasons_of("İYUK m.7/1 " + word + "x işlem yapılır.") == [(G4,)]
          and reasons_of("İYUK m.7/1 x" + word + " işlem yapılır.") == [(G4,)])
for suffix in L.CASE_SUFFIXES:
    check(f"closure control: the approved case suffix {suffix!r} keeps the citation clean, a longer one does not",
          reasons_of("İYUK m.7/1'" + suffix + " göre") == [()] and reasons_of("İYUK m.7/1'" + suffix + "z göre") == [(G4,)])
check("the two closed lists have the approved sizes (31 words, 32 suffixes) and no duplicates",
      len(L.ALLOWED_NEXT_WORDS) == len(set(L.ALLOWED_NEXT_WORDS)) == 31 and len(L.CASE_SUFFIXES) == len(set(L.CASE_SUFFIXES)) == 32)
ORPHANS = ("2577", "213", "2577 sayılı", "2577 sayılı Kanun", "2577 sayılı Kanunun", "VUK", "İYUK", "IYUK", "AATUHK", "KDVK'nın",
           "Vergi Usul Kanunu", "Gelir Vergisi Yasası", "(2577)", "2577 sayılı İdari Yargılama Usulü Kanunu")
LINKS = (" ", " ve ", " ya da ", " veya ", " veyahut ", " yahut ", " ile ", ", ", "; ", " - ", " \u2013 ", " — ", " & ", " / ",
         " ve/veya ", "\n", " ve\n", " ve ayrıca ", " yanında ", " (", ": ", " ile birlikte ", " hükümleri saklı kalmak üzere ",
         " ... ", "… ", " ve ... ", "... ", " ve . ")
bad = [(orphan, link) for orphan in ORPHANS for link in LINKS
       if any(not c.reasons for c in cites(orphan + link + "6183 sayılı Kanun m.58/1 uyarınca."))]
check(f"closure (before): {len(ORPHANS)} ownerless law designators x {len(LINKS)} links -> the following citation is never clean",
      bad == [], str(bad[:5]))
bad = [(orphan, link) for orphan in ("GVK", "KVK'nın", "ÖTVK", "HMK") for link in (" ", " ve ", ", ", " / ", " - ", " & ", " ya da ", "\n", " ve\n")
       if any(not c.reasons for c in cites(orphan + link + "İYUK m.7/1 uyarınca."))]
check("closure (before): an UNKNOWN all-capital abbreviation glued to the citation by a connector never leaves it clean", bad == [], str(bad[:5]))
check("documented limit: an unknown abbreviation farther away, with another word in between, is not seen",
      reasons_of("GVK yanında İYUK m.7/1 uyarınca.") == [()])

# ================= süre: yoğun atıflı sayfa karesel DEĞİL (sınır kaldırılarak ölçülür)
import time  # noqa: E402

old_cap = L.MAX_CITATIONS
L.MAX_CITATIONS = 10 ** 9
try:
    dense = "İYUK m.7/1 " * 9090 + ". 1 " + "x" * 100000
    started = time.perf_counter()
    dense_count = len(cites(dense))
    elapsed = time.perf_counter() - started
finally:
    L.MAX_CITATIONS = old_cap
check("run time: 9090 citations sharing one 100,000-character next sentence (200,000 characters) take well under 8 s "
      "(the previous quadratic scan took about 30 s)", dense_count == 9090 and elapsed < 8.0, f"{elapsed:.2f} s")
slow = []
# (büyük harf: nokta + küçük harf cümleyi bitirmez, o zaman "sonraki cümle" hiç başlamaz ve desen sınanmaz)
for shape, per_mark in (("(ii) ", 1), ("(vi) ", 1), ("(iii) ", 1), ("V ", 1), ("I. ", 1), ("V, ", 1), ("II ", 1),
                        ("(a) ve ", 1), ("(i)(v)", 2), ("'ii' ", 1), ("(1b) ", 1)):
    for tail in ("x", "uyarınca"):
        # önce 16 işaret (doğrusal: ~0,3 ms; üstel geri izlemede ~100 ms): üstel büyüme varsa test kendisi takılmaz
        for count, limit in ((16 // per_mark, 0.03), (2000, 1.0)):
            page = "İYUK m.7/1. " + shape * count + tail
            started = time.perf_counter()
            cites(page)
            elapsed = time.perf_counter() - started
            if elapsed > limit:
                slow.append((shape, tail, count, round(elapsed, 2)))
                break
check("run time: a next sentence of 2,000 marks (Roman numerals, letters, joined marks) is read in well under 1 s each "
      "(overlapping alternatives made this exponential: 20 marks already took 2 s)", slow == [], str(slow))
check("a page with more candidates than the cap is refused with the closed code before any context scan",
      code_of(cites, "İYUK m.7/1 " * (L.MAX_CITATIONS + 1)) == L.LEGAL_ERROR_CODE and len(cites("İYUK m.7/1 " * L.MAX_CITATIONS)) == L.MAX_CITATIONS)
check("the fold used for comparisons never changes the length of a text (positions stay valid), for every BMP character",
      all(len(L._fold(chr(code))) == 1 for code in range(0x10000) if not 0xD800 <= code <= 0xDFFF))

check("a prefix table with a malformed key -> DAYANAK_DENETIMI_BASARISIZ",
      code_of(L.build_recognizer, {"vuk!": "x"}) == L.LEGAL_ERROR_CODE
      and code_of(L.build_recognizer, {}) == L.LEGAL_ERROR_CODE)
err = L.LegalCheckError()
check("LegalCheckError is a DemoError whose message is ONLY the closed code",
      isinstance(err, S.DemoError) and err.code == "DAYANAK_DENETIMI_BASARISIZ" and str(err) == "DAYANAK_DENETIMI_BASARISIZ")

# ================= sentetik vaka (gerçek P1 hattı; enjekte çıkarıcı)
CIT_2577 = "2577 sayılı İdari Yargılama Usulü Kanunu m.7/1"
TEXTS = {
    "ihbarname.pdf": (
        "SAYFA-BIR\nDava yolu: " + CIT_2577 + " hükmüne bakınız.\nAyrıca İYUK m.7 uyarınca işlem yapılmıştır.\n"
        "Benzer: 7777 sayılı Çift Kayıtlı Kanun m.3 ve 5604 sayılı Kanun m.1.\n"
        "Dipnot: ilgili mevzuat hükümleri (bkz. Tebliğ B-12).\f"
        "SAYFA-IKI\nDayanak: 213 sayılı Vergi Usul Kanunu m.341 ve 3065 sayılı Katma Değer Vergisi Kanunu\nm.29.\n"
        "Tekrar: " + CIT_2577 + " hükmü; yine " + CIT_2577 + ".\f"),
    "tebligat.pdf": "Tebliğ tarihi: 10.02.2026\nKısaltma: VUK m.341\f",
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
         "title": "İhbarname (sentetik)", "declared_page_count": 2},
        {"doc_id": "tebligat_001", "file_name": "tebligat.pdf", "document_type": "teblig_mazbatasi",
         "title": "Tebliğ mazbatası (sentetik)", "declared_page_count": 1},
        {"doc_id": "ek_001", "file_name": "vir.pdf", "document_type": "vergi_inceleme_raporu",
         "title": "Vergi inceleme raporu (Ek-1, sentetik)", "declared_page_count": 2},
    ],
    "bulgular": [
        finding("f_dayanak", "ihbarname_001", 2,
                "213 sayılı Vergi Usul Kanunu m.341 ve 3065 sayılı Katma Değer Vergisi Kanunu m.29.",
                "legal_reference", "Dayanak atfı (örnek)", values=REF("m.341", "m.29")),
        finding("f_avukat", "ihbarname_001", 1, "Ayrıca İYUK m.7 uyarınca işlem yapılmıştır.", "legal_reference",
                "Avukatın girdiği dayanak", origin="avukat", values=REF("m.7")),
        finding("f_dipnot", "ihbarname_001", 1, "ilgili mevzuat hükümleri (bkz. Tebliğ B-12)", "legal_reference",
                "Tanınmayan biçimde dayanak", values=REF("B-12")),
        finding("f_diger", "ihbarname_001", 1, "Dava yolu: " + CIT_2577 + " hükmüne bakınız.", "other",
                "Dayanak olmayan bulgu (atıf içerir)"),
        finding("f_kismi", "ihbarname_001", 2, "Usulü Kanunu m.7/1 hükmü; yine", "other", "Atfı yalnız KISMEN kapsayan alıntı"),
        finding("f_yanlis", "ihbarname_001", 1, "213 sayılı Vergi Usul Kanunu m.341", "legal_reference",
                "Yanlış sayfaya girilmiş dayanak", values=REF("m.341")),
        finding("f_tarih", "tebligat_001", 1, "Tebliğ tarihi: 10.02.2026", "date_fact", "Tebliğ tarihi",
                values=[{"value_type": "date", "label": "Tarih", "value": "2026-02-10"}]),
    ],
    "eksik_atiflar": [],
}

TMP = Path(tempfile.mkdtemp(prefix="vergi_p2_legal_"))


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
    "formal": {"result": "neutral"}, "applicability": {"result": "neutral"},
}
NOT_FOUND = {"finding_status": "not_found", "resolved_provision_ids": [], "selected_provision": None,
             "formal": None, "applicability": None}
DOCUMENTS = {
    "kanun_2577": {"document_id": "kanun_2577", "kanun_no": "2577", "title": "İdari Yargılama Usulü Kanunu",
                   "short_title": "2577 sayılı İYUK"},
    "kanun_5604": {"document_id": "kanun_5604", "kanun_no": "5604", "short_title": "5604 sayılı Kanun"},
    "kanun_7777_a": {"document_id": "kanun_7777_a", "kanun_no": "7777", "short_title": "7777 (a)"},
    "kanun_7777_b": {"document_id": "kanun_7777_b", "kanun_no": "7777", "short_title": "7777 (b)"},
    "bkk_x": {"document_id": "bkk_x", "kanun_no": None, "short_title": "BKK"},
}
DIGEST = {"provisions_sha256": "a" * 64, "documents_sha256": "b" * 64}


def make_engine(*, resolve=None, calls=None, issue_rule=None, finalize=None, digest=None, documents=None, prefixes=None):
    calls = calls if calls is not None else []

    def default_resolve(document_id, madde, fikra, bent):
        calls.append((document_id, madde, fikra, bent))
        if (document_id, madde, fikra, bent) == ("kanun_2577", "7", "1", None):
            return copy.deepcopy(FOUND_RESULT)
        if document_id == "kanun_5604":
            return dict(NOT_FOUND, finding_status="version_conflict")
        return dict(NOT_FOUND)

    return L.LegalEngine(
        resolve=resolve or default_resolve,
        documents_index=dict(documents if documents is not None else DOCUMENTS),
        prefix_table=dict(prefixes if prefixes is not None else PREFIXES),
        issue_rule=issue_rule or issue_spotting_policy.apply_rule_legal_reference_fact,
        finalize=finalize or issue_spotting_policy.finalize_candidates,
        versions={"issue_policy": "1", "research_policy": "1"},
        digest=digest or (lambda: dict(DIGEST)),
    )


# ================= yazılan kanun adı <-> kayıttaki ad (yanlış kanuna bağlama)
NAME_DOCUMENTS = dict(
    DOCUMENTS,
    kanun_5604={"document_id": "kanun_5604", "kanun_no": "5604", "title": "Malî Tatil İhdas Edilmesi Hakkında Kanun",
                "short_title": "5604 sayılı Mali Tatil Kanunu"},
    kanun_8888={"document_id": "kanun_8888", "kanun_no": "8888", "title": "Örnek Kanunu",
                "short_title": "7000 sayılı Başka Örnek Kanunu"},
    kanun_9999={"document_id": "kanun_9999", "kanun_no": "9999", "title": None, "short_title": "9999 sayılı XYZ"},
)


def looked_up(text):
    """Tek atıflı metin: (durum, hüküm kimliği, kanun kimliği, kayıttaki ad, çözümleyiciye giden çağrılar)."""
    name_calls = []
    name_engine = make_engine(calls=name_calls, documents=NAME_DOCUMENTS)
    raw = one(text)
    if raw is None:
        return None
    result = L._lookup(name_engine, raw)
    return result["status"], result["provision_id"], result["document_id"], result["law_title"], name_calls


for text in (
    "2577 sayılı İYUK İle Vergi Usul Kanunu m.7/1",
    "2577 sayılı İYUK VE Vergi Usul Kanunu m.7/1",
    "2577 sayılı İdari Yargılama Usulü KANUNU Vergi Usul Kanunu m.7/1",
    "2577 sayılı İdari Yargılama Usulü Kanunu Vergi Usul Kanunu m.7/1",
    "2577 sayılı Yasa Gelir Vergisi Kanunu m.7/1",
    "2577 sayılı Kanun Vergi Usul Kanunu m.7/1",
    "2577 sayılı Vergi Usul Kanunu m.7/1",
    "2577 sayılı Vergi Usul\nKanunu m.7/1",                       # satır sonuna bölünmüş yabancı ad
    "2577\u00a0sayılı\u00a0Gelir\u00a0Vergisi\u00a0Kanunu\u00a0m.7/1",  # bölünemez boşluklu yabancı ad
    "2577 sayılı Yargılama Usulü Kanunu m.7/1",                   # adın yalnız SONU kayıttaki adla aynı
    "2577 sayılı İdari Yargılama Kanunu m.7/1",                   # eksik sözcük
    "2577 sayılı İdari Yargılama Usulü Hakkında Kanun m.7/1",     # fazla sözcük
    "2577 sayılı Idari Yargılama Usulü Kanunu m.7/1",             # noktasız büyük I: başka harf
    "2577 sayılı İdari-Yargılama Usulü Kanunu m.7/1",
    "2577 sayılı İYUK Kanunu m.7/1",                              # kısa ad "2577 sayılı İYUK" bir kanun ADI değil
):
    got = looked_up(text)
    check(f"H-1: registered number + a DIFFERENT written name -> BELIRSIZ, no provision, resolver NOT called: {text!r}",
          got == (L.STATUS_AMBIGUOUS, None, "kanun_2577", "2577 sayılı İYUK", []), str(got))
for text in (
    "2577 sayılı İdari Yargılama Usulü Kanunu m.7/1",
    "2577 sayılı İdari Yargılama\nUsulü Kanunu m.7/1",            # ad satır sonuna bölünmüş
    "2577 sayılı İdari\u00a0Yargılama Usulü Kanunu m.7/1",
    "2577 sayılı İDARİ YARGILAMA USULÜ Kanunu m.7/1",             # büyük harfle yazılmış AYNI ad
    "2577 sayılı İdari Yargılama Usulü Kanununun m.7/1",
    "2577 sayılı İdari Yargılama Usulü Kanunu'nun m.7/1",
    "2577 sayılı Kanun m.7/1",                                    # ad yazılmamış
    "2577 sayılı Kanunun m.7/1",
):
    got = looked_up(text)
    check(f"H-1: registered number + the registered name (or no name) is looked up and found: {text!r}",
          got == (L.STATUS_FOUND, "kanun_2577_m7_f1", "kanun_2577", "2577 sayılı İYUK", [("kanun_2577", "7", "1", None)]),
          str(got))
for text in (
    "5604 sayılı Malî Tatil İhdas Edilmesi Hakkında Kanun m.1",   # "title" ile aynı
    "5604 sayılı Mali Tatil İhdas Edilmesi Hakkında Kanun m.1",   # şapkasız yazım aynı ad sayılır
    "5604 sayılı Mali Tatil Kanunu m.1",                          # "short_title" (numarası AYNI) ile aynı
):
    got = looked_up(text)
    check(f"H-1: both register names (title; short_title without its own number) are accepted: {text!r}",
          got is not None and got[0] == L.STATUS_AMBIGUOUS and got[4] == [("kanun_5604", "1", None, None)], str(got))
got = looked_up("8888 sayılı Başka Örnek Kanunu m.1")
check("H-1: a short_title that starts with ANOTHER law number is not used as this law's name -> BELIRSIZ, resolver not called",
      got == (L.STATUS_AMBIGUOUS, None, "kanun_8888", "7000 sayılı Başka Örnek Kanunu", []), str(got))
got = looked_up("8888 sayılı Örnek Kanunu m.1")
check("H-1: ... while that law's own title is accepted (control: resolver called, MADDE_KAYDI_YOK)",
      got is not None and got[0] == L.STATUS_NO_PROVISION and got[4] == [("kanun_8888", "1", None, None)], str(got))
got = looked_up("9999 sayılı Herhangi Kanunu m.1")
check("H-1: a registered law WITHOUT a usable name cannot confirm any written name -> BELIRSIZ, resolver not called",
      got is not None and got[:3] == (L.STATUS_AMBIGUOUS, None, "kanun_9999") and got[4] == [], str(got))
got = looked_up("9999 sayılı Kanun m.1")
check("H-1: ... and is looked up normally when no name is written", got is not None and got[0] == L.STATUS_NO_PROVISION
      and got[4] == [("kanun_9999", "1", None, None)], str(got))
for text in (
    "213 sayılı VUK İle İdari Yargılama Usulü Kanunu m.7/1",
    "213 sayılı Vergi Usul Kanunu İdari Yargılama Usulü Kanunu m.7/1",
    "213 sayılı Vergi Usul Yasası İdari Yargılama Usulü Kanunu m.7/1",
    "375 sayılı KHK'nın Kanunlaşması Hakkında Kanun m.7",
):
    got = looked_up(text)
    check(f"H-1: UNregistered number + a name with a connector / second law word -> BELIRSIZ (never tied to that number): {text!r}",
          got == (L.STATUS_AMBIGUOUS, None, None, None, []), str(got))
for text, want in (
    ("2577 sayılı Vergi Usul Kanunu m.7/1", (G1,)),
    ("2577 sayılı İdare Yargılama Usulü Kanunu m.7/1", (G1,)),      # L-4: tek harf farkı da ad farkıdır
    ("2577 sayılı İdari Yargılamalar Usulü Kanunu m.7/1", (G1,)),   # L-4: aynı önekle başlayan başka sözcük
    ("2577 sayılı İdr Yrg Usl Kanunu m.7/1", (G1,)),                # L-4: kısaltılmış sözcükler
    ("2577 sayılı İdari Yargılama Usulü Kanunu m.7/1", ()),
    ("213 sayılı VUK İle İdari Yargılama Usulü Kanunu m.7/1", (G8,)),
    ("5510 sayılı Sosyal Sigortalar ve Genel Sağlık Sigortası Kanunu m.7", (G8,)),   # adında "ve" olan, kayıtsız kanun
    ("5510 sayılı Sosyal Güvenlik Kanunu m.7", ()),
    ("7777 sayılı Çift Kayıtlı Kanun m.3", (G9,)),                  # aynı numaralı iki kayıt
    ("6183 sayılı İYUK m.7/1", (G2,)), ("213 sayılı İYUK m.7/1", (G2,)), ("2577 sayılı VUK m.7/1", (G2,)),
    ("7777 sayılı İYUK m.7/1", (G9,)),                              # numara belirsizse çelişki aranmaz: belirsiz
    ("2577 sayılı İYUK m.7/1", ()), ("213 sayılı VUK m.341", ()),
):
    raw = one(text)
    looked = L._lookup(make_engine(documents=NAME_DOCUMENTS), raw) if raw is not None else None
    check(f"law identity reasons: {text!r} -> {want}", looked is not None and looked["reasons"] == want
          and (looked["status"] == L.STATUS_AMBIGUOUS) == bool(want), str(looked))
got = looked_up("2577 sayılı İYUK m.7/1")
check("number + abbreviation naming the SAME registered law is looked up once and found",
      got == (L.STATUS_FOUND, "kanun_2577_m7_f1", "kanun_2577", "2577 sayılı İYUK", [("kanun_2577", "7", "1", None)]), str(got))
got = looked_up("6183 sayılı İYUK m.7/1")
check("number + abbreviation naming DIFFERENT laws: BELIRSIZ, no law shown, resolver NOT called",
      got == (L.STATUS_AMBIGUOUS, None, None, None, []), str(got))
got = looked_up("213 sayılı VUK m.341")
check("number + abbreviation both OUTSIDE the register: KANUN_KAYDI_YOK, resolver NOT called",
      got == (L.STATUS_NO_LAW, None, None, None, []), str(got))
got = looked_up("213 sayılı Vergi Usul Kanunu m.341")
check("H-1: unregistered number + a plain name stays KANUN_KAYDI_YOK (control; resolver not called)",
      got == (L.STATUS_NO_LAW, None, None, None, []), str(got))


try:
    root, case_dir = build_case("kok_1")
    data = P.load_report_data(case_dir)
    record_before = copy.deepcopy(data.record)
    calls = []
    try:
        analysis = L.analyze(case_dir, data, make_engine(calls=calls))
    except Exception as error:  # motor sözleşmesi bozulursa çökme değil, ADLI başarısızlık
        analysis = None
        check("the main analysis of the synthetic case completes (no closed-code refusal, no crash)", False, repr(error))
        shutil.rmtree(TMP, ignore_errors=True)
        summarize_and_exit()
    check("the main analysis of the synthetic case completes (no closed-code refusal, no crash)", analysis is not None)
    by_id = {c.cit_id: c for c in analysis.citations}

    # ================= atıflar: sayfa kapsamı, sıra, kimlik
    check("9 citations are found across the pages, in document/page/reading order, with stable ids",
          [c.cit_id for c in analysis.citations] == [
              "k_ihbarname_001_s1_1", "k_ihbarname_001_s1_2", "k_ihbarname_001_s1_3", "k_ihbarname_001_s1_4",
              "k_ihbarname_001_s2_1", "k_ihbarname_001_s2_2", "k_ihbarname_001_s2_3", "k_ihbarname_001_s2_4",
              "k_tebligat_001_s1_1"], str([c.cit_id for c in analysis.citations]))
    check("every citation's span is inside ITS OWN page text and the collapsed span text equals the shown text",
          all(" ".join(data.pages_by_doc[c.doc_id][c.page - 1][c.start:c.end].split()) == c.text for c in analysis.citations))
    check("the page-2 citations carry page 2 and the page-1 citations page 1 (no 'first match in the document')",
          by_id["k_ihbarname_001_s1_1"].page == 1 and by_id["k_ihbarname_001_s2_3"].page == 2
          and by_id["k_ihbarname_001_s1_1"].text == by_id["k_ihbarname_001_s2_3"].text == CIT_2577)
    check("the same citation written twice on page 2 is two rows; the second starts after the first ends",
          by_id["k_ihbarname_001_s2_3"].end <= by_id["k_ihbarname_001_s2_4"].start)
    check("the line-wrapped citation on page 2 is found (span contains the line break)",
          "\n" in data.pages_by_doc["ihbarname_001"][1][by_id["k_ihbarname_001_s2_2"].start:by_id["k_ihbarname_001_s2_2"].end]
          and by_id["k_ihbarname_001_s2_2"].madde == "29")

    # ================= kayıt durumu
    found = by_id["k_ihbarname_001_s1_1"]
    check("registered provision: KAYITTA_BULUNDU with the provision id, the record's locator, law title and record state",
          found.status == L.STATUS_FOUND and found.provision_id == "kanun_2577_m7_f1"
          and found.provision_locator == ("7", "1", None) and found.law_title == "2577 sayılı İYUK"
          and found.document_id == "kanun_2577" and found.record_state == "verified")
    no_fikra = by_id["k_ihbarname_001_s1_2"]
    check("P2-7: 'İYUK m.7' (no paragraph) -> MADDE_KAYDI_YOK; fikra stays None; the law is shown as registered",
          no_fikra.status == L.STATUS_NO_PROVISION and no_fikra.fikra is None and no_fikra.provision_id is None
          and no_fikra.document_id == "kanun_2577")
    check("P2-7: the resolver was asked with fikra=None for 'm.7' (the software never picks a paragraph)",
          ("kanun_2577", "7", None, None) in calls and calls.count(("kanun_2577", "7", "1", None)) == 3)
    check("a law number that is NOT in the law register -> KANUN_KAYDI_YOK, and the resolver is NOT called for it",
          by_id["k_ihbarname_001_s2_1"].status == L.STATUS_NO_LAW and by_id["k_ihbarname_001_s2_2"].status == L.STATUS_NO_LAW
          and by_id["k_ihbarname_001_s2_1"].document_id is None
          and not [c for c in calls if c[1] in ("341", "29") and c[0] not in ("kanun_213",)])
    check("an abbreviation whose law is not registered -> KANUN_KAYDI_YOK (resolver asked once with the table's id)",
          by_id["k_tebligat_001_s1_1"].status == L.STATUS_NO_LAW and by_id["k_tebligat_001_s1_1"].abbreviation == "VUK"
          and calls.count(("kanun_213", "341", None, None)) == 1)
    check("a law number registered TWICE -> BELIRSIZ, and the resolver is NOT called",
          by_id["k_ihbarname_001_s1_3"].status == L.STATUS_AMBIGUOUS and not [c for c in calls if c[0].startswith("kanun_7777")])
    check("a non-resolved engine status other than not_found (version_conflict) -> BELIRSIZ",
          by_id["k_ihbarname_001_s1_4"].status == L.STATUS_AMBIGUOUS and by_id["k_ihbarname_001_s1_4"].provision_id is None)
    check("every status is one of the four closed values", all(c.status in L.STATUS_VALUES for c in analysis.citations))
    check("every BELIRSIZ citation carries its closed reason codes and no other citation carries any",
          {c.cit_id: c.reasons for c in analysis.citations if c.reasons}
          == {"k_ihbarname_001_s1_3": (G9,), "k_ihbarname_001_s1_4": (G9,)}
          and all((c.status == L.STATUS_AMBIGUOUS) == bool(c.reasons) for c in analysis.citations))
    original_lookup = L._lookup
    L._lookup = lambda engine, raw: dict(original_lookup(engine, raw), status=L.STATUS_AMBIGUOUS, reasons=())
    try:
        no_reason = code_of(L.analyze, case_dir, data, make_engine())
    finally:
        L._lookup = original_lookup
    check("a BELIRSIZ result WITHOUT a reason is refused with the closed code (it is never shown unexplained)",
          no_reason == L.LEGAL_ERROR_CODE)
    L._lookup = lambda engine, raw: dict(original_lookup(engine, raw), reasons=(G4,))
    try:
        stray_reason = code_of(L.analyze, case_dir, data, make_engine())
    finally:
        L._lookup = original_lookup
    check("a reason on a result that is NOT BELIRSIZ is refused with the closed code", stray_reason == L.LEGAL_ERROR_CODE)

    # ================= bağlama
    check("a finding whose excerpt CONTAINS citations is linked to them (two citations of f_dayanak on page 2)",
          by_id["k_ihbarname_001_s2_1"].linked_fact_ids == ("f_dayanak",) and by_id["k_ihbarname_001_s2_2"].linked_fact_ids == ("f_dayanak",))
    check("a non-legal finding containing a citation is linked too (f_diger -> page-1 citation)",
          by_id["k_ihbarname_001_s1_1"].linked_fact_ids == ("f_diger",))
    check("a finding that covers a citation only PARTLY is not linked; citations without a finding have no link",
          by_id["k_ihbarname_001_s2_3"].linked_fact_ids == () and by_id["k_ihbarname_001_s2_4"].linked_fact_ids == ()
          and by_id["k_tebligat_001_s1_1"].linked_fact_ids == ())
    check("the same citation text on page 1 is NOT linked to a page-2 finding (page-scoped linking)",
          "f_dayanak" not in by_id["k_ihbarname_001_s1_1"].linked_fact_ids)

    # ================= mesele adayları (Row 9 R4)
    check("P2-5: one candidate per WRITTEN legal_reference finding, in fact order (f_dayanak, f_avukat, f_dipnot)",
          [(i.issue_id, i.source_fact_id) for i in analysis.issues] == [
              ("issue_001", "f_dayanak"), ("issue_002", "f_avukat"), ("issue_003", "f_dipnot")])
    check("P2-5: every candidate carries the Row 9 rule id and the rule's own title",
          all(i.rule_id == issue_spotting_policy.RULE_LEGAL_REFERENCE_FACT and i.title for i in analysis.issues))
    check("the unmatched legal finding (f_yanlis, not in the fact record) and non-legal findings get NO candidate",
          not [i for i in analysis.issues if i.source_fact_id in ("f_yanlis", "f_diger", "f_kismi", "f_tarih")])
    check("each candidate is linked to the citations of its own finding",
          analysis.issues[0].citation_ids == ("k_ihbarname_001_s2_1", "k_ihbarname_001_s2_2")
          and analysis.issues[1].citation_ids == ("k_ihbarname_001_s1_2",) and analysis.issues[2].citation_ids == ())
    check("P2-6: the legal finding with no recognizable citation is listed (not dropped)", analysis.unparsed_fact_ids == ("f_dipnot",))
    spy = []

    def spy_rule(fact_index):
        spy.append(sorted(fact_index))
        return issue_spotting_policy.apply_rule_legal_reference_fact(fact_index)

    L.analyze(case_dir, data, make_engine(issue_rule=spy_rule))
    check("P2-5: the Row 9 rule function is really CALLED, once, with the whole written fact index (6 facts)",
          len(spy) == 1 and spy[0] == sorted(["f_dayanak", "f_avukat", "f_dipnot", "f_diger", "f_kismi", "f_tarih"]))

    # ================= etiketler / değişmezlik
    check("P2-4: the analysis does not change the P1 result record (preparer labels included)", data.record == record_before)
    check("P2-4: the linked findings keep their own origin in the record (ornek / avukat)",
          {f["fact_id"]: f["origin"] for f in data.record["findings"]}["f_dayanak"] == "ornek"
          and {f["fact_id"]: f["origin"] for f in data.record["findings"]}["f_avukat"] == "avukat")
    check("P2-13: the analysis is deterministic", L.analyze(case_dir, data, make_engine()) == analysis)
    check("the engine info carries both register digests, both versions, the recognizer version and the abbreviations",
          analysis.engine_info == {"provisions_sha256": "a" * 64, "documents_sha256": "b" * 64, "issue_policy": "1",
                                   "research_policy": "1", "recognizer": L.RECOGNIZER_VERSION,
                                   "abbreviations": ("IYUK", "KDVK", "VUK")})
    check("summary counts: 3 candidates, 9 citations, 3 found in the register, 2 BELIRSIZ",
          L.summary_counts(analysis) == {"issues": 3, "citations": 9, "citations_found": 3, "citations_ambiguous": 2})
    files_before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    L.analyze(case_dir, data, make_engine())
    check("P2-11: the analysis writes NOTHING (demo root byte-identical, no new file)",
          files_before == {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()})

    # ================= fail-closed: motor
    def analyze_code(**kwargs):
        return code_of(L.analyze, case_dir, data, make_engine(**kwargs))

    def boom(*args, **kwargs):
        raise RuntimeError("GİZLİ içerik")

    CODE = L.LEGAL_ERROR_CODE
    check("P2-8: a resolver that raises -> closed code", analyze_code(resolve=boom) == CODE)
    check("P2-8: a resolver returning a non-dict -> closed code", analyze_code(resolve=lambda *a: "not_found") == CODE)
    check("P2-8: a resolver result without finding_status -> closed code",
          analyze_code(resolve=lambda *a: {"resolved_provision_ids": []}) == CODE)
    check("P2-8: a resolver result whose id list is not a list -> closed code",
          analyze_code(resolve=lambda *a: {"finding_status": "not_found", "resolved_provision_ids": None}) == CODE)
    check("P2-8: 'resolved' with NO provision id -> closed code (never shown as found)",
          analyze_code(resolve=lambda *a: dict(copy.deepcopy(FOUND_RESULT), resolved_provision_ids=[])) == CODE)
    check("P2-8: 'resolved' without the selected record -> closed code",
          analyze_code(resolve=lambda *a: dict(copy.deepcopy(FOUND_RESULT), selected_provision=None)) == CODE)
    check("P2-8: 'resolved' for a law that is NOT in the law register (VUK) -> closed code (inconsistent registers)",
          analyze_code(resolve=lambda d, m, f, b: copy.deepcopy(FOUND_RESULT) if d == "kanun_213" else dict(NOT_FOUND)) == CODE)
    two_ids = L.analyze(case_dir, data, make_engine(resolve=lambda d, m, f, b: dict(
        copy.deepcopy(FOUND_RESULT), resolved_provision_ids=["p_a", "p_b"]) if (d, f) == ("kanun_2577", "1") else dict(NOT_FOUND)))
    check("'resolved' with TWO different provision ids -> BELIRSIZ (never one picked silently)",
          {c.cit_id: c for c in two_ids.citations}["k_ihbarname_001_s1_1"].status == L.STATUS_AMBIGUOUS)
    def first_status(resolve):
        """Sayfa 1'deki ilk atfın (2577 m.7/1) durumu; kapalı kodla ret olursa 'RET:<kod>'."""
        try:
            result = L.analyze(case_dir, data, make_engine(resolve=resolve))
        except S.DemoError as error:
            return "RET:" + error.code
        return {c.cit_id: c for c in result.citations}["k_ihbarname_001_s1_1"].status

    check("an UNKNOWN engine status is shown as BELIRSIZ (never as found)",
          first_status(lambda *a: dict(NOT_FOUND, finding_status="yeni_bilinmeyen_durum")) == L.STATUS_AMBIGUOUS)
    check("a NON-resolved status that still carries a provision id and a record (version_conflict) is BELIRSIZ, never 'found'",
          first_status(lambda *a: dict(copy.deepcopy(FOUND_RESULT), finding_status="version_conflict")) == L.STATUS_AMBIGUOUS)
    def bent_page_status(page_one_line, resolve):
        """Tek atıflı sentetik vaka: atfın durumu ve çözümleyiciye giden çağrılar."""
        spec_b = copy.deepcopy(SPEC_RAW)
        spec_b["demo_id"] = "demo_bent_%d" % len(list(TMP.glob("kok_bent_*")))
        spec_b["bulgular"] = [SPEC_RAW["bulgular"][-1]]
        texts_b = {"ihbarname.pdf": page_one_line + "\fİki\f", "tebligat.pdf": "Tebliğ tarihi: 10.02.2026\f", "vir.pdf": "A\fB\f"}
        root_b, case_b = build_case("kok_bent_%d" % len(list(TMP.glob("kok_bent_*"))), spec_b, texts_b)
        seen = []

        def spy(document_id, madde, fikra, bent):
            seen.append((document_id, madde, fikra, bent))
            return resolve(document_id, madde, fikra, bent)

        result = L.analyze(case_b, P.load_report_data(case_b), make_engine(resolve=spy))
        return [(c.status, c.provision_id, c.fikra, c.bent) for c in result.citations], seen

    parent_only = lambda d, m, f, b: copy.deepcopy(FOUND_RESULT)  # noqa: E731 - kayıt yalnız m.7/1'i (bentsiz) tutuyor
    statuses, seen = bent_page_status("Dayanak: 2577 sayılı Kanun m.7/1-b hükmü.", parent_only)
    check("M-1: 'm.7/1-b' when the register only holds the PARENT paragraph m.7/1 -> MADDE_KAYDI_YOK, never 'found' "
          "(the software does not show another unit in place of the cited one)",
          statuses == [(L.STATUS_NO_PROVISION, None, "1", "b")] and seen == [("kanun_2577", "7", "1", "b")], str(statuses))
    statuses, _ = bent_page_status("Dayanak: 2577 sayılı Kanun m.7/1 hükmü.", parent_only)
    check("M-1: the exactly cited unit 'm.7/1' with the same register record IS found (control)",
          statuses == [(L.STATUS_FOUND, "kanun_2577_m7_f1", "1", None)], str(statuses))
    bent_record = lambda d, m, f, b: dict(copy.deepcopy(FOUND_RESULT), selected_provision=dict(  # noqa: E731
        FOUND_RESULT["selected_provision"], locator={"madde": "7", "fikra": "1", "bent": "B "}))
    statuses, _ = bent_page_status("Dayanak: 2577 sayılı Kanun m.7/1-b hükmü.", bent_record)
    check("M-1: when the register record IS the cited bent (m.7/1-b; case/space-insensitive unit compare) it is found",
          statuses == [(L.STATUS_FOUND, "kanun_2577_m7_f1", "1", "b")], str(statuses))
    statuses, _ = bent_page_status("Dayanak: 2577 sayılı Kanun m.7 hükmü.", parent_only)
    check("M-1 / P2-7: a register record with a paragraph is NOT shown as found for a citation without one ('m.7')",
          statuses == [(L.STATUS_NO_PROVISION, None, None, None)], str(statuses))
    no_locator = lambda d, m, f, b: dict(copy.deepcopy(FOUND_RESULT), selected_provision={"provision_id": "x"})  # noqa: E731
    statuses, _ = bent_page_status("Dayanak: 2577 sayılı Kanun m.7/1 hükmü.", no_locator)
    check("M-1: a 'resolved' record that carries NO locator cannot confirm the cited unit -> MADDE_KAYDI_YOK",
          statuses == [(L.STATUS_NO_PROVISION, None, "1", None)], str(statuses))
    statuses, _ = bent_page_status("Dayanak: 2577 sayılı Kanunun 7 nci maddesinin 1 inci fıkrası uyarınca.", parent_only)
    check("a citation whose paragraph is written in an unread form is ONE BELIRSIZ row "
          "(it is never shown as a paragraph-less 'm.7' and never looked up)",
          statuses == [(L.STATUS_AMBIGUOUS, None, None, None)], str(statuses))
    for line in ("Dayanak: İYUK m.7/1'in (a) bendi uyarınca.", "Dayanak: İYUK m.7/1(b) uyarınca.",
                 "Dayanak: 2577 sayılı Kanunun 7. maddesinin 1. fıkrası uyarınca."):
        statuses, seen = bent_page_status(line, parent_only)
        check(f"whole analysis: {line!r} is ONE BELIRSIZ row and the register is never asked "
              "(the parent paragraph / the bare article is not shown in its place)",
              len(statuses) == 1 and statuses[0][:2] == (L.STATUS_AMBIGUOUS, None) and seen == [], str(statuses))
    statuses, seen = bent_page_status(
        "Dayanak: 2577 sayılı İdari Yargılama Usulü Kanunu m.7/1. (1) numaralı ekte hesap tablosu yer almaktadır.", parent_only)
    check("a '(1)' in the NEXT independent sentence does not drop the completed citation (whole analysis: m.7/1 is found)",
          statuses == [(L.STATUS_FOUND, "kanun_2577_m7_f1", "1", None)] and seen == [("kanun_2577", "7", "1", None)], str(statuses))
    statuses, seen = bent_page_status("Dayanak: 2577 sayılı Yasa Gelir Vergisi Kanunu m.7/1 uyarınca.", parent_only)
    check("H-1 (whole analysis): a registered number with another law's name is a BELIRSIZ row; the register is never asked",
          statuses == [(L.STATUS_AMBIGUOUS, None, "1", None)] and seen == [], str(statuses))
    for line in ("Dayanak: 6183 sayılı İYUK m.7/1 uyarınca.", "Dayanak: 2577 ya da 6183 sayılı Kanun m.7/1 uyarınca.",
                 "Dayanak: İYUK m.7/1. B bendi uyarınca dava açılır.", "Dayanak: İYUK m.7/1\u2019 (b) uyarınca.",
                 "Dayanak: İYUK m.7/1 mükerrer.", "2025 yılında tebliğ edilen ihbarnameye karşı İYUK m.7/1 uyarınca dava açılır."):
        statuses, seen = bent_page_status(line, parent_only)
        check(f"third-review inputs (whole analysis, a register that would answer 'found'): {line!r} is ONE BELIRSIZ row and "
              "the register is never asked", len(statuses) == 1 and statuses[0][:2] == (L.STATUS_AMBIGUOUS, None) and seen == [],
              str(statuses))
    statuses, seen = bent_page_status("Dayanak: İYUK m.7/1 ve 2577 sayılı Kanun m.7/1 uyarınca işlem yapılmıştır.", parent_only)
    check("two complete citations in one sentence (whole analysis): both are found, each asked once",
          [s[:2] for s in statuses] == [(L.STATUS_FOUND, "kanun_2577_m7_f1")] * 2 and len(seen) == 2, str(statuses))

    check("the plainly resolved status 'provision_resolved' is also accepted as found",
          first_status(lambda d, m, f, b: dict(copy.deepcopy(FOUND_RESULT), finding_status="provision_resolved")
                       if (d, m, f) == ("kanun_2577", "7", "1") else dict(NOT_FOUND)) == L.STATUS_FOUND)
    flips = iter([dict(DIGEST), dict(DIGEST, provisions_sha256="c" * 64)])
    check("P2-8: the register digest CHANGED during the analysis -> closed code", analyze_code(digest=lambda: next(flips)) == CODE)
    check("P2-8: a digest function that raises -> closed code", analyze_code(digest=boom) == CODE)
    stale = make_engine()
    stale = L.LegalEngine(**dict({f: getattr(stale, f) for f in stale.__dataclass_fields__}, baseline=dict(DIGEST, documents_sha256="d" * 64)))
    check("L-5: a register that changed AFTER the engine was loaded (digest now differs from the load-time baseline) -> closed code",
          code_of(L.analyze, case_dir, data, stale) == CODE)
    same = L.LegalEngine(**dict({f: getattr(stale, f) for f in stale.__dataclass_fields__}, baseline=dict(DIGEST)))
    check("L-5: an engine whose load-time baseline equals the current digest analyzes normally (control)",
          code_of(L.analyze, case_dir, data, same) is None)
    check("P2-8: a malformed digest -> closed code", analyze_code(digest=lambda: {"provisions_sha256": "kısa", "documents_sha256": "b" * 64}) == CODE)
    check("P2-8: an abbreviation table with a malformed key -> closed code", analyze_code(prefixes={"v-k": "kanun_213"}) == CODE)
    check("P2-8: something that is not a LegalEngine -> closed code", code_of(L.analyze, case_dir, data, object()) == CODE)
    check("P2-5 (mutation): a rule that returns NO candidate while legal findings exist -> closed code (no silent drop)",
          analyze_code(issue_rule=lambda fact_index: []) == CODE)
    check("P2-5: a rule that raises -> closed code", analyze_code(issue_rule=boom) == CODE)
    check("P2-5: a finalize that returns a non-list -> closed code", analyze_code(finalize=lambda c: None) == CODE)

    def doubled(fact_index):
        once = issue_spotting_policy.apply_rule_legal_reference_fact(fact_index)
        return once + once

    check("P2-5: TWO candidates for the same finding -> closed code (no silent duplication)", analyze_code(issue_rule=doubled) == CODE)

    def altered(key, value):
        def rule(fact_index):
            out = issue_spotting_policy.apply_rule_legal_reference_fact(fact_index)
            out[0][key] = value
            return out
        return rule

    check("P2-5: a candidate that does not require human review -> closed code", analyze_code(issue_rule=altered("requires_human_review", False)) == CODE)
    check("P2-5: a candidate pointing at a NON-legal finding -> closed code", analyze_code(issue_rule=altered("source_fact_ids", ["f_diger"])) == CODE)
    check("P2-5: a candidate with an empty title -> closed code", analyze_code(issue_rule=altered("title", "  ")) == CODE)
    check("P2-5: a finalize that marks a candidate as something other than 'candidate' -> closed code",
          analyze_code(finalize=lambda c: [dict(x, status="accepted") for x in issue_spotting_policy.finalize_candidates(c)]) == CODE)
    old_max = L.MAX_CITATIONS
    L.MAX_CITATIONS = 3
    try:
        check("more citations than the cap -> closed code (never a silently truncated list)", analyze_code() == CODE)
    finally:
        L.MAX_CITATIONS = old_max
    try:
        L.analyze(case_dir, data, make_engine(resolve=boom))
        leaked = "no error"
    except S.DemoError as error:
        leaked = f"{error!s}|{error!r}|{error.__cause__!r}|{error.__suppress_context__}"
    check("a failing resolver's own message never travels with the closed-code error (text is the code; cause suppressed)",
          leaked.startswith(CODE + "|") and "GİZLİ" not in leaked and leaked.endswith("|None|True"), leaked)

    # ================= olgu dosyaları <-> sonuç kaydı
    def tampered_case(name, mutate):
        root_t, case_t = build_case(name)
        path = case_t / "documents" / "ihbarname_001" / "extractions" / "facts.json"
        content = json.loads(path.read_text(encoding="utf-8"))
        result = mutate(content, path)
        if result is not False:
            path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
        return code_of(L.analyze, case_t, P.load_report_data(case_t), make_engine())

    def set_statement(content, path):
        content["facts"][0]["statement"] = "Değiştirilmiş ifade"

    def set_kind(content, path):
        content["facts"][3]["fact_kind"] = "legal_reference"

    def set_page(content, path):
        content["facts"][0]["source"]["page"] = 1

    def add_fact(content, path):
        extra = copy.deepcopy(content["facts"][0])
        extra["fact_id"] = "f_sonradan"
        content["facts"].append(extra)

    def drop_fact(content, path):
        del content["facts"][0]

    def remove_file(content, path):
        path.unlink()
        return False

    def corrupt_file(content, path):
        path.write_text("{bozuk", encoding="utf-8")
        return False

    for label, mutate in (
        ("a fact statement changed after preparation", set_statement),
        ("a fact kind changed to legal_reference after preparation", set_kind),
        ("a fact page changed after preparation", set_page),
        ("a fact ADDED after preparation", add_fact),
        ("a fact REMOVED after preparation", drop_fact),
        ("the facts file removed", remove_file),
        ("the facts file corrupt", corrupt_file),
    ):
        check(f"fact record vs result record: {label} -> SONUC_KAYDI_GECERSIZ",
              tampered_case("kok_t_" + mutate.__name__, mutate) == "SONUC_KAYDI_GECERSIZ")
    def pad_file(content, path):
        path.write_bytes(path.read_bytes() + b" " * (L.MAX_FACTS_BYTES + 1))  # hâlâ geçerli JSON, ama sınırın üstünde
        return False

    check("L-6: a facts file larger than the cap is refused (SONUC_KAYDI_GECERSIZ), never parsed",
          tampered_case("kok_t_buyuk", pad_file) == "SONUC_KAYDI_GECERSIZ")
    root_c, case_c = build_case("kok_zincir")
    (case_c / "documents" / "ihbarname_001" / "extractions" / "facts.json").write_text("{bozuk", encoding="utf-8")
    try:
        L.analyze(case_c, P.load_report_data(case_c), make_engine())
        chain = "no error"
    except S.DemoError as error:
        chain = f"{error.code}|{error.__cause__!r}|{error.__context__!r}"
    check("L-4: the closed-code error for an unreadable facts file carries NO chained exception (no path / parser text travels with it)",
          chain == "SONUC_KAYDI_GECERSIZ|None|None", chain)
    root_x, case_x = build_case("kok_metin")
    txt = case_x / "documents" / "ihbarname_001" / "extracted" / "ihbarname_001.txt"
    txt.write_bytes(txt.read_bytes().replace("m.341".encode(), "m.999".encode()))
    check("a changed page text is refused by the loader before analysis -> SONUC_KAYDI_GECERSIZ",
          code_of(P.load_report_data, case_x) == "SONUC_KAYDI_GECERSIZ")

    case_record_path = case_x / F.RESULT_NAME
    old_record = json.loads(case_record_path.read_text(encoding="utf-8"))
    for doc in old_record["documents"]:
        del doc[F.EXTRACTED_TEXT_SHA256]
    case_record_path.write_text(json.dumps(old_record, ensure_ascii=False), encoding="utf-8")
    check("P2 analysis itself refuses data loaded from a legacy record -> METIN_OZETI_YOK",
          code_of(L.analyze, case_x, P.load_report_data(case_x), make_engine()) == "METIN_OZETI_YOK")

    from unittest.mock import patch
    from path_containment import PathContainmentError

    source_doc = Path("documents") / "ihbarname_001" / "extractions" / "facts.json"
    original_resolve = P.resolve_existing
    facts_visited = []

    def refuse_fact_resolution(path, *, root):
        if Path(path) == case_dir.resolve() / source_doc:
            facts_visited.append(path)
            raise PathContainmentError("sentetik yol reddi")
        return original_resolve(path, root=root)

    with patch.object(P, "resolve_existing", side_effect=refuse_fact_resolution):
        with patch.object(L, "open", side_effect=AssertionError("a refused facts file was opened"), create=True) as fact_open:
            refused = code_of(L.load_fact_index, case_dir, data.record)
    check("P2 facts use the shared contained-path check and a refused path is never opened",
          bool(facts_visited) and refused == "DIZIN_GUVENSIZ" and not fact_open.called)

    # ================= atıfsız / dayanaksız vaka
    plain_spec = copy.deepcopy(SPEC_RAW)
    plain_spec["demo_id"] = "demo_bos"
    plain_spec["bulgular"] = [SPEC_RAW["bulgular"][-1]]
    plain_texts = {"ihbarname.pdf": "Bir\fİki\f", "tebligat.pdf": "Tebliğ tarihi: 10.02.2026\f", "vir.pdf": "A\fB\f"}
    root_p, case_p = build_case("kok_bos", plain_spec, plain_texts)
    plain = L.analyze(case_p, P.load_report_data(case_p), make_engine())
    check("a case with no citation and no legal finding gives empty lists (not an error)",
          plain.citations == () and plain.issues == () and plain.unparsed_fact_ids == ())

    # ================= gerçek motor: BİÇİM sözleşmesi + yan etki yok
    engine = L.load_engine()  # ilk yükleme (modül içe aktarma) denetim kancasından ÖNCE
    events = {"on": False, "writes": [], "net": [], "data": [], "env": []}
    _WRITE = os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | getattr(os, "O_TRUNC", 0)
    data_dir = os.path.normcase(os.path.realpath(str(REPO_ROOT / "data")))

    def _audit(event, args):
        if not events["on"]:
            return
        try:
            if event.startswith("socket.") and event != "socket.gethostname":
                events["net"].append(event)
            elif event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
                path = os.path.normcase(os.path.realpath(os.fsdecode(args[0])))
                mode = args[1] if len(args) > 1 and isinstance(args[1], str) else ""
                flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
                if any(ch in mode for ch in "wax+") or flags & _WRITE:
                    events["writes"].append(path)
                if path.startswith(data_dir):
                    events["data"].append(os.path.relpath(path, data_dir))
                if os.path.basename(path) == ".env":
                    events["env"].append(path)
        except Exception:
            pass

    sys.addaudithook(_audit)
    events["on"] = True
    engine = L.load_engine()
    real = L.analyze(case_dir, data, engine)
    events["on"] = False
    check("real engine: load_engine returns a LegalEngine with a non-empty law register and well-formed abbreviation keys",
          isinstance(engine, L.LegalEngine) and bool(engine.documents_index) and bool(engine.prefix_table)
          and isinstance(L.build_recognizer(engine.prefix_table, engine.documents_index), L.Recognizer))
    shape = engine.resolve("kanun_0000_kayitsiz", "1", None, None)
    check("real engine CONTRACT (shape only): resolve() returns a dict with finding_status (str) and resolved_provision_ids (list); "
          "an unknown law id gives 'not_found'",
          isinstance(shape, dict) and shape.get("finding_status") == "not_found" and shape.get("resolved_provision_ids") == [])
    digest = engine.digest()
    check("real engine: the digest names both registers with 64-hex sha256 values and is stable across calls",
          set(digest) == {"provisions_sha256", "documents_sha256"} and all(len(v) == 64 for v in digest.values()) and digest == engine.digest())
    check("real engine: versions are non-empty strings", all(isinstance(v, str) and v for v in engine.versions.values()))
    check("L-5: the real engine records its load-time baseline digest and it equals the current digest",
          engine.baseline == digest)
    import legal_research_policy as _lrp
    seen_kwargs = []
    original_resolver = _lrp.resolve_provision_locator

    def recording_resolver(*args, **kwargs):
        seen_kwargs.append((args, dict(kwargs)))
        return original_resolver(*args, **kwargs)

    _lrp.resolve_provision_locator = recording_resolver
    try:
        L.load_engine().resolve("kanun_0000_kayitsiz", "1", None, None)
    finally:
        _lrp.resolve_provision_locator = original_resolver
    check("K4: the real engine asks the register in NEUTRAL temporal mode and passes NO query date (the software picks no date)",
          seen_kwargs == [(("kanun_0000_kayitsiz", "1", None, None), {"temporal_mode": "neutral"})], str(seen_kwargs))
    check("real engine: the analysis of the synthetic case completes; every status is one of the four closed values "
          "(no production content is asserted)",
          len(real.citations) == 9 and all(c.status in L.STATUS_VALUES for c in real.citations) and len(real.issues) == 3)
    check("real engine: Row 9's rule gives the same three candidates (rule id from the LOCKED module)",
          [i.source_fact_id for i in real.issues] == ["f_dayanak", "f_avukat", "f_dipnot"]
          and all(i.rule_id == issue_spotting_policy.RULE_LEGAL_REFERENCE_FACT for i in real.issues))
    check("P2-9: real engine + analysis opened NO file for writing", events["writes"] == [], str(events["writes"][:3]))
    check("P2-9: real engine + analysis made NO network call and opened NO .env", events["net"] == [] and events["env"] == [])
    check("P2-9: inside the repo's data/ ONLY provisions.json and documents.json were opened (and both were)",
          set(events["data"]) == {"provisions.json", "documents.json"}, str(sorted(set(events["data"]))))

    # ================= gerçek motor yüklenemezse
    import legal_research_policy  # noqa: E402
    import provision_repository  # noqa: E402

    def load_code_with(module, attribute, value):
        original = getattr(module, attribute)
        setattr(module, attribute, value)
        try:
            return code_of(L.load_engine)
        finally:
            setattr(module, attribute, original)

    bad_json = TMP / "bozuk.json"
    bad_json.write_text("{bozuk", encoding="utf-8")
    empty_docs = TMP / "bos_documents.json"
    empty_docs.write_text(json.dumps({"schema_version": 1, "documents": []}), encoding="utf-8")
    wrong_shape = TMP / "yanlis_bicim.json"
    wrong_shape.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    check("P2-8: a missing provisions register -> closed code", load_code_with(provision_repository, "PROVISIONS_PATH", str(TMP / "yok.json")) == CODE)
    check("P2-8: a corrupt provisions register -> closed code", load_code_with(provision_repository, "PROVISIONS_PATH", str(bad_json)) == CODE)
    check("P2-8: a provisions register of the wrong shape -> closed code", load_code_with(provision_repository, "PROVISIONS_PATH", str(wrong_shape)) == CODE)
    check("P2-8: a missing law register -> closed code (never an empty register read as 'no law registered')",
          load_code_with(legal_research_policy, "LEGAL_DOCUMENTS_PATH", TMP / "yok.json") == CODE)
    check("P2-8: an EMPTY law register -> closed code", load_code_with(legal_research_policy, "LEGAL_DOCUMENTS_PATH", empty_docs) == CODE)
    moving = TMP / "degisen_provisions.json"
    moving.write_bytes(Path(provision_repository.PROVISIONS_PATH).read_bytes())
    original_index_loader = legal_research_policy.load_legal_documents_index

    def loader_that_changes_the_register():
        moving.write_bytes(moving.read_bytes() + b"\n")  # hâlâ geçerli JSON; yalnız baytlar değişti
        return original_index_loader()

    original_path = provision_repository.PROVISIONS_PATH
    provision_repository.PROVISIONS_PATH = str(moving)
    try:
        steady = code_of(L.load_engine)
        legal_research_policy.load_legal_documents_index = loader_that_changes_the_register
        try:
            changed = code_of(L.load_engine)
        finally:
            legal_research_policy.load_legal_documents_index = original_index_loader
    finally:
        provision_repository.PROVISIONS_PATH = original_path
    check("L-5: a register that changes WHILE the engine is being loaded -> closed code (control: the same copy, unchanged, loads)",
          steady is None and changed == CODE, f"{steady} / {changed}")
    check("after the failure scenarios the real engine loads again (module attributes restored)", code_of(L.load_engine) is None)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

check("the temp tree of this test was removed", not TMP.exists())
summarize_and_exit()

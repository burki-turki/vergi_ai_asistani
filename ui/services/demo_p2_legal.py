# ============================================================
# VERGİ AI - DEMO P2 - HUKUKİ MESELE ADAYI + KANUN ATFI DENETİMİ (salt-okunur)
#
# P1 raporuna eklenen iki bilgi; ikisi de YAZILIMIN KENDİ ÇIKARIMIDIR ("Sistem çıkardı"):
#
#   1) KANUN ATIFLARI: her belgenin her FİZİKSEL sayfasında, KAPALI bir yazım kümesine uyan
#      kanun atıfları bulunur (yalnız o sayfanın metninde; satır sonuna bölünmüş atıf dahil)
#      ve her biri mevcut Legal Knowledge Engine ile kayıtla karşılaştırılır:
#        KAYITTA_BULUNDU / MADDE_KAYDI_YOK / KANUN_KAYDI_YOK / BELIRSIZ
#      "KAYITTA_BULUNDU" YALNIZ bir kayıt karşılaştırmasıdır; hükmün yürürlükte veya dosyaya
#      uygulanabilir olduğunu GÖSTERMEZ. Sürüm kipi "neutral"dır: yazılım tarih seçmez.
#      Yazılım atıfta fıkra tanımadıysa fıkra SEÇMEZ.
#      TERS KURAL: "KAYITTA_BULUNDU" yalnız atıf KAPALI bir güvenli yazım kümesine tam uyuyorsa
#      çıkar (kanun tek ve çelişkisiz; atıftan önce sahipsiz kanun göstergesi yok; atfın hemen ardı
#      onaylı bir bitiş; çevrede fıkra / bent anlatımı yok). Uymayan her aday BELIRSIZ'dir, kapalı
#      bir GEREKÇE kümesiyle (G1..G9) raporda görünür ve maddesi kayıtta ARANMAZ.
#
#   2) HUKUKİ MESELE ADAYLARI: Row 9'un R4 kuralı (içe aktarılır; KOPYALANMAZ) olgu kaydındaki
#      her `legal_reference` bulgusu için bir "incelenmesi gerekebilir" adayı üretir.
#
# Adayın bağlandığı P1 bulgusunun "Hazırlayan" etiketi DEĞİŞMEZ; bağlama yalnız bir bağlantıdır.
#
# Bu modül DİSKE YAZMAZ, ağ/LLM kullanmaz. LOCKED modüllerden (legal_research_policy,
# issue_spotting_policy, provision_repository) yalnız PUBLIC fonksiyonları içe aktarır.
# Kayıt/kural yüklenemezse veya beklenmeyen biçim dönerse: kapalı kod, RAPOR ÜRETİLMEZ.
# Mesele adayları KALICI KAYIT DEĞİLDİR (issues.json yazılmaz; onay akışı çalışmaz).
# ============================================================

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from pathlib import Path

from ui.services import paths as _paths  # noqa: F401 - src/ sys.path
from ui.services.demo_p1_facts import MATCH_OK, find_excerpt  # noqa: E402
from ui.services.demo_p1_report import MissingTextDigestError, resolve_case_file  # noqa: E402
from ui.services.demo_p1_spec import DemoError  # noqa: E402

RECOGNIZER_VERSION = "demo_p2_v2"

LEGAL_ERROR_CODE = "DAYANAK_DENETIMI_BASARISIZ"

STATUS_FOUND = "KAYITTA_BULUNDU"
STATUS_NO_PROVISION = "MADDE_KAYDI_YOK"
STATUS_NO_LAW = "KANUN_KAYDI_YOK"
STATUS_AMBIGUOUS = "BELIRSIZ"
STATUS_VALUES = (STATUS_FOUND, STATUS_NO_PROVISION, STATUS_NO_LAW, STATUS_AMBIGUOUS)

# "BELIRSIZ" durumunun KAPALI gerekçe kümesi (raporda sabit cümlelerle gösterilir: demo_p2_report.REASON_TEXT)
REASON_NAME_MISMATCH = "G1"          # numara kayıtta var; belgede yazılan ad kayıttaki ad değil
REASON_ABBREVIATION_CONFLICT = "G2"  # numara ile kısaltma aynı kayıtlı kanunu göstermiyor
REASON_OTHER_LAW_BEFORE = "G3"       # atıftan önce aynı cümlede sahipsiz bir kanun göstergesi
REASON_UNREAD_ENDING = "G4"          # atfın hemen ardı onaylı bitişlerden biri değil
REASON_SUBUNIT_NEARBY = "G5"         # cümlenin devamında / sonraki cümlede fıkra-bent anlatımı
REASON_SPECIAL_ARTICLE = "G6"        # mükerrer / geçici / ek madde
REASON_UNEXPECTED_CHARACTER = "G7"   # atfın çevresinde beklenmeyen karakter
REASON_NAME_CONNECTOR = "G8"         # numara kayıtta yok; adın içinde bağlaç / ikinci kanun sözcüğü
REASON_REGISTER_AMBIGUOUS = "G9"     # kayıt tek bir hüküm göstermedi
REASON_ORDER = (
    REASON_NAME_MISMATCH, REASON_ABBREVIATION_CONFLICT, REASON_OTHER_LAW_BEFORE, REASON_UNREAD_ENDING,
    REASON_SUBUNIT_NEARBY, REASON_SPECIAL_ARTICLE, REASON_UNEXPECTED_CHARACTER, REASON_NAME_CONNECTOR,
    REASON_REGISTER_AMBIGUOUS,
)

MAX_CITATIONS = 500
MAX_FACTS_BYTES = 2 * 1024 * 1024
MAX_ISSUE_TEXT_CHARS = 4000

# TERS KURAL: yazılım "sakıncalı" yazımları değil, GÜVENLİ saydığı az sayıda yazımı sayar. Atfın hemen ardından
# YALNIZ aşağıdaki kapalı kümelerden biri gelebilir; başka her şey "BELIRSIZ"dir (asla "bulundu" değil).
ALLOWED_NEXT_WORDS = (
    "uyarınca", "gereğince", "gereği", "göre", "kapsamında", "kapsamındaki", "çerçevesinde", "bakımından", "yönünden",
    "anlamında", "doğrultusunda", "karşısında", "dayanılarak", "hükmü", "hükmüne", "hükmünde", "hükmünü", "hükmünün",
    "hükmüyle", "hükümleri", "hükümlerine", "hükümlerinde", "hükümlerinin", "belirtilen", "düzenlenen", "öngörülen",
    "gösterilen", "sayılan", "yazılı", "saklı", "saklıdır",
)
CASE_SUFFIXES = (
    "e", "a", "ye", "ya", "i", "ı", "u", "ü", "yi", "yı", "yu", "yü", "in", "ın", "un", "ün", "nin", "nın", "nun", "nün",
    "de", "da", "te", "ta", "den", "dan", "ten", "tan", "deki", "daki", "teki", "taki",
)
CONNECTING_WORDS = ("ve", "ile", "veya")

# Raporda aynen gösterilen açıklama (başlık, cümleler). Her cümle aşağıdaki kurallarla BİREBİR olmalıdır.
RECOGNIZED_FORMS = (
    ("“Kayıtta bulundu” ne demektir", (
        "“Kayıtta bulundu”, atıfta yazılan kanunun, maddenin ve (yazılmışsa) fıkra ile bendin, yazılımın kaynak kaydındaki "
        "tek bir hükümle birebir eşleştiği anlamına gelir. Başka bir anlam taşımaz: hükmün yürürlükte ya da bu dosyaya "
        "uygulanabilir olduğunu göstermez.",
    )),
    ("“Kayıtta bulundu” için gerekenler", (
        "Kanun şu üç biçimden biriyle yazılmış olmalıdır: numara ve “Kanun”, “Kanunu”, “Kanunun” veya “Kanununun” "
        "sözcüğüyle biten ad (“2577 sayılı … Kanunu m.7”, “2577 sayılı Kanunun 7 nci maddesi”; “Kanun'un”, “Kanunu'nun” "
        "biçiminde ek alabilir); numara ve kısaltma (“2577 sayılı İYUK m.7/1”); ya da yalnız kısaltma (“VUK'un” gibi ek "
        "alabilir). Tanınan kısaltmalar: {abbreviations}.",
        "Numaradan sonra kanun adı yazılmışsa kayıttaki adla aynı olmalıdır (büyük-küçük harf ve şapka işareti farkı ad "
        "farkı sayılmaz; noktalı “İ” ile noktasız “I” ayrı harflerdir). Numara ile kısaltma birlikte yazılmışsa ikisi "
        "aynı kayıtlı kanunu göstermelidir.",
        "Madde: “m.7”, “m. 7”, “md. 7”, “madde 7”, “7. madde”, “7 nci madde” (inci / nci / ncı / üncü / uncu / ıncı; "
        "“maddesi”, “maddesinin”, “maddesinde” gibi ekler dahil). Madde, kanun adının veya kısaltmanın hemen ardından "
        "yazılmış olmalıdır.",
        "Fıkra yalnız madde numarasından sonra “/1” ile (“m.7/1”, “md. 7/1”, “madde 7/1”), bent yalnız fıkradan sonra "
        "“-b” ile (“m.7/2-b”) okunur.",
        "Atfın hemen ardından yalnız şunlar gelebilir: sayfanın sonu ya da boş satır; bir cümle sonu işareti (nokta, "
        "ünlem, soru işareti); şu sözcüklerden biri: {words}; ya da “ve”, “ile”, “veya” sözcüğüyle, virgülle veya noktalı "
        "virgülle bağlanan yeni bir tam atıf. Cümle sonu işaretinden sonra metin sürüyorsa araya boşluk girmeli ve metin "
        "küçük harfle başlamamalıdır; üç noktadan ya da birden çok işaretten sonra büyük harfle başlamalıdır. Bunlardan "
        "önce kesme işaretiyle yazılmış bir hâl eki ({suffixes}) ve kapanış parantezi ya da tırnağı bulunabilir (kapanış "
        "işareti cümle sonu işaretinden sonra da gelebilir); sayfa sonundan, boş satırdan ve sözcükten önce bir virgül "
        "ya da noktalı virgül de bulunabilir.",
        "Kayıt karşılaştırması atıfta yazılan birimin kendisi içindir: yazılan bent kayıtta yoksa yazılım üst fıkrayı onun "
        "yerine göstermez. Yazılım atıfta fıkra okumadıysa fıkra seçmez.",
    )),
    ("“Belirsiz — insan incelemesi gerekir” gösterilenler", (
        "Kanun ve madde yukarıdaki biçimlerle yazılmış, ama kanun çelişkiliyse, atfın ardı yukarıdaki bitişlerden biri "
        "değilse ya da aşağıdaki durumlardan biri varsa atıf “Belirsiz” gösterilir ve madde kayıtta aranmaz. Nedeni atfın "
        "kutusundaki “Gerekçe” satırında yazar.",
        "Örnekler: numarayla çelişen ad ya da kısaltma (“6183 sayılı İYUK m.7/1”); numara sıralaması (“213 ve 2577 sayılı "
        "Kanun m.7”); atfın ardından gelen ve yazılımın okumadığı fıkra ya da bent yazımı (“m.7/1(b)”, “m.7/1'in (a) "
        "bendi”, “7 nci maddesinin birinci fıkrası”); kanun ile madde arasına ya da kanunun hemen önüne yazılmış "
        "“mükerrer”, “geçici”, “ek” sözcüğü; “… m.7 ve m.8” yazımı; yukarıdaki sözcükler dışında bir sözcükle süren atıf.",
        "Atıftan önce aynı cümlede (varsa bir önceki atıftan sonra) 3–4 haneli ya da sıfırla başlayan 5 haneli çıplak "
        "bir sayı (tarihin ya da tutarın parçası olmayan), “sayılı” sözcüğü, tanınan bir kanun kısaltması ya da büyük "
        "harfle başlayan “Kanun” / “Yasa” / “Anayasa” sözcüğü varsa; ya da atfın hemen önünde (araya yalnız boşluk, "
        "virgül, tire, bölü, “&”, “+” ya da bağlaç girerek) tamamı büyük harfli ve en az iki harfli bir sözcük ya da "
        "“kanun” / “yasa” / “anayasa” sözcüğü varsa atıf “Belirsiz” gösterilir. Cümlenin nerede bittiğine yazılım "
        "noktalamaya ve boş satıra bakarak karar verir; bir satırın sonunda cümle sonu işareti ya da üç nokta yoksa ve "
        "ardından boş satır gelmiyorsa sonraki satır aynı cümleden sayılır.",
        "Atfın cümlesinde (atıftan önce ya da sonra) “fıkra”, “bent”, “paragraf”, “cümle” sözcüğü varsa; atıftan sonra "
        "aynı cümlede “(1)”, “(a)” gibi bir işaret varsa; yukarıdaki sözcüklerden birinin hemen ardından tek bir harf, "
        "Roma rakamı ya da sıra bildiren bir sayı geliyorsa; hemen sonraki cümlede “fıkra”, “bent”, “paragraf”, “cümle” "
        "sözcüğü geçiyorsa; ya da atfın çevresinde beklenmeyen bir karakter varsa atıf yine “Belirsiz” gösterilir.",
        "Sonraki bağımsız cümlede yalnız “(1)” gibi bir işaret geçiyorsa atıf bundan etkilenmez; işaretin ardından (aynı "
        "cümlede ya da cümle yalnız işaretten ibaretse bir sonraki cümlede) “fıkra” ya da “bent” sözcüğü geliyorsa ya da "
        "işaretin hemen ardından yukarıdaki sözcüklerden biri geliyorsa (“(b) uyarınca”, “(b)'ye göre”, “(1-b) "
        "uyarınca”) atıf “Belirsiz” gösterilir.",
    )),
    ("Raporda hiç görünmeyenler", (
        "Kanun adı ya da tanınan bir kısaltma olmadan yazılmış maddeler (“m.7”), çoğul yazımlar (“7 ve 8 inci "
        "maddeleri”), kanun adının hemen ardında olmayan maddeler (“2577 sayılı Kanun hükümleri uyarınca m.7”), "
        "yukarıdaki madde yazımlarına uymayan yazımlar (“md.7”, “Madde 7”, “7'nci madde”), bölü ya da tireyle bitişik "
        "yazılmış numaralar (“2577/6183 sayılı Kanun m.58/1”) ve yukarıdaki listede olmayan kısaltmalar.",
        "Kanun hükmünde kararname, tebliğ, yönetmelik ve karar atıfları aranmaz.",
    )),
    ("Yazılımın ayırt edemediği durumlar", (
        "Serbest metinde her yazım öngörülemez. Şunlar yazılımın gözünden kaçabilir: izinli bir sözcükten sonra, araya "
        "başka sözcükler girerek ve “fıkra” ya da “bent” sözcüğü kullanılmadan anlatılan bir alt birim (“m.7/1 uyarınca "
        "ilgili b alt ayrımı”); izinli bir sözcükten sonra yanlış ya da kısaltılarak yazılmış “fıkra” / “bent” sözcüğü "
        "(“m.7/1 uyarınca fkra 2”); bent harfiyle aynı olan hâl eki (“m.7/1'a göre”); atıftan iki cümle sonra anlatılan "
        "bir fıkra ya da bent; sonraki sayfada süren bir yazım; satır sonunda tiresiz bölünmüş bir “fıkra” / “bent” "
        "sözcüğü; bir–iki haneli ya da yazıyla yazılmış kanun numaraları ve bir kısaltmaya bitişik yazılmış numaralar "
        "(“No.2577”); listede olmayan bir kısaltma, atfa yukarıdaki ara karakterlerden ve bağlaçlardan başka bir şeyle "
        "bağlanmışsa ya da küçük harf karışık yazılmışsa (“GVK yanında İYUK m.7/1”, “GVK: İYUK m.7/1”, “Gvk ve İYUK "
        "m.7/1”); adında “Kanun” sözcüğü geçmeden yazılmış kanun adları (“Gelir Vergisi ve İYUK m.7/1”); cümle sonu "
        "işaretiyle ya da boş satırla ayrılmış sıralamalar. Bu nedenle “Kayıtta bulundu” sonucunda da sayfa metnindeki "
        "vurgunun çevresine bakılmalıdır.",
    )),
)

_FACT_ID_RE = re.compile(r"^[a-z0-9_-]{3,80}$")
_ISSUE_ID_RE = re.compile(r"^issue_\d{3,6}$")
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_RESOLVED = frozenset({"provision_resolved", "provision_resolved_version_unknown"})


class LegalCheckError(DemoError):
    """Dayanak denetimi yapılamadı. Mesajı YALNIZ kapalı koddur (içerik/yol taşımaz)."""

    def __init__(self):
        Exception.__init__(self, LEGAL_ERROR_CODE)
        self.code = LEGAL_ERROR_CODE


# ----------------------------------------------------------------
# Atıf ADAYI bulma (geniş; geniş olması yalnız daha çok "BELIRSIZ" üretir) - YALNIZ verilen sayfa metninde
# ----------------------------------------------------------------

_SPACE = "[ \\t" + chr(0xA0) + "]"  # boşluk, sekme, bölünemez boşluk (kaynakta görünmez karakter YOK)
_WS = "(?:" + _SPACE + "+|" + _SPACE + "*\\n" + _SPACE + "*)"  # boşluk veya EN ÇOK bir satır sonu (boş satırı aşmaz)
_DIGIT = "[0-9]"  # yalnız ASCII rakam (başka yazı sistemlerinin rakamları atıf SAYILMAZ)
_ORDINAL = r"(?:inci|nci|ncı|üncü|uncu|ıncı)"
# Atfa BİTİŞİK devam ("-", "/" veya ".x") desen düzeyinde reddedilir: "m.7/<satır sonu>1", "m.7/1-2" veya "m.7.1"
# yazımı daha kısa bir atıf ("m.7", "m.7/1") gibi okunmaz.
_NO_ADJACENT = r"(?![-/])(?!\.\w)"
_ARTICLE = (
    r"(?:"
    r"(?:m\." + _SPACE + r"?|md\." + _WS + r"|madde" + _WS + r")"
    r"(?P<madde_a>" + _DIGIT + r"{1,4})(?!\w)"
    r"(?:/(?P<fikra>" + _DIGIT + r"{1,2})(?!\w)(?:-(?P<bent>[a-zçğıöşü])(?!\w))?)?"
    r"|"
    r"(?P<madde_b>" + _DIGIT + r"{1,4})(?:\.|" + _WS + _ORDINAL + r")" + _WS
    + r"madde(?:si\w*)?(?!\w)"
    r")" + _NO_ADJACENT
)
# kanun göstergesi ile madde arasındaki "mükerrer / geçici / ek" adayı düşürmez; aday BELIRSIZ (G6) olur
_SPECIAL = r"(?:(?P<ozel>[Mm]ükerrer|MÜKERRER|[Mm]ük\.|MÜK\.|[Gg]eçici|GEÇİCİ|[Ee]k|EK)" + _WS + r")?"
# Kanun adı EN ÇOK 8 sözcüktür. Son sözcük TAM olarak Kanun / Kanunu / Kanunun / Kanununun'dur (kesme işaretli ek
# alabilir) ve madde bu sözcüğün HEMEN ardından gelir. Önceki sözcükler BÜYÜK harfle başlar ya da "ve" / "ile"dir.
# Yazılan adın (`name`) numarayla UYUŞUP UYUŞMADIĞINA desen karar VERMEZ; bunu `_lookup` kayıttaki adla
# karşılaştırarak yapar (uyuşmayan ad "bulundu" gösterilemez).
_NAME_WORD = r"(?:[A-ZÇĞİÖŞÜÂÎÛ][\w'’-]*|ve|ile)"
_LAW_WORD = r"Kanun(?:u|un|unun)?(?:['’]n?un)?(?![\w'’-])"
_NUMBER_START = r"(?<![\w/.,-])(?P<no>" + _DIGIT + r"{3,4})" + _WS + r"sayılı" + _WS
_NUMBER_HEAD_RE = re.compile(
    _NUMBER_START + r"(?P<name>(?:" + _NAME_WORD + _WS + r"){0,7}?)" + _LAW_WORD + _WS + _SPECIAL + _ARTICLE
)

_HSPACE = r"[^\S\n]"    # satır sonu DIŞINDAKİ her boşluk (bölünemez / ince boşluk, sekme, satır başı ...)
_LETTER = r"[^\W\d_]"   # herhangi bir harf
_PAGE_SPACE = "[ \\t\\r\\f\\n" + chr(0xA0) + "]"
_DASHES = "\\-" + chr(0x2013) + chr(0x2014)  # tire, kısa çizgi, uzun çizgi (kaynakta benzer görünen karakter YOK)

# ---- cümle sınırı (yapısal; sabit uzunluk ölçütü YOK) ----
# cümle sonu adayı: boş satır ya da ". ! ? …" (+ kapanış işareti) ve ardından boşluk / metin sonu. Aday yalnız bir
# noktalama dizisinin BAŞINDA denenir (uzun "....." dizileri taramayı karesel yapmasın).
_BLANK_LINE_RE = re.compile(r"\n" + _HSPACE + r"*\n")
_SENTENCE_BREAK_RE = re.compile(r"\n" + _HSPACE + r"*\n\s*|(?<![.!?…])[.!?…]+[\"”’')\]]*(?:\s+|\Z)")

# ---- fıkra / bent anlatımı (katlanmış metinde; bkz. `_fold`) ----
# SÖZCÜK: fıkra / bent / paragraf / cümle (ekleriyle). Bu sözcük varsa "fıkra ya da bent anlatımı var" demek doğrudur.
_SUBUNIT_RE = re.compile(r"(?<![^\W_])(?:f[ıi]kra|ben(?:t|d[iı])|paragraf|c[uü]mle)")
# İPUCU: kısaltma ("f.1", "f 1", "fk.1", tek başına "f.", "fık.", "fk.") ya da eksik yazılmış "bend". Bunlar yalnız
# atfın ardı ONAYLI bir bitişse gerekçe (G5) sayılır; onaysız bitişte okunmayan yazımın kendisi zaten gerekçedir (G4).
_SUBUNIT_HINT_RE = re.compile(
    r"(?<![^\W_])(?:bend(?![iı])"
    r"|f(?:[ıi]?k)?\.?" + _HSPACE + r"?\d"
    r"|f(?:[ıi]?k)?\.(?![^\W_]))"
)
# 1 · 12 · 1a · a · aa · b1 · ii (katlanmış metinde "II" -> "ıı")
# Seçenekler ÖRTÜŞMEZ (her işaretin tek bir okunuşu vardır; art arda işaretlerde geri izleme üstel büyümesin):
# Roma rakamı yalnız 3-4 harfli ("iii", "viii"); 1-2 harfli olanları ("ii", "iv") harf seçeneği okur.
_UNIT = r"(?:\d{1,2}" + _LETTER + r"?|[iıvx]{3,4}|" + _LETTER + r"{1,2}\d{0,2})"
_DESIGNATOR = r"(?:\d{1,2}|[iıvx]{1,4}|" + _LETTER + r")(?![^\W_])"  # tek başına duran 1 · 12 · a · ii
# işaret: "(1)", "(a)", "[a]", "{a}", "«b»", "“b”", "(ii)", "(a-1)" ya da parantezi yalnız kapanan "1)", "a)"
_MARK_RE = re.compile(
    r"[(\[{«“‘\"']" + _HSPACE + r"*" + _UNIT + r"(?:[/.-]" + _UNIT + r"){0,2}" + _HSPACE + r"*[)\]}»”’\"']"
    r"|(?<![\w(\[/.-])" + _DESIGNATOR + r"\)"
)

# ---- sahipsiz kanun göstergesi (atıftan ÖNCE, aynı cümlede) ----
# çıplak sayı: bir harfe, rakama, noktaya, virgüle, bölüye ya da tireye bitişik OLMAYAN 3-4 haneli sayı. Ardından
# gelen virgül / nokta bir sayıyı sürdürmüyorsa ("2577, 6183 sayılı") sayı yine çıplaktır.
# Başında sıfır olan beş haneli sayı ("02577") da çıplak sayıdır.
_BARE_NUMBER_RE = re.compile(
    r"(?<![\w/.,-])(?:0" + _DIGIT + r"{4}|" + _DIGIT + r"{3,4})(?!\w)(?![.,/:-]" + _DIGIT + r")"
)
_SAYILI_RE = re.compile(r"(?<!\w)sayılı(?!\w)")  # katlanmış metinde
_CAPITAL_LAW_WORD_RE = re.compile(
    r"(?<![^\W\d_])(?:(?:Kanun|KANUN|Kânun|KÂNUN|Anayasa|ANAYASA)\w*"
    r"|(?:Yasa|YASA)(?:s[ıi]\w*|SI\w*|n[ıi]n|NIN|ya|y[ıi]|da|dan|lar\w*|LAR\w*)?(?!\w))"
)
# atfın başından HEMEN önce (araya yalnız boşluk, virgül, tire, bölü, "&", "+" ya da bağlaç girerek) tamamı büyük
# harfli, en az iki harfli (noktalı da yazılabilen: "G.V.K.") bir sözcük: tabloda olmayan bir kısaltma olabilir
# ("GVK ve İYUK m.7/1") ya da küçük harfle yazılmış bir "kanun" / "yasa" / "anayasa" sözcüğü
# ("vergi usul kanunu ve İYUK m.7/1")
_GLUE_CHARS = "[ \\t\\n" + chr(0xA0) + ",/&+" + _DASHES + "]"
_ADJACENT_LAW_RE = re.compile(  # her bağlaçtan sonra ara karakter gelmelidir: desenin TEK bir okunuşu vardır
    r"(?<![^\W\d_])(?<![^\W\d_]\.)"  # bir harfin ya da "harf + nokta"nın ardından başlamaz ("A.B.C." tek bir sözcüktür)
    r"(?:(?:[A-ZÇĞİÖŞÜÂÎÛ]\.?){2,}|[Kk]anun\w*|[Aa]nayasa\w*"
    r"|[Yy]asa(?:s[ıi]\w*|n[ıi]n|ya|y[ıi]|da|dan|lar\w*)?)(?:['’]\w+)?"
    "(?:" + _GLUE_CHARS + "|(?:[Vv]eyahut|[Vv]eya|[Vv]e|[Yy]ahut|[Yy]a da|[iİ]le)(?=" + _GLUE_CHARS + "))*\\Z"
)
# kanun göstergesinden HEMEN önce yazılmış "mükerrer / geçici / ek" (katlanmış metinde): "mükerrer İYUK m.7"
_SPECIAL_BEFORE_RE = re.compile(r"(?<!\w)(?:mükerrer|mük\.|geçici|ek)" + "[ \\t\\n" + chr(0xA0) + "]*\\Z")

# ---- atfın hemen ardı: ONAYLI bitişler ----
_PAGE_END_RE = re.compile(_PAGE_SPACE + r"*\Z")
_BLANK_AFTER_RE = re.compile(_HSPACE + r"*\n" + _HSPACE + r"*\n\s*")
_SUFFIX_RE = re.compile(  # katlanmış metinde; ek BÜTÜN olarak okunur ("'b" bir ek DEĞİLDİR)
    r"['’](?:" + "|".join(sorted(CASE_SUFFIXES, key=lambda suffix: (-len(suffix), suffix))) + r")(?![\w'’-])"
)
_CLOSERS_RE = re.compile(r"[)\]\"”’'»]+")
# TEK bir cümle sonu işareti; ardından metin sonu ya da boşluk + KÜÇÜK HARF OLMAYAN bir karakter ("m.7/1. fıkrası"
# bitiş değildir). Üç nokta ya da birden çok işaret ("…", "...") yalnız ardından BÜYÜK HARF geliyorsa bitiştir.
_SENTENCE_END_RE = re.compile(
    r"(?:[.!?](?![.!?…])[\"”’')\]»]*(?:" + _PAGE_SPACE + r"*\Z|\s+(?![\sa-zçğıöşüâîû]))"
    r"|[.!?…]+[\"”’')\]»]*(?:" + _PAGE_SPACE + r"*\Z|\s+(?=[A-ZÇĞİÖŞÜÂÎÛ])))"
)
_NEXT_WORDS = "|".join(sorted(ALLOWED_NEXT_WORDS, key=lambda word: (-len(word), word)))
_NEXT_WORD_RE = re.compile(_WS + r"(?:" + _NEXT_WORDS + r")(?![\w'’-])")  # katlanmış metinde
# izinli sözcüğün HEMEN ardında (araya yalnız boşluk / virgül / tire / tırnak / açılış parantezi ya da bitişik bir
# nokta girerek) tek başına duran bir harf ya da Roma rakamı, ya da sıra bildiren bir sayı: "m.7/1 uyarınca b",
# "m.7/1 hükmünün II", "m.7/1 uyarınca “b”", "m.7/1 uyarınca.b", "m.7/1 uyarınca 1.", "m.7/1 uyarınca 1 numaralı"
# (katlanmış metinde). "uyarınca 30 gün" ya da "uyarınca 10.02.2026 tarihinde" böyle bir işaret DEĞİLDİR.
_AFTER_WORD_MARK_RE = re.compile(
    "(?:[ \\t\\n" + chr(0xA0) + ",:;\"“”‘’'«(\\[" + _DASHES + "]|\\.(?=\\S))*"
    "(?:(?:" + _LETTER + r"|[iıvx]{1,4})(?![^\W_])"
    r"|\d{1,2}[/.-](?:" + _LETTER + r"|[iıvx]{1,4})(?![^\W_])"
    r"|\d{1,2}(?:\.(?!\d)|(?:['’]|" + _SPACE + r")?" + _ORDINAL + r"(?![^\W_])|" + _SPACE + r"+numaralı(?![^\W_])))"
)
_CONNECTOR_RE = re.compile(  # katlanmış metinde; bittiği yer YENİ bir atıf adayının başı olmalıdır
    _WS + r"(?:" + "|".join(sorted(CONNECTING_WORDS, key=lambda word: (-len(word), word))) + r")" + _WS
)
_LIST_MARK_RE = re.compile(r"[,;]")
_WS_RE = re.compile(_WS)
# Sonraki cümlenin başındaki İŞARET (katlanmış metinde): parantezli / tırnaklı "(b)", "(1-b)", "(3.a)", "(aa)", "“b”"
# ya da yalın "b", "1)", "III.", "1-b", "1/b", "b1". İşaret kesme işaretli bir hâl eki ("(b)'ye", "(1)'de") ve virgül
# alabilir; birden çok işaret art arda gelebilir ("(b) (c)"); işaret ile sözcük arasına tire girebilir ("(b) - uyarınca").
# Seçenekler ÖRTÜŞMEZ: tek harfli Roma rakamını ("v", "x") harf seçeneği okur.
_BARE_UNIT = r"(?:\d{1,2}" + _LETTER + r"?|[iıvx]{2,4}|" + _LETTER + r"\d{0,2})"
_OPENERS = r"[(\[\"“‘'«]"
_MARK_TOKEN = (
    r"(?:" + _OPENERS + r"+" + _UNIT + r"(?:[/.-]" + _UNIT + r")*"
    r"|" + _BARE_UNIT + r"(?:[/.-]" + _BARE_UNIT + r")*(?![^\W_]))"
    r"[)\].:\"”’'»]*"
    r"(?:['’](?:" + "|".join(sorted(CASE_SUFFIXES, key=lambda suffix: (-len(suffix), suffix))) + r")(?![\w'’-]))?[,;]?"
)
# sonraki cümle işaret(ler)le başlıyor VE ardından izinli devam sözcüklerinden biri geliyor ("(b) uyarınca",
# "(b)'ye göre", "(1-b) uyarınca", "(1)'de sayılan")
# işaretler birbirine boşlukla ya da "ve / ile / veya" ile bağlanabilir ("(a) ve (b) uyarınca")
_MARK_JOIN = r"(?:" + _WS + r"(?:(?:ve|ile|veya)" + _WS + r")?|(?=" + _OPENERS + r"))"
_NEXT_MARK_WORD_RE = re.compile(
    r"\s*(?:" + _MARK_TOKEN + _MARK_JOIN + r")+"
    "(?:[:" + _DASHES + "]" + _WS + ")?(?:" + _NEXT_WORDS + r")(?![\w'’-])"
)
# sonraki cümle(ler) YALNIZ işaret(ler)den ibaret ("(b)", "(1-b).", "(1). (b)."): ardından gelen cümleye de bakılır
_MARK_ONLY_RE = re.compile(
    r"\s*(?:" + _MARK_TOKEN + r"[!?]*(?:\s+(?:(?:ve|ile|veya)\s+)?|\Z|(?=" + _OPENERS + r")))+"
)

# ---- beklenen karakterler (atfın cümlesinde ve hemen sonraki cümlede başka karakter varsa G7) ----
_UNEXPECTED_CHAR_RE = re.compile(
    "[^0-9A-Za-zçğıöşüÇĞİÖŞÜâîûÂÎÛ \\t\\n\\r\\f" + chr(0xA0) + ".,;:!?…'’‘\"“”«»()\\[\\]/%&+" + _DASHES + "]"
)

_HYPHEN = "[-" + chr(0x2010) + chr(0x2011) + "]"  # tire, Unicode tiresi, bölünemez tire
_WRAP_HYPHEN_RE = re.compile(r"(?<=" + _LETTER + r")" + _HYPHEN + _HSPACE + r"*\n" + _HSPACE + r"*(?=" + _LETTER + r")")
_CIRCUMFLEX = str.maketrans("âîû", "aiu")


def _fold(text) -> str:
    """Türkçe harf katlama (İ->i, I->ı, küçük harf; şapkalı ünlü şapkasız). Yalnız KARŞILAŞTIRMA içindir;
    uzunluğu DEĞİŞTİRMEZ (katlanmış metindeki konum, özgün metindeki konumdur)."""
    return str(text).replace("İ", "i").replace("I", "ı").lower().translate(_CIRCUMFLEX)


def _ends_sentence(text: str, match) -> bool:
    """Bir cümle sonu ADAYI cümleyi bitiriyor mu? Kuşkulu durumda (ardından küçük harf; kısaltma ya da sıra
    sayısından sonraki nokta) BİTİRMEZ: cümle uzar ve uzayan cümlede daha çok şey aranır. Hata yönü "BELIRSIZ"dir,
    asla "bulundu" değil. (Atfın HEMEN ardındaki noktaya burada değil `_ending`de karar verilir.)"""
    words = text[max(0, match.start() - 64):match.start()].split()  # işaretten önceki sözcük (yalnız onu bulmak için)
    word = words[-1].lstrip("([{\"“'‘«") if words else ""
    last = word.rsplit(".", 1)[-1]
    # sayı ("3. Dairesi", "2577 ve … 6183"), kısa sözcük ("bkz.", "T.C.", "No.", "ve", "ile") ya da "sayılı": kuşkulu
    doubtful = word.isdigit() or (last.isalpha() and len(last) <= 4) or _fold(last) == "sayılı"
    marks = match.group(0).rstrip()
    if not marks:
        return not doubtful  # yalnız boş satır: sayıyla ya da kısa sözcükle biten satırdan sonra cümle sürüyor sayılır
    if _BLANK_LINE_RE.search(match.group(0)):
        return True  # noktalama + boş satır
    following = text[match.end():match.end() + 1]
    if following.islower():
        return False  # "1. fıkrası", "bkz. yukarıda": ardından küçük harfle süren nokta cümleyi bitirmez
    if (marks[0] == "…" or len(marks) - len(marks.lstrip(".!?…")) > 1) and following and not following.isupper():
        return False  # üç nokta / "..." yalnız ardından büyük harf geliyorsa bitirir ("2577 ve ... 6183 sayılı Kanun")
    return not doubtful


@dataclass(frozen=True)
class Recognizer:
    """Kısaltma tablosundan (Row 10; içe aktarılır) ve kayıttaki kısa adlardan türetilen desenler."""
    abbreviation_re: object         # "İYUK m.7/1"
    number_abbreviation_re: object  # "2577 sayılı İYUK m.7/1"
    known_abbreviation_re: object   # katlanmış metinde: sahipsiz kanun kısaltması (tablo + kayıttaki kısa adlar)


def build_recognizer(prefix_table, documents_index=None) -> Recognizer:
    """'I' harfi 'İ' olarak da yazılabilir. Bozuk tablo -> LegalCheckError."""
    keys = sorted((str(key) for key in prefix_table), key=lambda k: (-len(k), k))
    if not keys or not all(re.fullmatch(r"[A-ZÇĞİÖŞÜ]{2,10}", key) for key in keys):
        raise LegalCheckError()
    alternatives = "|".join(re.escape(key).replace("I", "[Iİ]") for key in keys)
    head = r"(?P<abbr>" + alternatives + r")(?:['’]\w+)?" + _WS + _SPECIAL + _ARTICLE
    known = set(keys)
    for document in (documents_index or {}).values():
        short_title = document.get("short_title") if isinstance(document, dict) else None
        if not isinstance(short_title, str) or not document.get("kanun_no") or short_title == short_title.upper():
            continue  # kanun olmayan kayıt ya da tümü büyük harfle yazılmış ad: içinden kısaltma çıkarılmaz
        known.update(re.findall(r"(?<![^\W\d_])[A-ZÇĞİÖŞÜ]{2,10}(?![^\W\d_])", short_title))
    folded = sorted({_fold(variant) for key in known
                     for variant in (key, key.replace("I", "İ"), key.replace("İ", "I"))}, key=lambda k: (-len(k), k))
    return Recognizer(
        abbreviation_re=re.compile(r"(?<!\w)" + head),
        number_abbreviation_re=re.compile(_NUMBER_START + head),
        known_abbreviation_re=re.compile(r"(?<!\w)(?:" + "|".join(re.escape(key) for key in folded) + r")(?!\w)"),
    )


@dataclass(frozen=True)
class _PageScan:
    text: str
    folded: str
    starts: list    # cümleyi bitiren işaretlerin başladığı konumlar
    ends: list      # ... ve sonraki cümlenin başladığı konumlar (aynı sırada)
    subunits: list  # fıkra / bent / paragraf / cümle sözcüklerinin konumları
    hints: list     # fıkra / bent kısaltmalarının ("f.", "fk.1") ve eksik yazılmış "bend"in konumları
    marks: list     # "(1)", "(a)", "a)" işaretlerinin konumları
    orphans: list   # sahipsiz kanun göstergesi ADAYLARI (çıplak sayı, "sayılı", kısaltma, büyük harfli Kanun / Yasa)
    odd: list       # beklenmeyen karakterlerin konumları


def _scan_page(text: str, recognizer: Recognizer) -> _PageScan:
    """Bir sayfa için TEK geçişte çıkarılan, sıralı konum listeleri (her aday bunlarda ikili aramayla denetlenir).

    Cümle; boş satırda, metnin sonunda ya da `_ends_sentence`in kabul ettiği bir ". ! ? …" işaretinde biter.
    Fıkra / bent sözcükleri hem metnin kendisinde hem de görünmez karakterler (yumuşak tire, sıfır genişlikli
    boşluk, birleşen işaret) ile satır sonu tiresi ("fık-<satır sonu>rası") ÇIKARILMIŞ hâlinde aranır."""
    folded = _fold(text)
    starts, ends = [], []
    for match in _SENTENCE_BREAK_RE.finditer(text):
        if _ends_sentence(text, match):
            starts.append(match.start())
            ends.append(match.end())
    dropped = set()
    for match in _WRAP_HYPHEN_RE.finditer(folded):
        dropped.update(range(match.start(), match.end()))
    kept = [index for index, char in enumerate(folded)
            if index not in dropped and unicodedata.category(char) not in ("Cf", "Mn")]
    compact = "".join(folded[index] for index in kept)
    subunits = {match.start() for match in _SUBUNIT_RE.finditer(folded)}
    subunits.update(kept[match.start()] for match in _SUBUNIT_RE.finditer(compact))
    hints = {match.start() for match in _SUBUNIT_HINT_RE.finditer(folded)}
    hints.update(kept[match.start()] for match in _SUBUNIT_HINT_RE.finditer(compact))
    orphans = {match.start() for match in _BARE_NUMBER_RE.finditer(text)}
    orphans.update(match.start() for match in _SAYILI_RE.finditer(folded))
    orphans.update(match.start() for match in recognizer.known_abbreviation_re.finditer(folded))
    orphans.update(match.start() for match in _CAPITAL_LAW_WORD_RE.finditer(text))
    return _PageScan(
        text=text, folded=folded, starts=starts, ends=ends, subunits=sorted(subunits), hints=sorted(hints),
        marks=[match.start() for match in _MARK_RE.finditer(folded)], orphans=sorted(orphans),
        odd=[match.start() for match in _UNEXPECTED_CHAR_RE.finditer(text)],
    )


def _any_between(positions: list, low: int, high: int) -> bool:
    """Sıralı `positions` içinde [low, high) aralığına düşen bir konum var mı?"""
    index = bisect_left(positions, low)
    return index < len(positions) and positions[index] < high


def _ending(scan: _PageScan, pos: int, candidate_starts: set):
    """Atfın (`pos`ta biter) hemen ardı ONAYLI bir bitiş mi? Dönüş: (onaylı mı, ekin / kapanış işaretinin bittiği
    yer, cümlenin bittiği yer, sonraki cümlenin başladığı yer, izinli sözcüğün bittiği yer). Üçüncü ve dördüncü yalnız
    atfın hemen ardında cümle BİTİYORSA doludur; değilse None'dır ve cümle sınırı sayfanın cümle listesinden bulunur.
    Sonuncusu yalnız atıf izinli bir sözcükle sürüyorsa doludur.

    Onaylı bitişler (KAPALI küme): sayfa sonu / boş satır · cümle sonu işareti · hâl eki · kapanış parantezi / tırnağı ·
    izinli devam sözcüğü · virgül / noktalı virgül + (izinli sözcük | yeni atıf) · "ve / ile / veya" + yeni atıf."""
    text, folded, size = scan.text, scan.folded, len(scan.text)
    suffix = _SUFFIX_RE.match(folded, pos)
    after = suffix.end() if suffix else pos
    closers = _CLOSERS_RE.match(text, after)
    if closers:
        after = closers.end()
    here = after
    list_mark = _LIST_MARK_RE.match(text, here)
    if list_mark:
        here = list_mark.end()
    if _PAGE_END_RE.match(text, here):
        return True, after, size, size, None
    blank = _BLANK_AFTER_RE.match(text, here)
    if blank:
        return True, after, here, blank.end(), None
    if not list_mark:
        ended = _SENTENCE_END_RE.match(text, here)
        if ended:
            return True, after, here, ended.end(), None
    word = _NEXT_WORD_RE.match(folded, here)
    if word:
        return True, after, None, None, word.end()
    bridge = _WS_RE.match(text, here) if list_mark else _CONNECTOR_RE.match(folded, here)
    return bridge is not None and bridge.end() in candidate_starts, after, None, None, None


def _next_sentence(scan: _PageScan, resume: int, cache: dict) -> tuple:
    """`resume`ta başlayan cümle için (bittiği yer, içinde fıkra / bent SÖZCÜĞÜ var mı, içinde kısaltma ya da
    "işaret + izinli sözcük" başlangıcı var mı). Cümle yalnız işaret(ler)den ibaretse ("(b)", "(1-b).") bir sonraki
    cümle de aynı aralığa katılır. Aynı cümleyi paylaşan atıflar için sonuç BİR kez hesaplanır (`cache`)."""
    if resume not in cache:
        size = len(scan.text)
        index = bisect_left(scan.starts, resume)
        next_stop = scan.starts[index] if index < len(scan.starts) else size
        only_marks = _MARK_ONLY_RE.match(scan.folded, resume)
        if only_marks and next_stop < size and only_marks.end() >= next_stop:
            index = bisect_left(scan.starts, only_marks.end())  # işaretlerden SONRA başlayan ilk cümlenin sonu
            next_stop = scan.starts[index] if index < len(scan.starts) else size
        cache[resume] = (
            next_stop, _any_between(scan.subunits, resume, next_stop),
            _any_between(scan.hints, resume, next_stop) or bool(_NEXT_MARK_WORD_RE.match(scan.folded, resume)),
        )
    return cache[resume]


def _context_reasons(scan: _PageScan, start: int, end: int, previous_end: int, candidate_starts: set, special,
                     next_cache: dict) -> tuple:
    """Bir atıf adayının ÇEVRESİNDEN doğan "BELIRSIZ" gerekçeleri (G3, G4, G5, G6, G7). Boş dönüş = çevre temiz.

      G3: aynı cümlede, bir önceki adayın bittiği yerden (yoksa cümle başından) bu adayın başına kadar sahipsiz bir
          kanun göstergesi var -> madde hangi kanuna ait, ayırt edilemez ("2577 ya da 6183 sayılı Kanun m.58/1");
      G4: atfın hemen ardı onaylı bitişlerden biri değil ("m.7/1(b)", "m.1 3. f.", "m.7/1 mükerrer", "m.7 ve m.8");
      G5: cümlenin devamında fıkra / bent sözcüğü ya da "(1)" gibi bir işaret; izinli sözcüğün hemen ardında tek
          başına bir harf / Roma rakamı ("uyarınca b"); hemen sonraki cümlede fıkra / bent sözcüğü; ya da sonraki
          cümle "(b) uyarınca" gibi başlıyor;
      G6: kanun göstergesi ile madde arasında ya da kanun göstergesinden hemen önce "mükerrer / geçici / ek";
      G7: atfın cümlesinde ya da hemen sonraki cümlede beklenmeyen bir karakter.

    Sonraki BAĞIMSIZ cümlede yalnız "(1)" gibi bir işaret (ör. "… m.7/1. (1) numaralı ekte …") gerekçe DEĞİLDİR."""
    size = len(scan.text)
    index = bisect_right(scan.ends, start) - 1
    own_start = scan.ends[index] if index >= 0 else 0
    gap_start = max(own_start, previous_end)
    reasons = set()
    if special or _SPECIAL_BEFORE_RE.search(scan.folded, gap_start, start):
        reasons.add(REASON_SPECIAL_ARTICLE)
    if _any_between(scan.orphans, gap_start, start) or _ADJACENT_LAW_RE.search(scan.text, gap_start, start):
        reasons.add(REASON_OTHER_LAW_BEFORE)
    approved, after, stop, resume, word_end = _ending(scan, end, candidate_starts)
    if not approved:
        reasons.add(REASON_UNREAD_ENDING)
    if stop is None:
        index = bisect_left(scan.starts, after)
        stop, resume = (scan.starts[index], scan.ends[index]) if index < len(scan.starts) else (size, size)
    next_stop, next_word, next_hint = _next_sentence(scan, resume, next_cache)
    if (_any_between(scan.subunits, own_start, start) or _any_between(scan.subunits, after, stop) or next_word):
        # fıkra / bent / paragraf / cümle SÖZCÜĞÜ - atfın cümlesinde (atıftan ÖNCE ya da sonra) ya da hemen sonraki
        # cümlede: her durumda gerekçe ("7. maddenin 1. fıkrasının (b) bendi (İYUK m.7/1) uyarınca")
        reasons.add(REASON_SUBUNIT_NEARBY)
    elif approved and (
            _any_between(scan.hints, own_start, start)
            or _any_between(scan.hints, after, stop) or _any_between(scan.marks, after, stop)
            or (word_end is not None and _AFTER_WORD_MARK_RE.match(scan.folded, word_end)) or next_hint):
        # işaret / kısaltma yalnız ONAYLI bir bitişten sonra ayrı bir gerekçedir; onaysız bitişte (G4) okunmayan
        # yazımın kendisi odur ve gerekçe cümlesi ayrıca gösterilmez
        reasons.add(REASON_SUBUNIT_NEARBY)
    if _any_between(scan.odd, own_start, next_stop):
        reasons.add(REASON_UNEXPECTED_CHARACTER)
    return tuple(code for code in REASON_ORDER if code in reasons)


@dataclass(frozen=True)
class RawCitation:
    start: int
    end: int
    text: str          # boşluk daraltılmış eşleşen metin
    law_number: object  # "2577" veya None
    abbreviation: object  # "IYUK" veya None (numarayla BİRLİKTE de yazılmış olabilir: "2577 sayılı İYUK")
    madde: str
    fikra: object
    bent: object
    law_name: str = ""  # numaradan sonra, "Kanun" sözcüğünden ÖNCE yazılan ad (boşluk daraltılmış); yoksa ""
    reasons: tuple = ()  # atfın ÇEVRESİNDEN doğan "BELIRSIZ" gerekçeleri (boş = çevre temiz)


def find_citations(page_text: str, recognizer: Recognizer) -> list:
    """Bir sayfanın metnindeki kanun atfı ADAYLARI (başlangıç sırasıyla; örtüşen olursa ilki kalır). Her adayın
    çevresi denetlenir; çevresi temiz olmayan aday listeden DÜŞMEZ, `reasons` ile döner (raporda "Belirsiz")."""
    text = str(page_text)
    found = [(match, match.group("no"), None, " ".join(match.group("name").split()))
             for match in _NUMBER_HEAD_RE.finditer(text)]
    found += [(match, match.group("no"), match.group("abbr").replace("İ", "I"), "")
              for match in recognizer.number_abbreviation_re.finditer(text)]
    found += [(match, None, match.group("abbr").replace("İ", "I"), "")
              for match in recognizer.abbreviation_re.finditer(text)]
    found.sort(key=lambda item: (item[0].start(), item[0].end()))
    accepted, last_end = [], -1
    for item in found:
        if item[0].start() >= last_end:
            accepted.append(item)
            last_end = item[0].end()
    if not accepted:
        return []
    if len(accepted) > MAX_CITATIONS:
        raise LegalCheckError()  # sınırın üstündeki sayfa hiç denetlenmez (kırpılmış liste de gösterilmez)
    scan = _scan_page(text, recognizer)
    candidate_starts = {item[0].start() for item in accepted}
    result, previous_end, next_cache = [], 0, {}
    for match, number, abbreviation, law_name in accepted:
        reasons = _context_reasons(scan, match.start(), match.end(), previous_end, candidate_starts,
                                   match.group("ozel"), next_cache)
        previous_end = match.end()
        result.append(RawCitation(
            start=match.start(), end=match.end(), text=" ".join(match.group(0).split()),
            law_number=number, abbreviation=abbreviation,
            madde=str(int(match.group("madde_a") or match.group("madde_b"))),
            fikra=str(int(match.group("fikra"))) if match.group("fikra") else None,
            bent=match.group("bent") or None, law_name=law_name, reasons=reasons,
        ))
    return result


# ----------------------------------------------------------------
# Motor (Legal Knowledge Engine + Row 9 R4) - enjekte edilebilir
# ----------------------------------------------------------------


@dataclass(frozen=True)
class LegalEngine:
    resolve: object          # (document_id, madde, fikra, bent) -> dict (legal_research_policy.resolve_provision_locator)
    documents_index: dict    # document_id -> documents.json kaydı
    prefix_table: dict       # kısaltma -> document_id (Row 10 tablosu)
    issue_rule: object       # fact_index -> aday listesi (issue_spotting_policy.apply_rule_legal_reference_fact)
    finalize: object         # aday listesi -> issue_id'li liste (issue_spotting_policy.finalize_candidates)
    versions: dict           # {"issue_policy": "...", "research_policy": "..."}
    digest: object           # () -> {"provisions_sha256": "...", "documents_sha256": "..."}
    baseline: object = None  # yükleme anındaki özet (kanun dizini BU baytlardan); analiz boyunca aynı kalmalı


def _sha256_file(path) -> str:
    with open(str(path), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def load_engine() -> LegalEngine:
    """Gerçek motor. Herhangi bir yükleme/biçim hatası -> LegalCheckError (kapalı kod)."""
    try:
        import issue_spotting_policy as issue_policy
        import legal_research_policy as research_policy
        import provision_repository as repository

        provisions_path = Path(repository.PROVISIONS_PATH)
        documents_path = Path(research_policy.LEGAL_DOCUMENTS_PATH)

        def digest():
            return {"provisions_sha256": _sha256_file(provisions_path),
                    "documents_sha256": _sha256_file(documents_path)}

        baseline = {}
        for path, key in ((provisions_path, "provisions"), (documents_path, "documents")):
            with open(str(path), "rb") as handle:
                data = handle.read()
            content = json.loads(data.decode("utf-8"))
            if not isinstance(content, dict) or not isinstance(content.get(key), list):
                raise LegalCheckError()
            baseline[key + "_sha256"] = hashlib.sha256(data).hexdigest()
        documents_index = research_policy.load_legal_documents_index()
        if not isinstance(documents_index, dict) or not documents_index:
            raise LegalCheckError()
        if digest() != baseline:  # kanun dizini okunurken kayıt değişti: dizin hangi baytlara ait belirsiz
            raise LegalCheckError()

        def resolve(document_id, madde, fikra, bent):
            return research_policy.resolve_provision_locator(
                document_id, madde, fikra, bent, temporal_mode="neutral")

        return LegalEngine(
            resolve=resolve,
            documents_index=dict(documents_index),
            prefix_table=dict(research_policy.CITATION_PREFIX_TO_DOCUMENT_ID),
            issue_rule=issue_policy.apply_rule_legal_reference_fact,
            finalize=issue_policy.finalize_candidates,
            versions={"issue_policy": str(issue_policy.ISSUE_SPOTTING_POLICY_VERSION),
                      "research_policy": str(research_policy.LEGAL_RESEARCH_POLICY_VERSION)},
            digest=digest,
            baseline=baseline,
        )
    except LegalCheckError:
        raise
    except Exception:
        raise LegalCheckError() from None


# ----------------------------------------------------------------
# Sonuç nesneleri
# ----------------------------------------------------------------


@dataclass(frozen=True)
class Citation:
    cit_id: str
    doc_id: str
    page: int
    start: int
    end: int
    text: str
    law_number: object
    abbreviation: object
    document_id: object       # kayıttaki kanun kimliği veya None
    law_title: object         # kayıttaki kısa ad veya None
    madde: str
    fikra: object
    bent: object
    status: str
    provision_id: object      # KAYITTA_BULUNDU ise tek hüküm kimliği
    provision_locator: object  # (madde, fıkra, bent) kayıttaki
    record_state: object      # kaydın doğrulama durumu (verified / partially_verified / unverified / ...)
    linked_fact_ids: tuple    # alıntısı bu atfı KAPSAYAN, olgu kaydına yazılmış bulgular
    reasons: tuple = ()       # BELIRSIZ ise kapalı gerekçe kodları (REASON_ORDER sırasıyla)


@dataclass(frozen=True)
class IssueCandidate:
    issue_id: str
    title: str
    description: str
    rule_id: str
    source_fact_id: str
    citation_ids: tuple


@dataclass(frozen=True)
class LegalAnalysis:
    citations: tuple
    issues: tuple
    unparsed_fact_ids: tuple   # dayanak (legal_reference) bulgusu; alıntısında tanınan atıf yok
    engine_info: dict


# ----------------------------------------------------------------
# Kayıtla karşılaştırma
# ----------------------------------------------------------------


def _law_title(documents_index, document_id):
    document = documents_index.get(document_id)
    if not isinstance(document, dict):
        return None
    title = document.get("short_title") or document.get("title")
    return str(title) if title else None


def _document_for_number(documents_index, number: str):
    """Kanun numarası -> kayıttaki TEK belge kimliği. Dönüş: (durum, document_id)."""
    ids = sorted(
        str(document_id) for document_id, document in documents_index.items()
        if isinstance(document, dict) and str(document.get("kanun_no") or "").strip() == number
    )
    if not ids:
        return "yok", None
    if len(ids) > 1:
        return "belirsiz", None
    return "tek", ids[0]


_FOLDED_LAW_WORD_RE = re.compile(r"kanun(?:u|un|unun)?\Z")
_CONNECTORS = frozenset({"ve", "ile", "veya", "yahut", "veyahut", "ya", "da", "de"})


def _registered_name_heads(document: dict, number: str) -> set:
    """Kayıttaki kanun adının ("title", "short_title") 'Kanun' sözcüğünden ÖNCEKİ sözcükleri (katlanmış).
    "5604 sayılı Mali Tatil Kanunu" gibi numarayla başlayan ad, numara AYNIYSA numarasız karşılaştırılır.
    Sonu 'Kanun' sözcüğü olmayan ad ("2577 sayılı İYUK") karşılaştırmaya girmez."""
    heads = set()
    for key in ("title", "short_title"):
        value = document.get(key)
        if not isinstance(value, str):
            continue
        tokens = _fold(value).split()
        if len(tokens) >= 2 and tokens[0] == number and tokens[1] == "sayılı":
            tokens = tokens[2:]
        if len(tokens) >= 2 and _FOLDED_LAW_WORD_RE.match(tokens[-1]):
            heads.add(tuple(tokens[:-1]))
    return heads


def _name_is_plain(tokens: tuple) -> bool:
    """Yazılan adda bağlaç ("Ve", "İle") ya da ikinci bir kanun / yasa sözcüğü YOK mu? (Varsa madde, numarası
    yazılı kanuna değil araya giren başka bir kanuna ait olabilir.)"""
    return not any(token in _CONNECTORS or token.startswith(("kanun", "yasa")) for token in tokens)


def _text_or_none(value):
    return None if value is None else str(value)


def _unit(value):
    """Madde / fıkra / bent değeri: boş -> None; değilse kırpılmış, küçük harfli metin (birebir karşılaştırma için)."""
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def _abbreviation_document(engine: LegalEngine, abbreviation):
    document_id = engine.prefix_table.get(abbreviation)
    if not isinstance(document_id, str) or not document_id:
        raise LegalCheckError()
    return document_id


def _lookup(engine: LegalEngine, raw: RawCitation) -> dict:
    """Bir atıf adayı için kayıt durumu. Beklenmeyen dönüş biçimi -> LegalCheckError.

    Önce KANUN belirlenir (numara, yazılan ad, kısaltma birbiriyle ve kayıtla çelişmemelidir). Kanunda ya da atfın
    çevresinde (`raw.reasons`) bir gerekçe varsa sonuç BELIRSIZ'dir ve madde kayıtta ARANMAZ: "bulundu" yalnız
    çevresi temiz, kanunu tek ve çelişkisiz, birimi kayıttakiyle BİREBİR aynı olan atıf için gösterilir."""
    base = {"document_id": None, "law_title": None, "status": STATUS_NO_LAW, "provision_id": None,
            "provision_locator": None, "record_state": None, "reasons": ()}
    reasons = set(raw.reasons)
    document_id, registered = None, False
    if raw.law_number is not None:
        state, by_number = _document_for_number(engine.documents_index, raw.law_number)
        if state == "belirsiz":
            reasons.add(REASON_REGISTER_AMBIGUOUS)  # aynı numaralı birden fazla kayıt
        elif raw.abbreviation is not None:
            by_abbreviation = _abbreviation_document(engine, raw.abbreviation)
            abbreviation_registered = by_abbreviation in engine.documents_index
            if state == "tek" and abbreviation_registered and by_number == by_abbreviation:
                document_id, registered = by_number, True
            elif state == "tek" or abbreviation_registered:
                # numara ile kısaltma aynı kayıtlı kanunu göstermiyor ("6183 sayılı İYUK m.7/1", "213 sayılı İYUK m.7/1")
                reasons.add(REASON_ABBREVIATION_CONFLICT)
        elif state == "tek":
            document_id, registered = by_number, True
            name = tuple(_fold(raw.law_name).split())
            if name and name not in _registered_name_heads(engine.documents_index[document_id], raw.law_number):
                # numara kayıtlı, ama belgede yazılan ad kayıttaki ad DEĞİL ("2577 sayılı … Vergi Usul Kanunu m.7/1")
                reasons.add(REASON_NAME_MISMATCH)
        elif not _name_is_plain(tuple(_fold(raw.law_name).split())):
            # numara kayıtta yok; adın içinde bağlaç / ikinci kanun sözcüğü var: madde başka bir kanuna ait olabilir
            reasons.add(REASON_NAME_CONNECTOR)
    else:
        document_id = _abbreviation_document(engine, raw.abbreviation)
        registered = document_id in engine.documents_index
    if registered:
        base["document_id"] = document_id
        base["law_title"] = _law_title(engine.documents_index, document_id)
    if reasons:
        return dict(base, status=STATUS_AMBIGUOUS, reasons=tuple(code for code in REASON_ORDER if code in reasons))
    if document_id is None:
        return base  # numarası (ve varsa kısaltması) kayıtta olmayan kanun: çözümleyici ÇAĞRILMAZ
    try:
        result = engine.resolve(document_id, raw.madde, raw.fikra, raw.bent)
    except Exception:
        raise LegalCheckError() from None
    if (not isinstance(result, dict) or not isinstance(result.get("finding_status"), str)
            or not isinstance(result.get("resolved_provision_ids"), list)):
        raise LegalCheckError()
    finding = result["finding_status"]
    if finding == "not_found":
        return dict(base, status=STATUS_NO_PROVISION if registered else STATUS_NO_LAW)
    if finding not in _RESOLVED:
        return dict(base, status=STATUS_AMBIGUOUS, reasons=(REASON_REGISTER_AMBIGUOUS,))
    ids = sorted({str(x) for x in result["resolved_provision_ids"] if isinstance(x, str) and x})
    selected = result.get("selected_provision")
    if not ids or not isinstance(selected, dict) or not registered:
        raise LegalCheckError()  # "çözüldü" ama kimlik/kayıt yok: tutarsız motor çıktısı
    if len(ids) > 1:
        return dict(base, status=STATUS_AMBIGUOUS, reasons=(REASON_REGISTER_AMBIGUOUS,))
    locator = selected.get("locator") if isinstance(selected.get("locator"), dict) else {}
    registered_unit = (_unit(locator.get("madde")), _unit(locator.get("fikra")), _unit(locator.get("bent")))
    if registered_unit != (_unit(raw.madde), _unit(raw.fikra), _unit(raw.bent)):
        # Kayıt, atıfta yazılan birimin kendisi DEĞİL (ör. "m.7/1-b" için yalnız üst fıkra m.7/1 kayıtlı):
        # yazılım başka bir birimi onun yerine "bulundu" diye göstermez.
        return dict(base, status=STATUS_NO_PROVISION)
    return dict(
        base, status=STATUS_FOUND, provision_id=ids[0],
        provision_locator=registered_unit,
        record_state=_text_or_none(selected.get("verification_state")),
    )


# ----------------------------------------------------------------
# Olgu kaydı (vaka dizininden; sonuç kaydıyla ÇAPRAZ denetlenir)
# ----------------------------------------------------------------


def _bad_record():
    raise DemoError("SONUC_KAYDI_GECERSIZ")


def load_fact_index(case_dir, record: dict) -> dict:
    """fact_id -> {"fact": olgu, "document_id": belge}. Olgu dosyaları, sonuç kaydındaki YAZILMIŞ
    bulgu/atıflarla birebir aynı olmalıdır (kimlik kümesi, tür, ifade, sayfa, alıntı); değilse RET."""
    case_dir = Path(case_dir)
    expected = {}
    for item in record["findings"]:
        if item["written"]:
            expected[item["fact_id"]] = (item["doc_id"], item["fact_kind"], item["statement"], item["page"], item["excerpt"])
    for item in record["missing_refs"]:
        if item["citation_written"]:
            expected[item["fact_id"]] = (item["referenced_in_doc"], "evidence_reference", None, item["page"], item["excerpt"])
    index = {}
    for doc in record["documents"]:
        relative_path = Path("documents") / doc["doc_id"] / "extractions" / "facts.json"
        path = resolve_case_file(case_dir, relative_path, allow_missing=True)
        wanted = [fact_id for fact_id, value in expected.items() if value[0] == doc["doc_id"]]
        if path is None:
            if wanted:
                _bad_record()
            continue
        content = None
        try:
            with open(str(path), "rb") as handle:
                data = handle.read(MAX_FACTS_BYTES + 1)
            if len(data) <= MAX_FACTS_BYTES:  # sınırı aşan dosya okunmuş SAYILMAZ
                content = json.loads(data.decode("utf-8"))
        except (OSError, ValueError):
            content = None
        if not isinstance(content, dict) or not isinstance(content.get("facts"), list):
            _bad_record()
        for fact in content["facts"]:
            source = fact.get("source") if isinstance(fact, dict) else None
            fact_id = fact.get("fact_id") if isinstance(fact, dict) else None
            if (not isinstance(fact_id, str) or not _FACT_ID_RE.match(fact_id) or fact_id in index
                    or fact_id not in expected or not isinstance(source, dict)):
                _bad_record()
            doc_id, kind, statement, page, excerpt = expected[fact_id]
            if (doc_id != doc["doc_id"] or fact.get("fact_kind") != kind
                    or not isinstance(fact.get("statement"), str)
                    or (statement is not None and fact.get("statement") != statement)
                    or type(source.get("page")) is not int or source.get("page") != page
                    or source.get("text_excerpt") != excerpt):
                _bad_record()
            index[fact_id] = {"fact": fact, "document_id": doc["doc_id"]}
    if set(index) != set(expected):
        _bad_record()
    return index


# ----------------------------------------------------------------
# Analiz
# ----------------------------------------------------------------


def _issue_candidates(engine: LegalEngine, fact_index: dict, citations_by_fact: dict) -> tuple:
    try:
        raw = engine.finalize(engine.issue_rule(fact_index))
    except Exception:
        raise LegalCheckError() from None
    if not isinstance(raw, list):
        raise LegalCheckError()
    legal_fact_ids = [fact_id for fact_id, entry in fact_index.items()
                      if entry["fact"].get("fact_kind") == "legal_reference"]
    issues, seen_ids, seen_facts = [], set(), []
    for item in raw:
        if not isinstance(item, dict):
            raise LegalCheckError()
        issue_id, title, description = item.get("issue_id"), item.get("title"), item.get("description")
        rule_id, sources = item.get("trigger_rule_id"), item.get("source_fact_ids")
        if (not isinstance(issue_id, str) or not _ISSUE_ID_RE.match(issue_id) or issue_id in seen_ids
                or not isinstance(title, str) or not title.strip() or len(title) > MAX_ISSUE_TEXT_CHARS
                or not isinstance(description, str) or not description.strip() or len(description) > MAX_ISSUE_TEXT_CHARS
                or not isinstance(rule_id, str) or not re.fullmatch(r"[a-z0-9_]{3,100}", rule_id)
                or not isinstance(sources, list) or len(sources) != 1 or sources[0] not in legal_fact_ids
                or item.get("status") != "candidate" or item.get("requires_human_review") is not True):
            raise LegalCheckError()
        seen_ids.add(issue_id)
        seen_facts.append(sources[0])
        issues.append(IssueCandidate(
            issue_id=issue_id, title=title, description=description, rule_id=rule_id,
            source_fact_id=sources[0], citation_ids=tuple(citations_by_fact.get(sources[0], ())),
        ))
    if sorted(seen_facts) != sorted(legal_fact_ids):  # her dayanak bulgusu için TAM bir aday (sessiz düşme/çoğalma yok)
        raise LegalCheckError()
    return tuple(issues)


def analyze(case_dir, data, engine: LegalEngine) -> LegalAnalysis:
    """`data` = demo_p1_report.ReportData (sonuç kaydı + sayfa metinleri). Diske YAZMAZ."""
    if not isinstance(engine, LegalEngine):
        raise LegalCheckError()
    if not data.text_integrity_verified:
        raise MissingTextDigestError()
    record = data.record
    try:
        digest_before = engine.digest()
        recognizer = build_recognizer(engine.prefix_table, engine.documents_index)
    except LegalCheckError:
        raise
    except Exception:
        raise LegalCheckError() from None
    if (not isinstance(digest_before, dict) or set(digest_before) != {"provisions_sha256", "documents_sha256"}
            or not all(isinstance(v, str) and _SHA_RE.match(v) for v in digest_before.values())):
        raise LegalCheckError()
    if engine.baseline is not None and digest_before != engine.baseline:
        raise LegalCheckError()  # motor yüklendikten sonra kayıt değişti: kanun dizini eski baytlara ait

    fact_index = load_fact_index(case_dir, record)

    # olgu kaydına YAZILMIŞ bulguların kendi sayfalarındaki alıntı aralıkları
    spans = {}
    for item in record["findings"]:
        if item["match"] != MATCH_OK:
            continue
        pages = data.pages_by_doc[item["doc_id"]]
        span = find_excerpt(pages[item["page"] - 1], item["excerpt"]) if 1 <= item["page"] <= len(pages) else None
        if span is None:
            _bad_record()  # kayıt "eşleşti" diyor ama sayfa metninde yok: tutarsız vaka
        spans.setdefault((item["doc_id"], item["page"]), []).append((span, item["fact_id"]))

    citations, citations_by_fact = [], {}
    for doc in record["documents"]:
        for page_number, page_text in enumerate(data.pages_by_doc[doc["doc_id"]], start=1):
            for order, raw in enumerate(find_citations(page_text, recognizer), start=1):
                if len(citations) >= MAX_CITATIONS:
                    raise LegalCheckError()
                linked = tuple(
                    fact_id for (start, end), fact_id in spans.get((doc["doc_id"], page_number), [])
                    if start <= raw.start and raw.end <= end
                )
                cit_id = f"k_{doc['doc_id']}_s{page_number}_{order}"
                looked = _lookup(engine, raw)
                if (looked["status"] == STATUS_AMBIGUOUS) != bool(looked["reasons"]):
                    raise LegalCheckError()  # her BELIRSIZ bir gerekçe taşır; başka hiçbir durum taşımaz
                citations.append(Citation(
                    cit_id=cit_id, doc_id=doc["doc_id"], page=page_number, start=raw.start, end=raw.end,
                    text=raw.text, law_number=raw.law_number, abbreviation=raw.abbreviation,
                    document_id=looked["document_id"], law_title=looked["law_title"],
                    madde=raw.madde, fikra=raw.fikra, bent=raw.bent, status=looked["status"],
                    provision_id=looked["provision_id"], provision_locator=looked["provision_locator"],
                    record_state=looked["record_state"], linked_fact_ids=linked, reasons=looked["reasons"],
                ))
                for fact_id in linked:
                    citations_by_fact.setdefault(fact_id, []).append(cit_id)

    issues = _issue_candidates(engine, fact_index, citations_by_fact)
    unparsed = tuple(issue.source_fact_id for issue in issues if not issue.citation_ids)

    try:
        digest_after = engine.digest()
    except Exception:
        raise LegalCheckError() from None
    if digest_after != digest_before:  # denetim sırasında kayıt değişti: sonuç hangi kayda ait belirsiz
        raise LegalCheckError()
    versions = engine.versions if isinstance(engine.versions, dict) else {}
    info = {
        "provisions_sha256": digest_before["provisions_sha256"],
        "documents_sha256": digest_before["documents_sha256"],
        "issue_policy": str(versions.get("issue_policy", "")),
        "research_policy": str(versions.get("research_policy", "")),
        "recognizer": RECOGNIZER_VERSION,
        "abbreviations": tuple(sorted(str(key) for key in engine.prefix_table)),
    }
    return LegalAnalysis(tuple(citations), issues, unparsed, info)


def summary_counts(analysis: LegalAnalysis) -> dict:
    return {
        "issues": len(analysis.issues),
        "citations": len(analysis.citations),
        "citations_found": sum(1 for c in analysis.citations if c.status == STATUS_FOUND),
        "citations_ambiguous": sum(1 for c in analysis.citations if c.status == STATUS_AMBIGUOUS),
    }

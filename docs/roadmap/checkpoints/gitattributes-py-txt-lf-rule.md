# `.gitattributes` — `*.py` and `*.txt` Checked Out with LF (Record Only)

**RECORD ONLY — NOT A ROADMAP LOCK.** Bu dosya tarihsel kanıttır, canlı politika
değildir. Canlı kurallar yalnız `AGENTS.md` / `CLAUDE.md` §1–§14'tedir. Bu kayıt
hiçbir Row, Step veya Slice'ı LOCK etmez, yeni bir roadmap Row numarası icat etmez,
`§4` sırasını ve Pilot Readiness adım numaralarını değiştirmez.

**Redaksiyon sözleşmesi (bağlayıcı).** Bu belgede mutlak yerel yol, Windows
kullanıcı adı, e-posta, parola, anahtar, taraf adı ve gerçek dosya içeriği **yer
almaz**. Commit SHA'ları, dosya SHA-256 değerleri ve sayaçlar gerçektir.

---

## A. Durum ve kanıt sınırı

| Kalem | Durum |
|---|---|
| Bu tur | (1) Bir **kod-dışı yapılandırma commit'i**: `.gitattributes`'a iki satır. (2) Onun üstünde **yalnız belgeden** oluşan bu kayıt: bu dosya, `INDEX.md` satırı ve `AGENTS.md` / `CLAUDE.md` işaret satırı. |
| Kayıt tarihi | 2026-12-12 |
| Commit | `276f2209dbfc0c5dc864f47b22a612572d73498f` ("Check out .py and .txt files with LF on every clone") |
| Ebeveyn | `092137afe5600924c2a00ba8dff7597a4c2ac131` |
| Ağaç | `d8d79b1f08d6cb5b84657c7889d92f1dead7df68` |
| Dal durumu | Commit ayrı bir dalda yazıldı. Kullanıcının ayrı onayıyla `Codex-dev` bu commit'e ileri sarıldı ve 2026-12-12'de uzak depoya gönderildi (`092137a..276f220`). Bu kayıt, o gönderimden sonra ayrı bir kayıt dalında yazıldı. |
| Roadmap sırası (§4) | **DEĞİŞMEDİ.** Row 19 `ACTIVE / NEXT`, Pilot Readiness Adım 10 `ACTIVE / NEXT` olarak kalır. |
| Bu kayıt bir LOCK mu? | **HAYIR.** |
| `LEGAL_APPROVED` mı? | **HAYIR** — hukuki içerik yok. |
| Pilot production-ready mi? | **HAYIR — iddia edilmez.** |

Bu turda gerçek dosya verisi, kalıcı pilot veritabanı veya gizli bilgi
**kullanılmadı**. Uzak depoya erişim, yenileme (yalnız okuma) ve kullanıcı onaylı
tek gönderimle sınırlı kaldı.

## B. Değişiklik

`276f220`, `.gitattributes`'ın sonuna yalnız iki satır ekler:

```
*.py text eol=lf
*.txt text eol=lf
```

- Mevcut satırlar (`4d7d4a9` ile gelen `*.json` ve `*.json.pending`, Holiday
  Calendar Phase B'nin `073fc6b` ile eklediği `.gitignore text eol=lf`) bayt bayt
  aynı kaldı.
- Başka hiçbir dosya değişmedi: kod, test, veri, şema ve migration yok.
- Deponun tamamında `git add --renormalize .` çalıştırıldığında izlenen hiçbir
  dosyanın indeksteki içeriği değişmiyor; değişen tek yol `.gitattributes`.
  Commit'lenmiş `*.py` / `*.txt` blob'ları zaten LF idi. Kural yalnız
  **çıkarma (checkout)** sırasında çalışma ağacına yazılan baytı etkiler.

## C. Neden — ölçülen sorun

- Bu bilgisayardaki Git kurulumunun sistem ayarı `core.autocrlf=true`'dur (Windows
  varsayılanı). Ana çalışma klasörünün yerel ayarı `core.autocrlf=false`,
  `core.eol=lf` olduğu için sorun orada tetiklenmiyordu; yeni bir kopyada
  tetikleniyordu.
- Kural yokken, varsayılan ayarla açılan yeni bir kopyada `*.py` / `*.txt` dosyaları
  CRLF yazıldı ve ceza dayanağı karşılaştırma testi
  (`test_penalty_basis_review_isolated`) **2751 geçti / 9 düştü**. Bu, ceza aracı
  birleştirme kaydının §D'sinde "Satır sonu (açık, Düşük)" olarak anılan durumun
  aynısıdır.

## D. Kuralın işe yaradığının kanıtı

| Ölçüm | Sonuç |
|---|---|
| Aynı kopya, kural indekse alınıp ilgili dosyalar yeniden çıkarıldıktan sonra | Test **2760 geçti / 0 düştü** |
| Commit'lenmiş baytlardan (`276f220`), varsayılan `core.autocrlf=true` ile **yeni** bir kopya | Boş olmayan 303 `*.py` / `*.txt` dosyasının tamamı çalışma ağacında LF (eşleşen 309 yolun kalan 6'sı: 5 boş dosya ve `requirements.txt`); test **2760 / 0** |
| Kökteki `requirements.txt` (UTF-16LE) | Yeni kopyada bayt bayt aynı |

**Sınır:** 303 sayımı ve `requirements.txt` karşılaştırması, sonradan silinen
deneme kopyasında yapıldı; ham sayım çıktısı kanıt klasöründe yoktur. Bu iki satır
turun kapanış notuna ve önceki bağımsız kontrolün kendi ölçümüne (§F,
`BAGIMSIZ_KONTROL.md` §3) dayanır. Test satırı ise aşağıdaki günlükle kanıtlıdır.

Kanıt dosyaları depo dışında, turu yürüten oturumun not klasöründedir:

| Dosya | SHA-256 |
|---|---|
| `ceza_testi_once.log` (kural yok) | `8ba1ff27b5eca3e5f67cc2e6b467ddd7bc9ceaed1f3db8abd7f97be1e67fef3a` |
| `ceza_testi_sonra.log` (kural indekste) | `cfbeea704c8f6cd014720f9d5d4785a1bbc6e14967eb51f207a12c8dea3b087b` |
| `ceza_testi_commit_klonu.log` (commit'in yeni kopyası) | `cfbeea704c8f6cd014720f9d5d4785a1bbc6e14967eb51f207a12c8dea3b087b` |
| `degisiklik.diff` | `3a0d04361fd7499c72b67ade45e5432e0e7fcdea5bd548bf06df135d4abf801f` |
| `BAGIMSIZ_KONTROL.md` (§F) | `33939e3a909e87740d718800c645b2c6d85cae504df6d671ea966a17989b0bd2` |

İki test günlüğünün aynı özeti taşıması, iki koşunun bayt bayt aynı çıktıyı
ürettiğini gösterir.

## E. Resmî kapılar (`276f220` üzerinde)

Kapılar `276f2209dbfc0c5dc864f47b22a612572d73498f` commit'inin baytlarıyla koşuldu.
Kopya temiz ve ayrık (detached) idi. Her kapı tek sweep olarak ve **sırayla**
koşuldu (§13.1.5). Beklenen sayılar git'ten türetildi (§13.1.8): 114 test modülü,
20 `*_postgres` modülü, 6 migration. Çalıştırıcı raporlarında `git.head` bu
commit'tir ve `clean: true`'dur.

| Kapı | Ortam | Zaman (UTC) | Sonuç |
|---|---|---|---|
| `production-parity` | `vergi_ui_runtime`; taze, tek kullanımlık PostgreSQL 16.15 kümesi, yalnız `127.0.0.1`, migration 0001–0006 | 2026-12-12 17:37:01 → 17:46:41 | **exit 0, SWEEP FULL, 114/114 modül PASS, 13837 passed, 0 failed**; 10 counted skip, 14 informational skip |
| `rag-dependency` | kök `.venv` | 2026-12-12 17:46:57 → 17:47:26 | **exit 0, RAG_GATE_PASS, 3/3 modül PASS, 216 passed, 0 failed**; 0 counted skip; 1 informational skip (çalıştırıcının adıyla muaf tuttuğu tek platform skip'i) |

- **Hiçbir skip PASS sayılmadı.** 10 counted skip: `test_path_containment_isolated`
  4, `test_path_containment_module_isolated` 4, `test_office_approval_gate_isolated`
  2. 14 informational skip: `test_rag_bundle_builder_isolated` 5,
  `test_rag_bundle_dependency_smoke` 7, `test_rag_bundle_reader_isolated` 1,
  `test_reconciliation_isolated` 1. Bu dağılım ceza aracı birleştirme kapısıyla
  aynıdır.
- 20 `*_postgres` modülünün 20'si gerçek veritabanına karşı koştu.
- Guard positive controls iki kapıda da 10/10; `armed_count = expected_armed`
  (259 = 259 ve 7 = 7); ağ ve `.env` engelleme sayaçları 0.
- `protected_manifest_ok: true` (iki kapıda da, 467 giriş); gizli-bilgi taraması
  228 ve 6 dosyada 0 isabet; kalıntı listeleri boş.
- Ham `data/cases` manifesti kapılardan önce ve iki kapının her birinden sonra
  bayt bayt aynıdır (113 satırlık yol listesi; §13.1.2).
- **Sınır:** kapı kopyası zaten LF idi; kapılar yalnız "hiçbir şey bozulmadı"yı
  gösterir. Kuralın işe yaradığını §D'deki kopya testleri gösterir.
- **Sınır:** bu kayıt (dört belge yolu) kapılardan **sonra** yazıldı; kapılar kayıt
  commit'i üzerinde yeniden koşulmadı.

## F. Bağımsız kontrol (`276f220` için)

| Kalem | Değer |
|---|---|
| Kontrolü yapan | Turu yürüten oturumun başlattığı, temiz bağlamlı bir alt ajan (ayrı pencere değil). |
| Model | Sonnet 5.5 (turu yürüten model Opus 5.5). Alt ajanın oturum kaydında 72 model yanıtının 72'si Sonnet 5.5. |
| Danışman aracı | Araç sunulmuştu; çağrı **0** (oturum kaydında ölçüldü). |
| Sonuç | `READY_FOR_COMMIT=YES` |
| Bulgular | 0 Kritik / 0 Yüksek / 0 Orta / 1 Düşük / 4 Gözlem |
| Kapsam | Kontrol commit'ten **önce**, çalışma klasöründeki değişiklik üzerinde yapıldı. Commit'lenen `.gitattributes` blob'u kontrol edilen içerikle aynıdır; sonucun commit için de geçerli olduğu bu nedenle bir çıkarımdır. |

- **Low-1:** kökteki `requirements.txt` UTF-16LE'dir ve yeni kuralla açık bir
  `text` özniteliği alır. Bugün dönüşüm olmuyor (denemede blob ve bayt aynı).
  Risk yalnız nadir kod noktaları içeren bir UTF-16 dosya için teoriktir. Olası
  çare ayrı bir `requirements.txt -text` satırıdır; onaylı kapsam iki satır olduğu
  için yapılmadı ve **açıktır**.
- **Gözlem 1:** `requirements.txt`'nin UTF-16LE olması kuraldan önce de vardı.
- **Gözlem 2:** var olan bir kopyada kural kendiliğinden işlemez; dosyalar silinip
  yeniden çıkarılmalı ya da yeni kopya açılmalıdır.
- **Gözlem 3:** boyutu değişen bir dosyada `git status`, içerik aynıyken `M`
  gösterebilir (Git'in boyut kısayolu; `.json` kuralı için de geçerli).
- **Gözlem 4:** ana çalışma klasöründe CRLF olan `.py` dosyaları çalışma ağacında
  öyle kalır; dokunulup commit'lenirse Git "CRLF will be replaced by LF" uyarısı
  verir ve dosya LF olarak commit'lenir.

## G. Onaylar

Kullanıcının sözleriyle, sırayla (2026-12-12):

- "Evet, başla" — kapsam: yalnız `.gitattributes`'a iki satır, temiz bir kopyada.
- "Evet, commit et" — `276f220`.
- "Evet gönder" — `Codex-dev`'in ileri sarılması ve gönderim.
- "Evet sil" — turun geçici kopyalarının, dalının ve deneme klasörlerinin silinmesi.
- "Evet başla" — bu kayıt turu.

**§9 notu (geriye dönük, açık beyan).** `.gitattributes`, LOCKED Holiday Calendar
Phase B'nin değişiklik kümesinde (`073fc6b`) bir satır almış bir dosyadır.
`276f220` turunda, başlamadan önce ayrı ve yazılı bir §9 raporu sunulmadı. Bu kayıt
o bilgiyi geriye dönük olarak verir: **neden** — yeni kopyada ölçülen 9 test
hatası (§C); **etkilenen sözleşme** — `.json` / `.json.pending` için `4d7d4a9`'ın
(Phase B'den önce) ve `.gitignore` için Phase B'nin (`073fc6b`) koyduğu LF
kuralları, ve bu satırlar değişmedi; **regresyon
riski** — Low-1 ve Gözlem 2–4 (§F). Bu not, `.gitattributes`'ın LOCKED bir dosya
sayılıp sayılmadığı konusunda bir karar **değildir**.

## H. Önceki ifadelerin yerini alan satır

Bu kayıt aşağıdaki ifadelerin **yalnız `*.py` ve `*.txt` bakımından** yerini alır
(**SUPERSEDE**); metinleri **değiştirilmedi**:

- `AGENTS.md` / `CLAUDE.md` §5, "Ceza Dayanağı Karşılaştırma Aracı Birleştirme
  Kaydı" maddesi: "`.gitattributes` satır sonu açığı (Düşük) ayrı karardır."
- `penalty-basis-review-merge.md` §D, "Satır sonu (açık, Düşük)" maddesi ("Bu turda
  `.gitattributes` değiştirilmedi; konu ayrı bir karardır").
- `holiday-calendar-and-deadline-hardening.md`, Holiday Calendar Schema V2 —
  Phase A §H madde 7: "genel `*.py text eol=lf` kuralı YOKTUR … Ayrı bir backlog
  konusudur".
- `row-19d-auth-and-oidc-remediation.md`, Row 19B OIDC Confidential-Client
  Remediation kaydındaki "`.gitattributes` `*.py` için bir EOL politikası
  zorlamaz" gözlemi. Bu ifade o günkü durumu doğru anlatır; bugünkü durum §B'dir.

## I. Açık kalanlar

- **`requirements.txt` (Low-1, §F):** açık; ayrı karar.
- **Diğer uzantılar:** varsayılan Windows ayarıyla açılan yeni bir kopyada `.md`,
  `.html`, `.sql`, `.css` dosyaları hâlâ CRLF yazılır (önceki bağımsız kontrol,
  §5). `.gitattributes`'ın kendisi için de aynısı beklenir; bu **çıkarımdır,
  ölçülmedi**. Bunlara bağlı düşen bir test bu turda **ölçülmedi**; kapsam
  dışıdır.
- **Ceza aracının çıktı yolu kuralı** (`penalty-basis-review-merge.md` §D): bu
  turla ilgisi yoktur; açıktır.

## J. Bu kaydın bağımsız kontrolü

Kayıt commit'lenmeden önce, dört belge yolunun taslağı ve dayandığı kanıtlar salt
okunur olarak kontrol edildi. Rapor (`eol_kayit_kontrol\KONTROL.md`) depo
dışındadır.

| Kalem | Değer |
|---|---|
| Kontrolü yapan | Turu yürüten oturumun başlattığı, temiz bağlamlı yeni bir alt ajan (ayrı pencere değil; §F'deki kontrolden de ayrı). |
| Model | Sonnet 5.5. Alt ajanın oturum kaydında 54 model yanıtının 54'ü Sonnet 5.5. |
| Danışman aracı | Çağrı **0** (oturum kaydında ölçüldü). |
| Sonuç | `READY_FOR_COMMIT=YES` |
| Bulgular | 0 Kritik / 0 Yüksek / 0 Orta / 2 Düşük / 5 Gözlem |

**Bulguların işlenişi.**
- **L-1** (§G'de `.json` / `.json.pending` kuralları yanlışlıkla Phase B'ye
  atfedilmişti; bu iki kural `4d7d4a9` ile geldi): §B ve §G düzeltildi.
- **L-2** ("303 dosyanın tamamı" eşleşen 309 yolu anlatmıyordu ve ölçüm kopyası
  silinmişti): §D'de "boş olmayan 303" yazıldı ve kanıt sınırı eklendi.
- **O-1** (§F'deki kontrolün commit'ten önce yapıldığı yazmıyordu): §F'ye
  "Kapsam" satırı eklendi.
- **O-3** (`.gitattributes`'ın kendisinin CRLF yazılması ölçülmemişti): §I'da ve
  `AGENTS.md` / `CLAUDE.md` işaret satırında "çıkarım, ölçülmedi" yazıldı.
- **O-2** (kanıt özet dosyasının tarihi), **O-4** (eski kayıtlardaki olumsuz
  ifadeler yanlış hâle gelmedi) ve **O-5** (çalıştırıcı sapma ve uyarı
  kayıtlarının ayrıca sayılmaması, önceki kayıtlarla aynı uygulama) bilgi olarak
  kalır; değişiklik yapılmadı.

**Sınır.** Bu düzeltmeler ve bu bölüm kontrolden **sonra** yazıldı; son hâl
ayrıca kontrol edilmedi. `INDEX.md` satırındaki dört ölçüm bu son baytlardan
yeniden hesaplandı.

## K. Bu kaydın İDDİA ETMEDİĞİ şeyler

- Tüm dosya türlerinde satır sonu sorununun kapandığını (§I).
- Var olan kopyalardaki CRLF dosyaların kendiliğinden düzeldiğini (Gözlem 2).
- Resmî kapıların kayıt commit'i üzerinde koşulduğunu (§E).
- Bağımsız kontrollerin ayrı bir pencerede yapıldığını ya da bu dosyanın son
  baytlarını kapsadığını (§F, §J).
- `.gitattributes`'ın LOCKED olup olmadığına dair bir karar (§G).

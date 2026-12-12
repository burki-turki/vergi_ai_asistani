# Penalty Basis Review — Merge into the Development Line (Standalone Demo, Not Wired In)

**RECORD ONLY — NOT A ROADMAP LOCK.** Bu dosya tarihsel kanıttır, canlı politika
değildir. Canlı kurallar yalnız `AGENTS.md` / `CLAUDE.md` §1–§14'tedir. Bu kayıt
hiçbir Row, Step veya Slice'ı LOCK etmez, yeni bir roadmap Row numarası icat etmez,
`§4` sırasını ve Pilot Readiness adım numaralarını değiştirmez. Gelen araç
**hiçbir ürün akışına bağlanmamıştır.**

**Redaksiyon sözleşmesi (bağlayıcı).** Bu belgede mutlak yerel yol, Windows
kullanıcı adı, e-posta, parola, anahtar, taraf adı ve gerçek dosya içeriği **yer
almaz**. Dosya avukatı **"dosya avukatı"** olarak anılır. Commit SHA'ları, dosya
SHA-256 değerleri ve sayaçlar gerçektir.

---

## A. Durum ve kanıt sınırı

| Kalem | Durum |
|---|---|
| Bu tur | (1) Bir **birleştirme commit'i**. Kod, veri ve test baytları yalnız bu commit'ten gelir. (2) Onun üstünde **yalnız belgeden** oluşan bu kayıt: bu dosya, `INDEX.md` satırı ve `AGENTS.md` / `CLAUDE.md` işaret satırı. |
| Kayıt tarihi | 2026-12-12 |
| Birleştirme commit'i | `2118692d6dda90cfe51c17050dfc8362a66f93ac` |
| Birinci ebeveyn | `b098d034b2152e03c744f8d091474d29f66430fa` (`Codex-dev`) |
| İkinci ebeveyn | `077730abf25b8d92087e86159d4dd60a0304aaba` (`product/penalty-basis-review`) |
| Ortak ata | `6e54fe23cf63c22f6bac986e383829f5f3b78e28` |
| Ağaç | `50b0aafffac2038f034bf71986871d071d6799a3` |
| Kayıt anındaki dal durumu | Birleştirme commit'i ve bu kayıt, yerel bir birleştirme dalında yazıldı (`merge/penalty-basis-review-into-codex-dev`). Kayıt anında `Codex-dev` `b098d03`'te duruyordu. Ürün dalının `077730a` commit'i yalnız yereldi; uzak depodaki ürün dalı `4d7c856`'daydı. `Codex-dev`'in ilerletilmesi ve iki dalın uzak depoya gönderilmesi **ayrı kullanıcı onayına** bağlıdır. |
| Roadmap sırası (§4) | **DEĞİŞMEDİ.** Row 19 `ACTIVE / NEXT`, Pilot Readiness Adım 10 `ACTIVE / NEXT` olarak kalır. |
| Bu kayıt bir LOCK mu? | **HAYIR.** |
| `LEGAL_APPROVED` mı? | **HAYIR** (§G). |
| Ürün akışına bağlandı mı? | **HAYIR.** Hiçbir modül yeni modülü içe aktarmaz veya çağırmaz (§D). |
| Pilot production-ready mi? | **HAYIR — iddia edilmez.** |

Bu turda gerçek dosya verisi, kalıcı pilot veritabanı veya gizli bilgi
**kullanılmadı**. Uzak depoya erişim, birleştirmeden önce depoyu yenileme
(yalnız okuma) ile sınırlı kaldı; gönderim yapılmadı.

## B. Birleştirilen dal ve iki commit

`product/penalty-basis-review`, ortak atadan sonra **iki** commit taşır:

| Commit | Tarih | İçerik |
|---|---|---|
| `4d7c85631effd73545984011b8f5b7ef3116c99b` | 2026-11-11 | Araç, şema, yalıtılmış test ve kurgusal belgeler (12 yeni dosya) |
| `077730abf25b8d92087e86159d4dd60a0304aaba` | 2026-12-12 | Yalnız test dosyası (+73 satır, 0 silme): yeniden inceleme 2'nin ZL1/ZL2 test boşlukları örneklerle sabitlendi. Kod ve ekran metni değişmedi. |

## C. Birleştirme commit'i — mekanik kanıt

- İki tarafın değiştirdiği yollar kesişmiyor. Ürün tarafında ortak atadan bu yana
  12 yol var. `Codex-dev` tarafında, aynı ataya göre 23 commit ve 58 yol var.
  Ortak yol 0.
- `git merge-tree --write-tree b098d03 077730a` aynı ağacı (`50b0aaff…`) bağımsız
  olarak üretiyor. Çakışma yok.
- `b098d03` ile birleşmiş ağaç arasındaki fark tam olarak 12 eklenen yoldan
  oluşuyor; değişen veya silinen yol yok. Bu 12 yolun blob'ları ürün dalının ucundaki
  (`077730a`) blob'larla aynı.
- Birleştirme gerçek bir birleştirme commit'idir (`--no-ff`). Rebase veya squash
  yapılmadı.

## D. Birleştirmeyle gelen içerik

- `src/penalty_basis_review.py`: yalnız Python standart kütüphanesini kullanır
  (`argparse`, `contextlib`, `html`, `json`, `os`, `sys`, `pathlib`). Proje modülü,
  ağ erişimi, dış yapay zekâ çağrısı ve ortam değişkeni okuma içermez. Kurgusal bir
  dosyada, operatörün alıntıyla işaretlediği ifadelerden tek bir HTML raporu üretir.
  Rapor ihbarnamede yazanla dayanak belgelerde yazanı yan yana koyar. Ekran metinleri
  kodda tek bir sabit listededir; rapor **hukuki sonuç, öneri veya süre üretmez**.
  Çıktıyı yalnız depo dışına ve yalnız yeni bir dosyaya yazar.
- `data/penalty_basis_statements.schema.json`: operatör girdisinin şeması.
- `ui/tests/test_penalty_basis_review_isolated.py`: yalıtılmış test. Ağ korumalıdır,
  yalnız geçici klasör kullanır, kurgusal belgelerin baytlarını SHA-256 ile sabitler.
- `ui/tests/fixtures/penalty_basis/`: iki kurgusal dosyada 9 dosya (7 metin belgesi ve
  2 `statements.json`). 7 metin belgesinin her birinde "sentetik" notu var. 10–11
  haneli sayı, `TR` ile başlayan IBAN biçimi veya `@` içeren satır yok.
- **Bağlantı:** birleşmiş ağaçta bu modülü veya şemasını adıyla içe aktaran ya da
  çağıran kod yok; modülün kendisinde dinamik içe aktarma (`__import__`,
  `importlib`) da yok. Dizinleri toplu tarayan yerler yeni dosyaları görür: bir
  iki testin depo genelindeki `*.py` taramaları (`test_deadline_stopping_events_isolated`
  `src/**/*.py`, `test_llm_privacy_boundary_isolated` deponun tamamı) ve
  çalıştırıcının korunan yol manifesti.
  Bu taramalar yeni dosyalarla birlikte geçti (§F). `data/**/*.json` tarayan hüküm
  çözücü yalnız adında "provision" geçen dosyaları alır; yeni şema buna girmez.
  Resmî çalıştırıcı test modüllerini dosya adından bulduğu için kapıya bir modül
  eklenir.
- **ZL3 (kabul edilen sınır):** boşluksuz yazılmış meşru bir değer reddedilir
  (örnek: `100,00 TL,200,00 TL` içindeki `100,00 TL`). Bu sınır güvenli yöndedir;
  operatör o değeri bağlayamaz ve rapor "operatör alıntıyla işaretlemedi" der.
  Kod değiştirilmedi.
- **Satır sonu (açık, Düşük):** `.gitattributes` yalnız `*.json`, `*.json.pending`
  ve `.gitignore` dosyalarını LF'ye sabitliyor. `core.autocrlf=true` ile yapılan bir
  çıkarmada yeni `.txt` belgeler ile modül CRLF olur ve yeni test 9 kontrolde
  başarısız olur. Birleştirme incelemesi bunu eski test sürümüyle ölçtü (2381 /
  9); bağımsız kontrol güncel testle de aynı sayıyı buldu (2751 / 9). Bu deponun
  yerel ayarı `core.autocrlf=false`, `core.eol=lf` olduğu için bugün tetiklenmez.
  Bu turda `.gitattributes` değiştirilmedi; konu ayrı bir karardır. Mevcut
  modüllerin aynı çıkarmadaki davranışı ölçülmedi.
- **Çıktı yolu kuralı:** modülün çıktı yolu denetimi, LOCKED `ui/deadline_report.py`
  ile aynı türden bir kuraldır. Birleştirme o dosyaya dokunmaz; ortak bir kurala
  bağlanması ayrı bir §9 konusudur ve açıktır.

## E. §9 kaydı

Dokunulan LOCKED dosya **yok**: 12 yolun tamamı yeni. Bu nedenle §9 raporu
gerekmez. Birleştirme ve commit için §8 kullanıcı onayı alındı (§G).

## F. Resmî kapılar (birleştirme commit'i üzerinde)

Kapılar `2118692d6dda90cfe51c17050dfc8362a66f93ac` commit'inin baytlarıyla koşuldu.
Kopya temiz ve ayrık (detached) idi. Her kapı tek sweep olarak ve **sırayla**
koşuldu (§13.1.5). Beklenen sayılar git'ten türetildi (§13.1.8): 114 test modülü,
20 `*_postgres` modülü, 6 migration. Çalıştırıcı raporlarında `git.head` bu
commit'tir ve `clean: true`'dur.

| Kapı | Ortam | Zaman (UTC) | Sonuç |
|---|---|---|---|
| `production-parity` | `vergi_ui_runtime`; taze, tek kullanımlık PostgreSQL 16.15 kümesi, yalnız `127.0.0.1`, migration 0001–0006 | 2026-12-12 15:14:09 → 15:23:38 | **exit 0, SWEEP FULL, 114/114 modül PASS, 13837 passed, 0 failed**; 10 counted skip, 14 informational skip |
| `rag-dependency` | kök `.venv` (gerçek faiss / numpy / pypdf / openai / dotenv / httpx2) | 2026-12-12 15:23:59 → 15:24:29 | **exit 0, RAG_GATE_PASS, 3/3 modül PASS, 216 passed, 0 failed**; 0 counted skip; 1 informational skip (çalıştırıcının adıyla muaf tuttuğu tek platform skip'i; etkin sayı 0) |

- Yeni modül `test_penalty_basis_review_isolated`: **PASS, 2760 passed, 0 failed**.
- 20 `*_postgres` modülünün 20'si gerçek veritabanına karşı koştu (hiçbiri
  atlanmadı).
- **Hiçbir skip PASS sayılmadı.** 10 counted skip'in tamamı, koşunun yapıldığı
  hesapta sembolik bağ oluşturma ayrıcalığı bulunmadığı için koşulamayan
  kontrollerdir (`test_path_containment_isolated` 4,
  `test_path_containment_module_isolated` 4, `test_office_approval_gate_isolated` 2).
  14 informational skip dört modüldedir (`test_rag_bundle_builder_isolated` 5,
  `test_rag_bundle_dependency_smoke` 7, `test_rag_bundle_reader_isolated` 1,
  `test_reconciliation_isolated` 1). Bu dağılım wave2 birleştirme kapısıyla
  aynıdır.
- Guard positive controls iki kapıda da 10/10; `armed_count = expected_armed`
  (259 = 259 ve 7 = 7); ağ ve `.env` engelleme sayaçları 0.
- `protected_manifest_ok: true` (iki kapıda da); gizli-bilgi taraması 228 ve 6
  dosyada 0 isabet; kalıntı listeleri boş.
- Kapılardan sonra kopya temizdir (`git status --ignored` 0 satır). Ham
  `data/cases` manifesti kapılardan önce ve iki kapının her birinden sonra bayt
  bayt aynıdır (71 dosya; aynı yollar ve aynı SHA-256 değerleri, §13.1.2). Geçici
  veritabanı kümesi durduruldu.
- **Sınır:** bu kayıt (dört belge yolu) kapılardan **sonra** yazıldı; kapılar kayıt
  commit'i üzerinde yeniden koşulmadı. Kayıt commit'i yalnız bu dört belge yolunu
  değiştirir.

## G. Onay ve hukuki sınır

- **Birleştirme kararı (2026-12-12).** Kullanıcı, birleştirme incelemesinin karar
  paketini öneriyle onayladı ("Evet"). Bu onayla şunlar kararlaştırıldı:
  - **K-1 = A:** Araç, geliştirme hattına hiçbir akışa bağlanmadan bağımsız bir demo
    olarak girer. Kullanıcının cevabı oturum kaydında tek kelimedir ("Evet");
    sorunun önerilen seçeneği bu idi.
  - **K-2:** Birleştirmeden önce ZL1/ZL2 test turu yapılır; ZL3 güvenli yönde
    bırakılır.
  - **K-3…K-5:** Yöntem, `.gitattributes`'a dokunulmaması ve bu kayıt.
  - **K-6:** Gönderim ayrıca sorulur.

  Ardından ayrı ayrı şu onaylar alındı:
  - "Evet, başla" (test turu kapsamı; resmî kapılar yalnız birleşmiş commit'te).
  - "Ayna örnekleri ekle".
  - "Evet, commit et" (`077730a`).
  - "Evet, başla" (bu birleştirme turu).
- **Avukat adımı (AÇIK).** Gerçek bir dosyada hangi karşılaştırmanın işe yarayacağı,
  dosya avukatı örnek raporu gördükten sonra ayrıca kararlaştırılır. Birleştirme
  incelemesi, aradığı yerlerde örnek raporun avukata verildiğine dair bir iz
  bulamadı (bu "verilmedi" demek değildir). Bu birleştirme o adımı
  **yerine getirmez ve gereksiz kılmaz**.
- **Avukat formu.** Bu tur için yeni bir avukat sorusu veya formu hazırlanmadı. İlk
  gerçek dosyadan önce avukata yeni form gönderilmemesi kararı geçerlidir.
- Bu kayıt `LEGAL_APPROVED` **değildir**. Araç bir okuma yardımıdır; ekran metinlerinin
  hukuki yeterliliği bu turda değerlendirilmedi.

## H. Önceki inceleme zinciri

Aşağıdaki incelemeler ve kapılar ürün commit'leri üzerinde yapıldı. Birleşmiş commit
için kanıt **değildir**; yalnız geçmişi gösterir. Raporlar depo dışındadır.

| Tur | Konu | Sonuç |
|---|---|---|
| İlk bağımsız inceleme | `4d7c856` öncesi | NO — 4 Orta, 7 Düşük |
| Yeniden inceleme 1 | düzeltmeler | NO — 2 Orta, 8 Düşük |
| Yeniden inceleme 2 (Fable 5.2) | düzeltmeler | `READY_FOR_COMMIT=YES` — 0C/0H/0M/3L/8O (ZL1, ZL2, ZL3) |
| Resmî kapılar `4d7c856` üzerinde (2026-11-11, o günkü çalıştırıcı) | | `production-parity` 91/91, 10007 passed, 0 failed; `rag-dependency` 3/3, 216 passed |
| Birleştirme incelemesi (2026-12-12, Opus 5.5, salt okunur) | `4d7c856` ↔ `b098d03` | Çakışma yok; ortak 92 modülde kontrol adları birebir aynı; 0C/0H/0M/1L/5O; `READY_FOR_MERGE=YES` (koşullu) |
| ZL test turu (2026-12-12; yazan Opus 5.5, kontrol eden Sonnet 5.5; kontrol oturumunun kaydındaki 67 model yanıtının 67'si Sonnet 5.5, danışman aracı çağrısı 0) | `077730a` | Test 2760 passed, 0 failed. ZL1/ZL2'nin hedeflediği yedi bozma (N01, N04, N11, N13, N15, N18, N22) ve ayna bozması yakalanıyor. Kontrolün kendi 47 bozmasının 45'i yakalanıyor; kaçan ikisi P-D1h (eşdeğer) ve X04 (ZL hedefi değil, gözlem). Kontrol iki kez `READY_FOR_COMMIT=YES` verdi; ilk turun tek Düşük bulgusu (ayna yönü) ikinci turda kapandı. |

## I. Önceki kararların yerini alan satır

Kullanıcının 2026-12-12 kararı (K-1 = A) şu iki ifadenin yerini alır (**SUPERSEDE**):

- Codex dönemi kaydındaki "**Ayrı demo olarak kalır**; dosya avukatı örnek raporu
  inceleyip …" ifadesi (`codex-era-record-closure-and-local-legislation-preview.md`).
- `AGENTS.md` / `CLAUDE.md` §5'teki iki işaret satırında geçen ifade: "Codex Dönemi
  Kayıt Turu" maddesindeki "… ve `product/penalty-basis-review` ayrı kalır" ve
  "Kol A Wave 2 Birleştirme Kaydı" maddesindeki "`product/penalty-basis-review`
  ayrı kalır".
- Wave2 birleştirme kaydının §J'sindeki "`product/penalty-basis-review` ayrı kalmaya
  devam eder" ifadesi.

Bu ifadelerin metni **değiştirilmedi**. Avukat adımına bağlı "entegrasyon kapsamı
sonra belirlenir" kısmı yürürlüktedir; değişen yalnız kodun bulunduğu yerdir.

**Not (wave2 kaydı).** `kol-a-deadline-rules-wave2-merge.md` ve onun işaret satırı,
gönderimden önceki anı anlatır ("gönderim yapılmadı", "`Codex-dev`'e alınması ve push
… ayrı onayıyla yapılır"). Kullanıcı onayıyla `Codex-dev` daha sonra `b098d03`'e
ileri sarıldı ve 2026-12-12'de uzak depoya gönderildi. O metin değiştirilmedi.

## J. Bağımsız kontrol

Kayıt commit'lenmeden önce birleştirme commit'i, kapı çıktıları ve bu kaydın taslak
metni salt okunur olarak kontrol edildi. Rapor ve ham çıktılar depo dışındadır.

| Kalem | Değer |
|---|---|
| Kontrolü yapan | Turu yürüten oturumun başlattığı, temiz bağlamlı bir alt ajan. Bağlamı yalnız görev metni ve okuduğu dosyalardı. |
| Model | Sonnet 5.5 (turu yürüten model Opus 5.5). Alt ajanın oturum kaydında 147 model yanıtının 147'si Sonnet 5.5. |
| Danışman aracı | Çağrı **0** (oturum kaydında ölçüldü). Alt ajan başlatılmadı. |
| Sonuç | `MERGE_COMMIT_VERIFIED=YES`, `READY_FOR_COMMIT=YES` (yalnız dört yolluk kayıt değişikliği için) |
| Bulgular | 0 Kritik / 0 Yüksek / 0 Orta / 0 Düşük / 8 Gözlem |
| Birleştirme | `git merge-tree --write-tree` ile aynı ağaç yeniden üretildi; 12/12 yol yeni ve ürün dalının blob'larıyla aynı; ortak yol 0. |
| Resmî kapılar | Yeniden koşulmadı. Çalıştırıcı raporları ve ham günlükler §13.1.1 sırasıyla değerlendirildi; sonuç §F ile aynı. Ortak 113 modülün sayıları wave2 kapısıyla aynı; fark 13837 − 11077 = 2760, yani yeni modül. Kalıcı kanıt kopyasının özet listesi 269/269 uyuşuyor. |
| Yeni test | Kontrol kendi çıkardığı kopyada ayrıca koştu: 2760 passed, 0 failed. |

**Bağımsızlık sınırı (açık beyan).** Onay mesajında kontrolün "ayrı bir pencerede"
yapılacağı yazıyordu. Uygulama, otomatik bir turdan ayrı oturum başlatılmasına izin
vermedi. Kontrol bu yüzden ayrı bir pencerede değil, turu yürüten oturumun
başlattığı alt ajanla yapıldı. Model ayrılığı ve danışman yasağı korundu ve ölçüldü.

**Gözlemlerin işlenişi.** Sekiz gözlemin hiçbiri bloklamaz.
- **O-1** (toplu tarama listesi eksikti) ve **O-2** (satır sonu ölçümü güncel testle
  de aynı; yerel yapılandırma yazılmamıştı) §D'de düzeltildi.
- **O-3** (ZL3 hiçbir testle sabitlenmemiş) ve **O-5** (informational skip
  nedenleri) bilgi olarak kalır.
- **O-4:** `--no-ff` bayrağı reflog'dan ölçülemedi; iki taraf ayrıştığı için sonuç
  aynıdır.
- **O-6:** geçici kapı kopyası ve veritabanı klasörü duruyor; silinmeleri ayrı onaya
  bağlıdır.
- **O-7:** kontrol kullanıcının sözlerini oturum kaydından göremedi; onay kaydı
  depo dışındadır.
- **O-8:** gönderim sorusunda ürün dalının da gönderilip gönderilmeyeceği ayrıca
  sorulur.

**Sınır.** Bu bölüm ve §D'deki iki düzeltme kontrolden **sonra** yazıldı. Bir dosya
kendi son baytlarının kontrol sonucunu içeremez; bu son hâl ayrıca kontrol
edilmedi. `INDEX.md` satırındaki dört ölçüm bu son baytlardan yeniden hesaplandı.

## K. Bu kaydın İDDİA ETMEDİĞİ şeyler

- Aracın bir ürün akışına bağlandığını veya gerçek bir dosyada kullanılabileceğini.
- Avukat adımının tamamlandığını veya ekran metinlerinin hukuken onaylandığını.
- Resmî kapıların kayıt commit'i üzerinde koşulduğunu (kapılar birleştirme
  commit'i üzerinde koşuldu, §F).
- Satır sonu açığının kapandığını (§D).
- `Codex-dev`'in ilerletildiğini veya uzak depoya gönderim yapıldığını.
- Bağımsız kontrolün ayrı bir pencerede yapıldığını ya da bu dosyanın son baytlarını
  kapsadığını (§J).

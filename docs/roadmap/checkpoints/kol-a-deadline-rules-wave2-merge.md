# Kol A Deadline Rules Wave 2 — Merge into the Development Line (Draft Rules Kept Closed)

**RECORD ONLY — NOT A ROADMAP LOCK.** Bu dosya tarihsel kanıttır, canlı politika
değildir. Canlı kurallar yalnız `AGENTS.md` / `CLAUDE.md` §1–§14'tedir. Bu kayıt
hiçbir Row, Step veya Slice'ı LOCK etmez; yeni bir roadmap Row numarası icat etmez;
`§4` sırasını ve Pilot Readiness adım numaralarını değiştirmez. **Hiçbir süre
kuralını AÇMAZ, hiçbir hüküm kaydını doğrulamaz.**

**Redaksiyon sözleşmesi (bağlayıcı).** Bu belge mutlak yerel yol, Windows kullanıcı
adı, e-posta, parola, anahtar, taraf adı veya gerçek dosya içeriği **içermez**.
Dosya avukatı **"dosya avukatı"** olarak anılır. Commit SHA'ları, dosya SHA-256
değerleri ve sayaçlar gerçektir.

---

## A. Status and evidence boundary

| Kalem | Durum |
|---|---|
| Bu tur | (1) Bir **birleştirme commit'i**: kod, veri ve test baytları yalnız oradan gelir. (2) Onun üstünde **yalnız belge** olan bu kayıt: bu dosya + `INDEX.md` satırı + `AGENTS.md`/`CLAUDE.md` pointer'ı. |
| Kayıt tarihi | 2026-12-12 |
| Birleştirme commit'i | `f54e35d39c3b2470bf7d6573537752196a1377f9` |
| Birinci ebeveyn | `6e36924b911d2c9a1dbb25650748441c296d731f` (`Codex-dev`) |
| İkinci ebeveyn | `37acf286ac8cfa29cd0691f40a1f352b1976d455` (`product/deadline-rules-wave2`) |
| Ortak ata | `f6c593156df1db45a8917ee2ee7b64daf947477f` |
| Ağaç | `c77f259e51103600e30e178b235ea88453ce5ad9` |
| Kayıt anındaki dal durumu | Birleştirme commit'i ve bu kayıt, yerel bir birleştirme dalında yazılmıştır (`merge/deadline-rules-wave2-into-codex-dev`). `Codex-dev` kayıt anında `6e36924`'tedir; ilerletilmesi ve uzak depoya gönderim **ayrı kullanıcı onayına** bağlıdır. |
| Roadmap sırası (§4) | **DEĞİŞMEDİ.** Row 19 `ACTIVE / NEXT`, Pilot Readiness Adım 10 `ACTIVE / NEXT` olarak kalır. |
| Bu kayıt bir LOCK mu? | **HAYIR.** |
| Kural açıldı mı? | **HAYIR.** Üç kural `draft`, `calculation_enabled=false`; seçilemez (§D.1). |
| `LEGAL_APPROVED` mı? | Bu birleştirme ve kural açılışı bakımından **HAYIR** (§G). Bu üç kural için, diskte bulunan dilim kayıtlarındaki tek kayıt Dilim C'nin sınırlı kaydıdır; o kayıt kural açılışına yetki vermez (§G.3). |
| Pilot production-ready mi? | **HAYIR — iddia edilmez.** |

Bu turda gerçek dosya verisi, kalıcı pilot veritabanı veya gizli bilgi
**kullanılmadı**. Uzak depoya erişim, birleştirmeden önceki yenileme (okuma) ile
sınırlıdır; gönderim yapılmadı.

## B. Birleştirilen dal ve dört commit

`product/deadline-rules-wave2`, ortak atadan sonra **dört** commit taşır
(`Codex-dev` tarafında aynı aralıkta dokuz commit vardır):

| Commit | Tarih | Dilim | İçerik | Kapsam |
|---|---|---|---|---|
| `b674977` | 2026-11-21 | Kol A Dilim 1 | İki yeni taslak kural ve ödeme emri taslağının güncellenmesi; bir yeni 6183 hüküm kaydı ve bir güncelleme; 26 altın örnek testi | 4 dosya, +1594/−28 |
| `b796194` | 2026-11-21 | Mali tatil Dilim A | Taslak kurallarda mali tatilin yalnız işlem belgesine bağlı, doğrulanmış alacak kalemleri üzerinden uygulanması | 5 dosya, +2666/−94 |
| `f14bb87` | 2026-11-22 | Mali tatil Dilim B1 | Alacak kaydı şeması ve yalnız kontrol eden doğrulayıcısı | 3 dosya, +3418 |
| `37acf28` | 2026-11-22 | Mali tatil Dilim C | Tek başına ceza veya fer'i alacak geç mali tatil tarihi vermez; malmüdürlüğü ve defterdarlık tanınır | 2 dosya, +953/−47 |

İki tarafın değiştirdiği yollar **kesişmez**: bu dal 10 yol, `Codex-dev` tarafı 29
yol, ortak yol 0.

Bu daldan gelen 10 yol (ortak ataya göre):

| | Yol | Satır |
|---|---|---|
| değişen | `data/deadline_rule.schema.json` | +7/−0 |
| değişen | `data/deadline_rules/deadline_rules.json` | +92/−2 |
| değişen | `data/provisions.json` | +52/−2 |
| değişen | `src/deadline_calculator.py` (**LOCKED Row 8**) | +1461/−79 |
| yeni | `data/case_receivable_record.schema.json` | +550 |
| yeni | `src/receivable_record_validator.py` | +946 |
| değişen | `ui/tests/test_deadline_rule_payment_order_draft_isolated.py` | +98/−24 |
| yeni | `ui/tests/test_deadline_rule_wave2_golden_examples_isolated.py` | +1440 |
| yeni | `ui/tests/test_deadline_mali_tatil_receivable_link_isolated.py` | +2001 |
| yeni | `ui/tests/test_receivable_record_validator_isolated.py` | +1922 |

## C. Birleştirme commit'i — mekanik kanıt

- **Yöntem:** gerçek birleştirme commit'i (`--no-ff`). Rebase ve squash yoktur; dört
  commit'in kimliği korunur (depo dışındaki dilim kanıtları bu kimliklere bağlıdır).
- **Çakışma:** 0.
- **Ağaç eşliği:** ağaç, commit'ten **önce** ölçüldü ve birleştirmeden önceki
  salt-okunur incelemede bellekte ölçülen değerle aynıdır
  (`c77f259e51103600e30e178b235ea88453ce5ad9`).
- **Birinci ebeveyne göre fark:** tam 10 yol; bu 10 blob, ikinci ebeveyndeki
  bloblarla 10/10 aynıdır. Yani bu dalın kendi incelemelerinden ve kapılarından
  geçen baytlar aynen taşınmıştır.
- **İkinci ebeveyne göre fark:** tam 29 yol (= `Codex-dev` tarafının kendi
  değişiklik kümesi).
- **Sayımlar (birleşmiş ağaç):** 452 izlenen dosya (447 + 5 yeni); 113 test modülü,
  20'si `*_postgres`; 6 migration. (`Codex-dev`: 110 / 20; bu dal: 106 / 19.)
- **Satır sonu:** temiz kopya satır sonu dönüşümü olmadan açıldı; 452 çalışma
  dosyasının tamamı commit baytlarıyla aynıdır; `w/crlf` dosya 0.
- Birleştirme sırasında `Codex-dev`, `product/deadline-rules-wave2` ve ana çalışma
  klasörü **değişmedi**.

## D. Birleştirmeyle gelen içerik

### D.1 Kurallar

| `rule_id` | Durum | Süre | Belge türü | Bu birleştirmede |
|---|---|---|---|---|
| `iyuk_tax_court_general_lawsuit_filing` | `active`, `calculation_enabled=true` | 30 gün | `vergi_ceza_ihbarnamesi` | **DEĞİŞMEDİ** (aynı nesne) |
| `aatuhk_6183_payment_order_lawsuit_filing` | `draft`, `calculation_enabled=false` | 15 gün | `odeme_emri` | taslak olarak vardı; dayanak listesi (1 → 6 atıf), yürürlük başlangıcı (boş → 2018-01-01) ve notları güncellendi, `mali_tatil_receivable_basis` alanı eklendi |
| `iyuk_seizure_and_e_seizure_lawsuit_filing` | `draft`, `calculation_enabled=false` | 30 gün | `borcluya_haciz_bildirimi`, `borcluya_e_haciz_bildirimi` | **yeni** |
| `aatuhk_6183_precautionary_seizure_in_absentia_lawsuit_filing` | `draft`, `calculation_enabled=false` | 15 gün | `ihtiyati_haciz_giyapta_tebligi` | **yeni** |

- Kural sayısı 2 → 4. Açık ve hesap yapan kural sayısı 1 → 1.
- Üç taslağın üçü de `requires_human_review=true` ve
  `mali_tatil_receivable_basis="action_document_receivables"` taşır; açık kural bu
  alanı **taşımaz**.
- Seçim politikası (`rule_is_selectable`) bir kuralın seçilebilmesi için hem
  `status="active"` hem `calculation_enabled=true` ister; üç taslak **seçilemez**.
- §13.2 koşulu ("mali tatil ref'i taşıyıp İYUK adli tatil ref'lerini taşımayan yeni
  kural") **oluşmadı**: `KANUN_5604_m1` taşıyan dört kuralın dördü de
  `IYUK_2577_m8_3` ve `IYUK_2577_m61_1`'i de taşır.

### D.2 Hüküm kayıtları (`data/provisions.json`)

- 9 → 10 hüküm. `kanun_6183_m15_f1` **yeni**, `unverified`. `kanun_6183_m58_f1`
  güncellendi (bir kanıt adayı eklendi, notu yeniden yazıldı), hâlâ `unverified`.
- Sayım: 7 `verified`, 1 `partially_verified`, 2 `unverified`.
- `data/documents.json`, corpus politikası ve tatil takvimi **değişmedi**.

### D.3 Hesaplayıcı (`src/deadline_calculator.py`, LOCKED Row 8)

- 5465 → 6847 satır (satır sonu sayısıyla; iki sürüm de son satır sonu olmadan
  biter). Üst düzey ifade sayımı 75 → 95: 72 ifade aynı (`__main__` bloğu
  dahil); iki mevcut işlev değişti (`calculate_rule_deadline`,
  `build_deadline_record`); mevcut bir `import` ifadesi üç adla genişledi
  (`deadline_rule_selection_policy`'den `load_case_document_types`,
  `normalize_string`, `normalize_values`; eski dosyada bu adlar ne tanımlı ne içe
  aktarılmıştı); 20 yeni tanım eklendi (13 sabit, 7 işlev); silinen ifade yok.
- Yeni yol `rule_uses_mali_tatil_receivable_basis()` ile korunur: yalnız kuralda
  `mali_tatil_receivable_basis` alanı **varsa** çalışır.
- Bu koruma yalnız **veriye** dayanır. Açık kuralın bu alanı taşımadığını bir test
  sabitler (`test_deadline_mali_tatil_receivable_link_isolated`); kural şeması ise
  alana izin verir ve kural doğrulayıcısı onu açık kuralda yasaklamaz. Alan açık
  kuralın kaydına eklenirse açık kuralın sonuçları değişir (§E'deki kontrol
  deneyleri bunu gösterir); böyle bir düzenleme açık kuralı değiştiren bir kural
  değişikliğidir (§8 ve §14.10 kapsamı).
- Yeni yolda mali tatil, dosyanın genel vergi türüne göre değil, işlem belgesine
  bağlı alacak kalemlerine göre değerlendirilir. Bağ kurulamayan veya belirsiz kalan
  durumlarda kesin tarih üretmemek üzere tasarlanmıştır (`needs_review`); bu davranış
  dilimlerin kendi testleriyle sınanmıştır, bu turda ayrıca incelenmemiştir.
- Dilim C kapanış kaydında "bir sonraki dokunuşta düzeltilecek" diye bırakılan üç
  yorum satırı (YI-L1, YI-O1, YI-O3) aynen taşınmıştır: davranış doğru, açıklama
  metni hatalıdır. Bu turda **düzeltilmedi**.

### D.4 Kural şeması (`data/deadline_rule.schema.json`)

Bir isteğe bağlı alan eklendi (`mali_tatil_receivable_basis`); `required` listesi
aynıdır.

### D.5 Alacak kaydı şeması ve doğrulayıcısı

`data/case_receivable_record.schema.json` + `src/receivable_record_validator.py`:
yalnız kontrol eden bir parçadır. Hiçbir akışa bağlı değildir, kayıt üretmez,
canonical veri yazmaz.

### D.6 Bu kurallar bugün neden kullanılamaz (açılış ön koşulları — DEĞİŞMEDİ)

- B2a–B5 dilimleri (alacak bağının girilmesi, idare türünün belge üzerinden teyidi,
  olumlu yarı) yapılmadı.
- İki 6183 hüküm kaydı `unverified`.
- Ödeme emri ve haciz belgeleri için giriş yolu kararı yok: elle olgu girişi yalnız
  `vergi_ceza_ihbarnamesi` belge türünü kabul eder; ofis akışı bu girişi kullanır.
- `src/deadline_rule_activation.py` yalnız İYUK kuralına bağlıdır.
- Avukata sorulacak altı soru açıktır (§G.4) ve kural açılışı için `LEGAL_APPROVED`
  kaydı yoktur; diskte bulunan dilim kayıtlarındaki tek kayıt Dilim C'nin sınırlı
  kaydıdır ve açılışa yetki vermez (§G.3).
- Bu belge türleri için olgu → zaman çizelgesi → süre zinciri gerçek biçimde **hiç
  koşulmadı**; altın örnek testi kuralın **yalnız bellekte** açılmış kopyasıyla
  hesap yapar.

## E. §9 kaydı — LOCKED Row 8'e dokunuş

- **Neden:** kullanıcı talebi (ikinci dalga süre kuralları).
- **Etkilenen sözleşme:** Row 8 süre hesabı (`src/deadline_calculator.py`) ve kural
  şeması; kural kaydı; hüküm kaydı (Row 1 verisi).
- **Gerileme riski:** açık kuralın sonucu değişebilirdi.
- **Ölçüm (geliştirici tanı koşuları — resmî kapı DEĞİLDİR; iki ağaç depo dışına
  çıkarılıp karşılaştırıldı):**

  | Ölçüm | Sonuç |
  |---|---|
  | Açık kural nesnesi | iki ağaçta birebir aynı |
  | Tarih hesabı (`calculate_rule_deadline`), açık kural: 4445 gün (2023-12-01 … 2036-01-31) × 3 adli tatil seçeneği × 15 vergi türü / idare bağlamı = 200025 hesap | çıktı **bayt bayt aynı**; kontrol deneyi (kuralın bellekteki kopyasına yeni alan eklenince) 200025 satırın 26190'ını değiştirdi |
  | Kayıt üretimi (`build_deadline_record`), açık kural, bellekte doğrulanmış sayılan sentetik çapa: 18228 çağrı (4535'i kesin tarihe ulaşır) | çıktı **bayt bayt aynı**; kontrol deneyi (yeni alan eklenmiş deneme kural dosyası) 372 kaydın 53'ünü değiştirdi |
  | Kural seçimi: 50400 deneme | sonuç farkı 0; yalnız açık İYUK kuralı seçildi, taslaklar hiç seçilmedi |
  | Kural, hüküm, belge listesi, corpus politikası ve tatil takvimi doğrulayıcıları | birleşmiş veride geçerli |
  | Veritabanı gerektirmeyen 31 ilgili test modülü (birleşmiş ağaç) | 31/31 çıkış 0; 4552 kontrol geçti, 0 başarısız |

  Kayıt üretimi ölçümü zaman çizelgesi denetimini atlayıp işlevi doğrudan çağırır
  (denetim, olguları doğrulanmamış bir olayın "doğrulanmış" sayılmasına izin
  vermez; bu doğru davranıştır).
- **Dilim onayları:** Row 8 değişikliği dilim bazında kullanıcı tarafından
  onaylanmıştı (Dilim A ve Dilim C; kayıtlar depo dışındadır). O onayların her biri
  birleştirmeyi **açıkça dışarıda** bırakmıştı. Birleştirme 2026-12-12'de ayrıca
  onaylandı (§G.1); bu onay, Row 8 değişikliğinin geliştirme hattına girmesinin
  `CLAUDE.md` §8 onayıdır.

## F. Resmî kapılar (birleştirme commit'i üzerinde)

Kapılar `f54e35d39c3b2470bf7d6573537752196a1377f9` commit'inin baytlarıyla, temiz ve
ayrık (detached) bir kopyada, tek sweep olarak ve **sırayla** koşuldu (§13.1.5).
Beklenen sayılar git'ten türetildi (§13.1.8): 113 test modülü, 20 `*_postgres`
modülü, 6 migration. Çalıştırıcı raporlarında `git.head` bu commit'tir ve
`clean: true`'dur.

| Kapı | Ortam | Zaman (UTC) | Sonuç |
|---|---|---|---|
| `production-parity` | `vergi_ui_runtime`; taze, tek kullanımlık PostgreSQL 16.15 kümesi, yalnız `127.0.0.1`, migration 0001–0006 | 2026-12-11 22:01:12 → 22:11:01 | **exit 0, SWEEP FULL, 113/113 modül PASS, 11077 passed, 0 failed**; 10 counted skip, 14 informational skip |
| `rag-dependency` | kök `.venv` (gerçek faiss / numpy / pypdf / openai / dotenv / httpx2) | 2026-12-11 22:12:22 → 22:12:52 | **exit 0, RAG_GATE_PASS, 3/3 modül PASS, 216 passed, 0 failed**; 0 counted skip; 1 informational skip (çalıştırıcının adıyla muaf tuttuğu tek platform skip'i; etkin sayı 0) |

- 20 `*_postgres` modülünün 20'si gerçek veritabanına karşı koştu (hiçbiri
  atlanmadı).
- **Hiçbir skip PASS sayılmadı.** 10 counted skip'in tamamı, koşunun yapıldığı
  hesapta sembolik bağ oluşturma ayrıcalığı bulunmadığı için koşulamayan
  kontrollerdir (`test_path_containment_isolated` 4,
  `test_path_containment_module_isolated` 4, `test_office_approval_gate_isolated` 2).
  14 informational skip dört modüldedir (`test_rag_bundle_builder_isolated` 5,
  `test_rag_bundle_dependency_smoke` 7, `test_rag_bundle_reader_isolated` 1,
  `test_reconciliation_isolated` 1).
- Guard positive controls iki kapıda da 10/10; `armed_count = expected_armed`
  (258 = 258 ve 7 = 7); ağ ve `.env` engelleme sayaçları 0.
- `protected_manifest_ok: true` (iki kapıda da); gizli-bilgi taraması 226 ve 6
  dosyada 0 isabet; kalıntı listeleri boş.
- Kapılardan sonra kopya temizdir (`git status --ignored` 0 satır); ham
  `data/cases` manifesti kapılardan önce ve sonra **küme olarak** aynıdır (71 dosya;
  aynı yollar ve aynı SHA-256 değerleri, §13.1.2). Geçici veritabanı kümesi
  durduruldu.
- Bu koşu, `0337922` ve sonrasındaki Codex dönemi commit'lerini içeren ve **repoda
  kaydı bulunan ilk** resmî kapıdır (depo dışında başka bir kayıt bulunup
  bulunmadığı bilinmiyor). `6e36924`'ün kendisi üzerinde değil, birleşmiş ağaç
  üzerindedir.
- **Sınır:** bu kayıt (dört belge yolu) kapılardan **sonra** yazılmıştır; kapılar
  kayıt commit'i üzerinde yeniden koşulmamıştır. Çalıştırıcının yürüttüğü hiçbir
  modül bu dört yolun içeriğini okumaz (tek atıf, bir testin `CLAUDE.md` yolunu
  reddedilmesi beklenen bir argüman olarak vermesidir).

## G. Onay ve hukuki sınır

### G.1 Birleştirme onayı

Kullanıcı, 2026-12-12 tarihinde salt-okunur birleştirme incelemesinin karar paketini
(K-1 … K-9) önerildiği gibi onayladı. Onayın kapsamı: uzak deponun yenilenmesi, ayrı
birleştirme dalı ve temiz kopya, yerel birleştirme commit'i, yerel kayıt commit'i,
resmî kapılar ve ayrı oturumda bağımsız kontrol. Kapsam **dışı**: uzak depoya
gönderim, `Codex-dev`'in ilerletilmesi, kural açma, hüküm doğrulama, yeni ofis
paketi, gerçek veri, avukata gönderim.

### G.2 "Önce netleştirme, sonra test" sırası (K-9)

2026-12-11 kayıt turunda bu dal için sıra şöyle yazılmıştı: önce kapsanan örneklerin
beklenen sonuçları dosya avukatıyla netleştirilir, sonra güncel kodla birlikte test
edilir. Kullanıcı 2026-12-12'de netleştirme adımının, dosya avukatının Ekim 2026
tarihli iki formuyla **karşılanmış sayılmasına** karar verdi. **Bu kullanıcının
kararıdır; `LEGAL_APPROVED` DEĞİLDİR** ve kural açılışı için gereken hukuki onayın
yerine geçmez.

Bu kararın dayandığı ölçüm:

- Testteki 26 altın örneğin tebliğ tarihi, beklenen son günü, tatil etkisi metni ve
  beş örnekteki ara tarih cümlesi, dosya avukatının doldurduğu formun satırlarıyla
  **26/26 aynıdır**.
- Formun SHA-256 değeri
  (`1b59885846a7677dd4f4f03be85b2b42c16bcb900d808a76d885d66f84b669f8`) testte
  sabitlenen değerle aynıdır.
- Teyit formunda bu üç kuralın satırları "teyit" ve "ilk sürüm: evet", üç örnek
  ayrıca "doğru" işaretlidir.
- Birleşmiş ağaçta 26 örneğin testi: 232 kontrolün 232'si geçti (resmî kapıda da).
- **Kapsam sınırı:** formdaki 131 örneğin 26'sı bu üç kuralın kapsamındadır (1–6,
  107–121, 127–131). Borçlu huzurunda uygulanan ihtiyati haciz örnekleri (102–106)
  bu kuralların **dışındadır**.
- **DOĞRULANMADI:** formlardaki imzanın geçerliliği. Formların dosya avukatından
  geldiği kullanıcı beyanına dayanır.

### G.3 Sınırlı hukuki onay kaydı (Dilim C)

Dilim C için depo dışında sınırlı bir hukuki onay kaydı vardır; o kaydın kendi
etiketi `LEGAL_APPROVED`'dır. Kapsamı: dosya avukatının 2026-11-22 tarihli ek
cevabının sekiz maddesi, dört konuda (gecikme zammı / faizi, cezalar, alacaklı
idare, sayımın mali tatile değmediği durum). Bu kayıt yalnız üç **taslak** kural
içindir ve kendi ifadesiyle kural açılışı, açık kural ve gerçek dosya için yetki
**vermez**. O cevabın imzası bağımsız doğrulanmamıştır.

Kural dosyasındaki üç taslağın notu ve iki test dosyası "`LEGAL_APPROVED` kaydı
yok" ifadesini taşır. Bu metinleri 2026-11-21'de Dilim 1 (`b674977`) yazmıştır;
yukarıdaki sınırlı kayıttan **öncedir**. Dilim A bu metinlere dokunmamıştır; bu
birleştirmede de **değiştirilmemişlerdir**. Kural açılışı turunda güncel durumla
yeniden yazılmaları gerekir.

### G.4 Kural açılmadan önce avukata sorulmak üzere kayıtlı altı soru (AÇIK)

1. ÖTV ile birlikte, hangi vergiye ilişkin olduğu belirlenemeyen ceza.
2. `penalty_type` alanının okunmaması.
3. İki kelime yazılmış "mal müdürlüğü".
4. **Açık** kuralda tek başına ceza (aşağıdaki nota bakınız).
5. Adında istisna kelimesi gizlenmiş idare.
6. Tek başına ceza veya fer'i alacak ile istisna idaresi birlikteyken erken tarih
   verilmesi.

**Açık kurala ilişkin not (4. soru).** Açık kural, vergi türü olarak yalnız ceza
girilen bir dosyada mali tatili uygulanmış sayar. Bu, birleştirmeden **önceki**
davranıştır; birleştirme bunu **değiştirmez** (§E). Taslak kurallarda aynı durum
kesin tarih üretmez. Soru **açıktır**; avukata sorulmadı.

## H. Birleştirmeyle görünür biçimde değişen davranışlar

1. **Demo atıf denetimi.** "6183 sayılı Kanun m.15/1" atfı birleştirmeden önce
   "madde kaydı yok" sonucunu verir; birleştirmeden sonra "kayıtta bulundu" sonucunu
   verir ve kaydın **doğrulanmamış** olduğunu yazar. Başka atıf sonucu değişmez.
2. **Girdi özeti.** Kural ve hüküm dosyalarının baytları değiştiği için süre üretimi
   ve hukuki araştırma adımlarının girdi özeti değişir. Yarım kalmış bir ofis akışı
   koşusu "girdi değişti" korumasıyla durur ve yeniden başlatılması gerekir; bu
   beklenen, fail-closed davranıştır. (Bu madde kaynak okunarak belirlendi: iki
   dosya bu adımların özet girdileri arasındadır. Özetler iki sürümle yeniden
   üretilip karşılaştırılmadı.)
3. **RAG paketi kimliği değişmez.** Paket kimliğine giren belge listesi, corpus
   politikası ve PDF'ler aynıdır.
4. **Ofis paketi değişmez.** Mevcut iki ofis paketi `afcfb43` commit'inden
   üretilmiştir ve donmuş arşivlerdir. `afcfb43` ile `6e36924` arasında süre hesabı
   dosyaları aynıdır. Birleşmiş uçtan **yeni paket üretimi ayrı bir karardır**; bu
   turda yapılmadı.

## I. Kayıt boşlukları ve doğrulanamayanlar

| Madde | Durum |
|---|---|
| Kol A için depodaki checkpoint kaydı | Bu dosyadan önce **yoktu**. Dilim onayları, inceleme raporları ve dilim kapı sonuçları depo dışındadır. |
| Dilim 1'in kapsam onayı ve iki inceleme raporu | Diskte bulunamadı — **DOĞRULANAMADI**. İçerik bu turda yeniden ölçüldü (kurallar taslak, hükümler doğrulanmamış, testler geçiyor). Dilim 1 kilitli kod değiştirmedi. |
| Dilim A, B1 ve C kapanış kayıtları | Diskte var. 10 dosyanın 8'inin birleşmiş ağaçtaki SHA-256 değeri bu kayıtlardaki değerlerle aynıdır; kalan ikisi (`data/provisions.json`, `test_deadline_rule_payment_order_draft_isolated.py`) yalnız Dilim 1'e aittir. |
| Bu dalın kendi ucundaki (`37acf28`) resmî kapı sonucu | Depo dışında kayıtlıdır (`production-parity` 106/106, `rag-dependency` 3/3); `0337922` öncesi çalıştırıcıyla koşulmuştur. Bu turda o commit üzerinde yeniden koşulmadı. |
| `Codex-dev` ucunun (`6e36924`) kendi resmî kapı sonucu | Repoda kayıt yok; bu turda o commit üzerinde ayrıca koşulmadı (§F). |
| Model örtüşmesi | Dilim kayıtlarına göre A, B1 ve C'yi Opus 5.5 yazmış, Fable 5.2 incelemiştir; Dilim 1 için model bilgisi doğrulanamadı. Bu birleştirme turunu Fable 5.2 yürüttü. Bu tur bir **entegrasyon** çalışmasıdır; bu dalın taze bir bağımsız kod incelemesi sayılmaz. |

## J. Önceki kararın yerini alan satır

2026-12-11 kayıt turundaki "iki ürün dalı ayrı kalır" kararı,
`product/deadline-rules-wave2` bakımından kullanıcının 2026-12-12 birleştirme
onayıyla **SUPERSEDE** edilmiştir. O kaydın metni **değiştirilmemiştir**.
`product/penalty-basis-review` ayrı kalmaya devam eder.

## K. Bağımsız kontrol

Bu kayıt commit'lenmeden önce birleştirme commit'i, kapı çıktıları ve bu kaydın
taslak metni, turu yürüten oturumdan ayrı ve temiz bir oturumda, salt-okunur olarak
kontrol edildi. Rapor ve ham çıktılar depo dışındadır.

| Kalem | Değer |
|---|---|
| Kontrolü yapan model | Sonnet 5.5 (turu yürüten model Fable 5.2); oturum kaydındaki model yanıtlarının tamamı bu modeldir |
| Sonuç | `MERGE_COMMIT_VERIFIED=YES`, `READY_FOR_COMMIT=YES` |
| Bulgular | 0 Kritik / 0 Yüksek / 0 Orta / 3 Düşük / 6 Gözlem |
| Birleştirme | Ayrı bir klonda yeniden üretildi: aynı ağaç. 452 dosyanın hiçbiri iki ebeveynden birinin baytları dışında değil. |
| Açık kural | Kontrolün kendi karşılaştırması (`Codex-dev` ucu ↔ birleşmiş ağaç): 340687 çıktı satırında 0 fark (tarih hesabı 301350, kayıt üretimi 27673, kural seçimi 11664). Pozitif kontrol: alan açık kurala eklenince 301350 satırın 40125'i ve 27673 satırın 6715'i değişti. |
| Resmî kapılar | Yeniden koşulmadı; çalıştırıcı raporları ve ham günlükler §13.1.1 sırasıyla değerlendirildi, sonuç §F ile aynı. |
| Kontrolün ölçemediklerinden başlıcaları | Kullanıcının onay mesajının kendisi (yalnız onay notu görüldü); uzak deponun gerçek durumu (ağ kullanılmadı); form imzalarının geçerliliği; hukuki doğruluk. Tam liste kontrol raporundadır. |

**Bağımsızlık sınırı (açık beyan).** Kontrol oturumu çalışırken bir danışman
aracına iki kez başvurdu; oturum kaydına göre bu araç Fable 5.2 ile, yani turu
yürüten modelle aynı modelle çalıştı. Kontrol raporuna göre danışman yalnız görüş
verdi; ölçümlerin tamamı kontrol oturumunun kendi komutlarıdır. Kontrol bu nedenle
ölçümler bakımından farklı bir modelin işidir; danışmanlık bakımından tam model
ayrılığı **yoktur**.

**Bulguların işlenişi.** Üç Düşük bulgunun üçü de açıklama metnine ilişkindir;
davranışa ilişkin bulgu yoktur. Her biri turu yürüten oturumca yeniden ölçüldü.

- **Birleştirme commit'inin mesajı "üç yeni kural" der.** Doğrusu: iki kural
  yenidir; ödeme emri taslağı `Codex-dev`'de zaten vardı ve güncellendi (§D.1).
  Mesaj ayrıca genişleyen `import` ifadesini anmaz (§D.3). Commit mesajı
  **değiştirilmedi**: değiştirmek commit'i yeniden yazmayı gerektirir ve böyle bir
  yetki yoktur. Düzeltme bu maddedir.
- **`LEGAL_APPROVED` ifadesi.** §A, §D.6, §G.3 ve §L, Dilim C'nin sınırlı kaydını
  ve onun kural açılışına yetki vermediğini açıkça yazacak biçimde düzeltildi.
- **Hesaplayıcı sayımı.** §D.3 düzeltildi (önceki metin "71 aynı / 22 yeni"
  diyordu).
- **Gözlemler.** Korumanın yalnız veriye dayandığı §D.3'e eklendi. "İlk kayıtlı
  kapı" ve `data/cases` manifesti ifadeleri §F'de daraltıldı. Kural notlarındaki
  eski ifade §G.3'e yazıldı. Girdi özeti maddesinin kaynak okunarak belirlendiği
  §H'ye yazıldı. §E'deki 26190 sayısı, ham çıktısı saklanmadığı için kontrol
  oturumunca yeniden türetilemedi; turu yürüten oturum kontrol deneyini yeniden
  koştu (çıktının SHA-256 değeri ilk koşunun özetindeki değerle aynıdır) ve sayıyı
  satır satır karşılaştırmayla yeniden elde etti.

**Sınır.** Bu bölüm ve yukarıdaki düzeltmeler ilk kontrolden **sonra** yazıldı. Aynı
kontrol oturumundan dört belge yolunun son hâli için, danışman aracı
kullanılmadan yapılmak üzere, dar bir son kontrol istendi; onun sonucu bu dosyada
**yer almaz** (bir dosya kendi son baytlarının kontrol sonucunu içeremez) ve
kullanıcıya kapanış paketinde sunulur. O son kontrolden sonra bu dosyada yalnız
onun işaret ettiği dar söz düzeltmeleri yapılmış ve bu paragraf güncellenmiştir.

## L. Bu kaydın İDDİA ETMEDİĞİ şeyler

- Herhangi bir süre kuralının açıldığını, bir hüküm kaydının doğrulandığını veya
  kural açılışı için `LEGAL_APPROVED` kaydı bulunduğunu (diskte bulunan dilim
  kayıtlarındaki tek kayıt Dilim C'nin sınırlı kaydıdır, §G.3).
- Ödeme emri, haciz, e-haciz veya ihtiyati haciz belgeleri için kesin tarih
  üretilebildiğini.
- Açık kuralın davranışının hukuken yeniden teyit edildiğini (yalnız
  **değişmediği** ölçüldü).
- §E'deki tanı koşularının resmî kapı olduğunu.
- Resmî kapıların kayıt commit'i üzerinde koşulduğunu (birleştirme commit'i
  üzerinde koşuldu, §F).
- `Codex-dev`'in ilerletildiğini veya uzak depoya gönderim yapıldığını.
- Bağımsız kontrolün danışmanlık bakımından da tam model ayrılığı taşıdığını ya da
  bu dosyanın son baytlarını kapsadığını (§K).
- Bir Row, Step veya Slice'ın LOCK edildiğini; Adım 10'un başladığını.
- Pilotun, ilk gerçek dosyanın veya ilk ücretli müşterinin hazır olduğunu.

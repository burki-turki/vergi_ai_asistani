# Codex Era Record Closure — Local Legislation Preview, 0337922 Retrospective §9 Record, A14 Closure

**RECORD ONLY — NOT A ROADMAP LOCK.** Bu dosya tarihsel kanıttır, canlı politika
değildir. Canlı kurallar yalnız `AGENTS.md` / `CLAUDE.md` §1–§14'tedir. Bu kayıt
hiçbir Row, Step veya Slice'ı LOCK etmez; yeni bir roadmap Row numarası icat etmez;
`§4` sırasını ve Pilot Readiness adım numaralarını değiştirmez.

**Redaksiyon sözleşmesi (bağlayıcı).** Bu belge mutlak yerel yol, Windows kullanıcı
adı, e-posta, parola, anahtar, taraf adı veya gerçek dosya içeriği **içermez**.
Dosya avukatı **"dosya avukatı"** olarak anılır. Commit SHA'ları, dosya SHA-256
değerleri ve sayaçlar gerçektir.

---

## A. Status and evidence boundary

| Kalem | Durum |
|---|---|
| Bu kayıt turu | **Yalnız belge:** bu dosya + `INDEX.md` satırı + `AGENTS.md`/`CLAUDE.md` pointer'ı. Kaynak, test, migration, veri veya kural dosyasına DOKUNULMADI. |
| Kayıt tarihi | 2026-12-11 |
| Kapsanan dal / commit | `Codex-dev` @ `7327664` (uzak dalla eşit, çalışma ağacı temiz) |
| Roadmap sırası (§4) | **DEĞİŞMEDİ.** Satır 19 `ACTIVE / NEXT`, Pilot Readiness Adım 10 `ACTIVE / NEXT` olarak kalır. |
| Bu kayıt bir LOCK mu? | **HAYIR.** Codex dönemi işlerinin kullanıcı tarafından LOCK edildiği bir kayıt bulunmadı. |
| Pilot production-ready mi? | **HAYIR — iddia edilmez.** |

Bu turda test, resmî kapı (`production-parity` / `rag-dependency`), ağ, veritabanı
veya gerçek veri **çalıştırılmadı/kullanılmadı**. Aşağıdaki sayaçlar önceki
bağımsız inceleme raporlarından alınmıştır ve bu turda yeniden ölçülmemiştir.

## B. Codex-dönemi commit envanteri (`214d90b`..`7327664`)

| Commit | Tarih | İçerik | Dokunulan dosyalar |
|---|---|---|---|
| `0337922` | 2026-12-11 | Windows ACL kontrolü, gizli bilgi taraması kapsamı, anahtar-saklama reddi tanısı | `scripts/run_ui_tests.py`, `ui/tests/test_run_ui_tests_isolated.py`, `ui/tests/test_key_custody_isolated.py` (3 dosya, +349/−18) — **§D** |
| `e45f3cb` | 2026-12-11 | `AGENTS.md` eklendi (1832 satır) | `AGENTS.md`. `CLAUDE.md` ile satır sayısı eşit (1832); araç/dal adları ve arşiv-atıf cümleleri dışında fark gözlenmedi (adlar normalize edilince 16 farklı satır). |
| `0766bd4` | 2026-12-11 | Ağsız sentetik mevzuat arama | `src/local_legislation_search.py`, `ui/tests/test_local_legislation_search_isolated.py` |
| `7bb27e1` | 2026-12-11 | Ağsız mevzuat PDF arşivi | `src/local_legislation_archive.py`, `ui/tests/test_local_legislation_archive_isolated.py` |
| `7327664` | 2026-12-11 | Yerel mevzuat önizleme ekranı | `ui/local_legislation_preview.py`, `ui/templates/local_legislation_preview.html`, `ui/tests/test_local_legislation_preview_isolated.py` (3 dosya, +1583) |

Bu dört özellik (`0766bd4`, `7bb27e1`, `7327664`) **canonical roadmap'te Row
değildir**; Legal Knowledge Engine (Row 1, LOCKED) ve RAG bundle zincirinden
**bağımsız**, ağsız, yalnız yerel ve yalnız-okunur bir görüntüleme/arama yardımcısıdır.
Hiçbiri `data/cases/**`, `data/documents.json`, `data/provisions.json` veya corpus
policy dosyasına yazmaz (bu turda ayrıca doğrulanmadı; commit dosya listesi yukarıdaki
gibidir). `src/ingest.py`, `src/retriever.py`, `rag_bundle.*` ve Legal Knowledge
Engine modülleri bu commit'lerde DEĞİŞMEMİŞTİR.

## C. Yerel mevzuat önizleme — bağımsız inceleme zinciri

Kapsam: `ui/local_legislation_preview.py`, `ui/templates/local_legislation_preview.html`,
`ui/tests/test_local_legislation_preview_isolated.py`; bağlam olarak
`src/local_legislation_archive.py` ve `src/local_legislation_search.py` (salt-okunur).
Yazan oturumdan ayrı, salt-okunur inceleme oturumları (CLAUDE.md §14.4).

| Tur | Sonuç | Özet |
|---|---|---|
| 1. inceleme (ilk) | `READY_FOR_COMMIT=NO` | **H1** dipnot sezgisi sessizce metin kesebiliyordu; **H2** test dosyası resmî koşucunun beklediği özet satırını üretmiyordu (`ZERO_CHECK_UNDOCUMENTED` riski); **M1–M3** kaynak/sürüm etiketi, resmî bağlantı etiketi ve taslak etiketi eksikleri. |
| Dar düzeltme | kullanıcı onaylı kapsam | H1: uyarı eklendi (sezgi korundu ama sessiz değil); H2: kardeş testlerin `SweepTestResult` + `main()` kalıbı; M1–M3 kapatıldı. Test dosyası `test_local_legislation_preview.py` → `test_local_legislation_preview_isolated.py` yeniden adlandırıldı. |
| 2. inceleme (yeniden) | `READY_FOR_COMMIT=NO` | 0 Critical / 0 High / **1 Medium** / 5 Low / 9 Observation. Engelleyen tek madde **Orta-1**: arama sonucu alıntısında atlanan satır uyarısı yoktu. **Düşük-1**: tebliğ sekmesi genel uyarısı test edilmiyordu. Kullanıcı "Evet, düzelt" dedi. |
| Son inceleme | **`READY_FOR_COMMIT=YES`** | 0 Critical / 0 High / 0 Medium / 0 yeni Low / **3 Observation**. Orta-1 ve Düşük-1 kapandı. Bozma denemeleri (uyarıyı silme / her yerde gösterme) testi düşürdü. |

Sayaçlar (inceleme raporlarından, bu turda yeniden ölçülmedi): önizleme **29/29**,
arşiv **10/10**, arama **11/11**. `data/cases` incelemeden önce ve sonra boş.
İncelenen dosya SHA-256 değerleri commit baytlarıyla eşleşti:

| Dosya | SHA-256 |
|---|---|
| `ui/local_legislation_preview.py` | `69ad48b0e6b70fef2672918fb7b198fec93acb13172de27caf4fce9f9c12256d` |
| `ui/templates/local_legislation_preview.html` | `abd841936b01cff7684de8a98467f598693ddc55a3b3bdba727f8f5a6a4411a3` |
| `ui/tests/test_local_legislation_preview_isolated.py` | `60da02d087dd294dba6f53124c4b8a867866b6c33706afeb1680d8795feeaebc` |

**Commit onayı** (`COMMIT_APPROVED`) ve **push onayı** (`PUSH_APPROVED`) kullanıcı
tarafından ayrı mesajlarla verildi; dal `origin/Codex-dev`'e normal (force'suz) push
ile gönderildi. `READY_FOR_COMMIT=YES` commit yetkisi değildir (§14.4).

**Açık, bloklamayan maddeler (kayıtlı):**

1. **Gerçek PDF paketi yok.** Dipnot sezgisi ve madde sınırları (`ARTICLE_ENDS`) yalnız
   sentetik veride denendi. `data/mevzuat/` içinde yalnız `bkk_2016_9385.pdf` ve
   `ornek.pdf` vardır; önizlemenin beklediği mevzuat PDF paketi bu bilgisayarda
   bulunmuyor. Gerçek metinde davranış **DOĞRULANAMADI**.
2. **Hukuki açıklama metinleri avukat onaylı değildir** (§14.10). Ekran bunları
   "Taslak açıklama · avukat onaylı değil" etiketiyle gösterir. Gerçek kullanım
   öncesi onay şarttır — sıra **§F.3**.
3. Düşük (4): satır sonu tiresi korunuyor; 403/500 yanıtlarında güvenlik başlıkları
   eksik; ek PDF'lerin kaynak/metin-türü alanı doğrulanmıyor; atlanan bölgenin iki
   yanı tek paragrafa birleşebiliyor.
4. Gözlem (3): yukarıdaki 1 ve 2 ile yeni arama-uyarı testinin yalnız 5604 m.1
   fixture'ını kapsaması.
5. GİB resmî bağlantı kimlikleri ağsız doğrulanamaz.

## D. `0337922` — geriye dönük §9 değerlendirmesi

**Başlık: Ön onay doğrulanamadı. Geriye dönük teknik değerlendirme.**

`CLAUDE.md` §9, DONE / LOCKED bir row'a dokunmadan önce nedenin, etkilenen locked
contract'ın ve regression riskinin raporlanmasını ister. Commit `0337922` (2026-12-11)
bu raporlama OLMADAN atıldı; bu kayıt turunda git kayıtlarında ve repoda bu kapsama
verilmiş bir ön onay **bulunamadı**. Tarihli bir eski onay sonradan bulunursa bu
bölüme eklenir; bulunana kadar durum "**ön onay doğrulanamadı**"dır.

**Etkilenen locked contract'lar:**

| Dosya | Hangi kilitli sözleşme |
|---|---|
| `scripts/run_ui_tests.py` | Pilot Readiness Adım 3 (Runner / Environment / Skip Reporting) — §13.1.1 resmî gate sözleşmesinin çalıştırıcısı |
| `ui/tests/test_run_ui_tests_isolated.py` | Adım 3 T.1 testi |
| `ui/tests/test_key_custody_isolated.py` | Row 19D Slice 1 — Local Key Custody (yalnız **test**) |

**Üretim kodu değişmedi.** `git diff 0337922~1 0337922` `src/`, `ui/services/` ve
`scripts/sweep_env_guard.py` için boştur; üç dosya `.py` çalıştırıcı + iki testtir.

**Değişikliğin gerekçesi (commit başlığı + diff'ten çıkarım; kullanıcı talebinin
kendisi doğrulanamadı):**

1. **Windows ACL kontrolü.** Eski kontrol `USERNAME` ortam değişkeni ve hesap adına
   bakıyordu; sandbox hesabı adı farklı olduğunda yanlış başarısızlık verebiliyordu.
   Yeni kontrol (`verify_icacls_private`) her ACE'yi SID'e çözer ve tam olarak
   {token kullanıcısı, SYSTEM, Administrators} üç ACE'sini, her biri açık ve
   devralınabilir (`OI`,`CI`,`F`) olarak bekler. Çıkarım (diff'ten): eski testteki
   `codexsandbox` ad kontrolü kaldırılmıştır.
2. **Gizli bilgi taraması kapsamı.** Ortamda `GIT_CONFIG_KEY_n=safe.directory` /
   `GIT_CONFIG_VALUE_n=<checkout yolu>` varsa, bu değer "ebeveyn gizli değer" sayılıp
   günlüklerde (traceback dosya adı, test iddia satırı) yanlış pozitif üretiyordu.
   `safe_directory_log_values()` yalnız **tam olarak bu checkout yoluna eşit**,
   biçimi doğrulanmış (`..` / boş parça yok), başka bir yasaklı değişkenle bayt-bayt
   aynı olmayan değer için, yalnız iki gözlenen log biçiminde (`File "...", line N`
   ve `PASS|FAIL ... (yol)` satırının sonundaki yol) muafiyet tanır.
3. **Anahtar-saklama reddi tanısı.** `test_key_custody_isolated.py` başlatma
   başarısızlığında gizli bilgi sızdırmadan aşama/hata sınıfı/errno ve (Windows'ta)
   `CreateFileW` erişim-reddi nesne türünü raporlar; ilk başarısızlıktan sonra
   bağımlı kontroller sessizce bitirilir (`_InitialCustodyFailure`).

**Gizli bilgi taramasında hâlâ taranan dosyalar ve desenler (kaynak:
`scripts/run_ui_tests.py`, `Sweep` secret scan döngüsü):** her modülün **`stdout_log`
ve `stderr_log`** dosyaları (okunabilen her biri `files_scanned`'e sayılır);
`SECRET_PATTERNS` değişmedi; `parent_env_value` taraması korunur. Muafiyet yalnız
yukarıdaki dar yol biçimine uygulanır; aynı yolun muafiyet dışı **her** geçişi
(köke ek, `..` ile çıkış, çıplak kök, `token=` önekli kullanım) hâlâ
`parent_env_value` olarak işaretlenir.

**Doğrulayan testler** (`ui/tests/test_run_ui_tests_isolated.py`, commit'te eklenen
kontroller): yapılandırılmış checkout yolu çocuk ortamdan yasaklı kalır; yalnız
kanonik checkout çocuk yolları iki log biçiminde muaf; muafiyet dışı her geçiş
işaretlenir; bağımsız parola/Bearer/Anthropic-anahtar desenleri hâlâ tetiklenir;
başka yasaklı değişkenle paylaşılan yol muafiyet kazanmaz; bozuk/ilgisiz Git ayarı
ve bilinmeyen yol muafiyet kazanmaz; ACL SID çapraz kontrolü yabancı, eksik, çift,
devralınmış, çözülemeyen ve zayıflatılmış ACE'leri reddeder.

**Regression riski (değerlendirme):** (i) muafiyet yalnız tam checkout yolunu ve iki
log biçimini kapsar — yolun gizli değer olarak başka bir bağlamda geçmesi hâlâ
yakalanır; (ii) ACL kontrolü daha sıkıdır (SID eşitliği, üç ACE, miras yok), daha
gevşek değildir; (iii) key-custody değişikliği yalnız test tanısıdır, üretim
davranışı değişmez. Kalan risk: bu kayıt turunda `scripts/run_ui_tests.py
--profile production-parity` **koşulmadı**, dolayısıyla `0337922` için resmî kapı
sonucu repoda kayıtlı değildir — **DOĞRULANAMADI**.

## E. A14 kararı — eski büro kurulumu için kapatıldı

**Kayıt metni (kullanıcı kararı, 2026-12-11):** *Eski büro kurulumu için karara
bağlandı. Cihaz değişikliği nedeniyle güncel pilotta uygulanmıyor.*

Kanıt zinciri (pilot paketi, repo dışı; yollar redakte):

- 2026-11-24: kullanıcı yanıtı "Evet, daralt" = **A14 (b)**; karar kaydı
  `03_A14_Izin_Karari_T3.txt` (pilot paketinin `girdi` klasörü, repo dışı). Pilot klasörünün izni kurulumdan önce
  yalnız büro kullanıcısı, SYSTEM ve Administrators'a daraltılır; komut grup adına
  değil sabit SID'lere göre yazılır.
- Üçüncü bağımsız inceleme: A14'e ilişkin **YM-1 kapandı**; §4.0 izin komutu sentetik
  klasörde denendi ve yazıldığı gibi çalıştı. Raporun `NO` sonucunun gerekçesi **ayrı
  bir bulgudur (ZM-1:** prova kutusunun kılavuzun kendi sırasıyla işaretlenememesi);
  A14 değildir.
- Sonradan büro bilgisayarı pilottan çıkarıldı (saat sorunu; geliştirici bilgisayarı
  kararı). A14 bu nedenle **güncel pilotta uygulanmıyor**.

Geliştirici bilgisayarındaki klasör izinlerinin doğrulanması **A14'ün konusu değildir**;
o cihazın kendi prova kaydında yer almalıdır (**ÖNCEDEN KAPANMIŞ SAYILMAZ**).

## F. Kullanıcı kararları (2026-12-11, sohbet)

Aşağıdakiler kullanıcının bu turda verdiği kararlardır; hiçbiri bir LOCK değildir,
hiçbiri kod veya veri değişikliğini yetkilendirmez.

1. **İlk müşteri: yalnız yerel concierge.** İlk gerçek dosya, dosya avukatıyla,
   operatör eşliğinde, pilot için belirlenecek bilgisayarda baştan sona yürütülür.
   Beklenen sonuç: avukatın belgeyi, süre hesabının dayanağını ve raporu kontrol
   edip dosyayı tamamlayabilmesi. Sunuculu kullanım, bu denemeden sonra **ayrı ürün
   kararı** olarak ele alınır. (Adım 11/12 kapsamı değişmedi.)
2. **İki ürün dalı ayrı kalır.** Karşılaştırma tabanı `Codex-dev` @ `7327664`.
   - `product/deadline-rules-wave2` — `Codex-dev`'e girmemiş **4 commit**
     (`b674977`, `b796194`, `f14bb87`, `37acf28`; Kol A: ödeme emri / haciz /
     ihtiyati haciz taslak kuralları ve mali tatil dilimleri). Tarihi doğrudan
     etkilediği için birleştirme incelemesinde **ilk sıraya** alınır; önce kapsanan
     örneklerin beklenen sonuçları dosya avukatıyla netleştirilir, sonra güncel
     kodla birlikte test edilir.
   - `product/penalty-basis-review` — **1 commit** (`4d7c856`, kurgusal dosyalarda
     ceza ihbarnamesi dayanak karşılaştırma raporu). **Ayrı demo olarak kalır**;
     dosya avukatı örnek raporu inceleyip gerçek dosyada hangi karşılaştırmanın işe
     yarayacağını söyledikten sonra entegrasyon kapsamı belirlenir.
   - Bu kayıt turu iki dalı **birleştirmez, rebase etmez, değiştirmez.**
3. **Avukat onayı: dosyanın işlem sırasıyla.** Önizlemenin ilişki kartları metinleri
   hâlen "Taslak açıklama · avukat onaylı değil" etiketini taşır. Önerilen sıra:

   | Sıra | Açıklama metinleri | İnceleme odağı |
   |---|---|---|
   | 1 | VUK 107/A ve 596 sayılı Tebliğ m. 9 | Elektronik tebligat ekranında hangi tarihin neyi ifade ettiği; ilgili madde ve dayanak bağlantıları aynı pakette |
   | 2 | İYUK m. 7 ve 8 | Dava açma süresi, başlangıç ve son gün açıklamaları |
   | 3 | 5604 m. 1 ve İYUK m. 61 | Mali tatil ve çalışmaya ara verme; her biri için uygulandığı ve uygulanmadığı birer örnek |
   | 4 | İYUK m. 9–14 | Önce üst makama başvuruyu anlatan m. 11, ardından diğer özel başvuru ve usul açıklamaları |

   **İlk gönderim yalnız 1. paket.** Avukat ekranda göreceği cümleyi, dayandığı resmî
   metni ve bir örnek tarihi yan yana görür; verdiği onayın hangi ifadeyi kapsadığı
   açık olur. Bu kayıt **`LEGAL_APPROVED` DEĞİLDİR**; gönderim ayrı bir iş olarak
   hazırlanır ve gönderimden önce kullanıcı onayı alınır (§14.10, §8).

## G. Açık / doğrulanamayan maddeler (özet)

| Madde | Durum |
|---|---|
| Adım 10 (ilk gerçek dosya) | **ACTIVE / NEXT — BAŞLAMADI.** Avukat yazılı onayı, hard-block eki, imzalı rıza ve P6 `ALINMADI` (`docs/operations/concierge-real-case-pilot.md`). |
| Gerçek dosyanın işleneceği bilgisayarın güncel hazırlığı | Repoda kayıt yok — **DOĞRULANAMADI** |
| `0337922` resmî kapı sonucu | Repoda kayıt yok — **DOĞRULANAMADI** |
| Gerçek mevzuat PDF'siyle önizleme davranışı | **DOĞRULANAMADI** (§C.1) |
| Mevzuat açıklama metinlerinin avukat onayı | **ALINMADI** (§C.2, §F.3) |
| `product/*` dallarının entegrasyonu | **BAŞLAMADI** (§F.2) |
| Abonelik / lisans / sunucu dağıtımı | **BAŞLANMADI / BLOKE** (Adım 11–12) |

## H. Bu kaydın İDDİA ETMEDİĞİ şeyler

- Codex dönemi işlerinin LOCK edildiğini, roadmap'e Row olarak girdiğini veya
  production-ready olduğunu.
- `0337922`'nin §9 açısından önceden onaylı olduğunu (bkz. §D: doğrulanamadı).
- Mevzuat önizleme metinlerinin hukuken doğru veya onaylı olduğunu.
- Pilotun, ilk gerçek dosyanın veya ilk ücretli müşterinin hazır olduğunu.
- Herhangi bir testin bu turda yeniden çalıştırıldığını.

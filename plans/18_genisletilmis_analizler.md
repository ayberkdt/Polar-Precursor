# 18 — Karşılaştırmalar ve dayanıklılık analizleri

28 Aralık 2026. Ana analizin (`17`) yanında koşulan her şey burada. Hepsi **ikincil**: karar kuralına girmez, makalede ve posterde "ikincil" ya da "keşif" diye yazılır. Gerçek fırtınalardaki ilk sonuç hemen aşağıda; "Keşif" bölümü ve "keşif" yazan satırlar dışındaki bütün sayılar sentetik.

## Keşif: gerçek fırtınalar

CHAMP 2001-2005, pilotun kümelerinden orta ve üstü 24'ü, 17 081 örnek, 30 Aralık akşamının kodu. Bu fırtınaları pilot görmüştü: **keşiftir, doğrulama değildir**. Raporlar: `kanit/kesif_rapor_2026-12-30.md`, `kanit/kesif_ikincil_2026-12-30.md`. Yüzdeler RMSE azalması, köşeli ayraç %95 aralık.

| Soru | Sonuç |
| --- | --- |
| H1: M / B3 | **+10,7 [+7,5, +14,4]**, p = 0,001 |
| H1b: Mc / B3c (tam kontrol) | **+1,9 [+0,8, +2,8]**, p = 0,001. %3 eşiğinin altında: kurala göre "desteklenmedi" |
| Kazancı hangi kontrol alıyor | Önce orta enlem: yalnız kutba giderken geçilen parçalarla B3m → Mm +3,6 [+2,4, +4,7]; altı saatin bütün geçişleriyle +1,9. Eğrilebilen sürücüler almıyor: B3n → Mn +11,3 [+8,2, +14,1] |
| Hangi enlem, ne kadar önceden | Bir buçuk saat sonrası için en iyisi 40-55°, 2,9 saatten sonra kutup (`19`, `fig17`) |
| En güçlü taban, B3x → Mx | +0,9 [+0,1, +1,8] |
| Aynı soru ağaçlarla | B3 → M +8,2 [+4,5, +11,8]; B3m → Mm +1,7 [−0,8, +4,0] |
| Enerji ölçüleri de tabandayken, B3g → Mg (5. soru) | +1,3 [+0,4, +2,1]: 2. sorunun kazancından %68'i kalıyor [%35, %99]; karar verilemedi (`19`) |
| Öngörü süresi, Mc / B3c, süreye ayrı model | Beş kutu: +0,3, +1,9, +3,2, +3,4, +2,9. Kayıtlı tek modelle ilk kutu −1,4 çıkıyor, çünkü bütün sürelere aynı katsayıyı veriyor |
| Kutup önden mi gidiyor (3. soru) | Kazancın süreyle büyümesi, kutuptan ekvatora eksi ekvatordan kutba: +4,0 puan [+2,3, +5,5] (`19`) |
| Yalnız kutup geçişi geç gelirse, Mc / B3c | 45 dk: +2,9. 90 dk: +3,4. 3 saat: +0,1. 24 saat: −0,3 |
| Kutuptaki sapma ekvatorda ne zaman | En çok 3 saat sonra uyuşuyor [2,3, 3,0]. Hız ölçümü değil: hiçbir şey taşınmayan sentetik yıllarda da böyle tepe çıkıyor (`19`) |
| 144 seçenek bileşimi, Mc / B3c | Ortanca +1,9; %94'ünde kazanç var, %65'inde aralık sıfırın üstünde, %18'inde kazanç ≥ %3 |
| H4: kendi geçmişi, adil rakibe (Db) karşı | +51 [+44, +57] |
| Hata, 100 × ln yoğunluk | Mc 7,7; M 8,4; B3 9,4; Liu 2010 ayarlı 10,1; NRLMSIS 2.1 ayarlı 11,9; JB2008 ayarlı 12,3 |

- **Kazancın beşte dördünden çoğu kutba özgü değil.** Aynı altı saatin alçak ve orta enlemi tabana girince gidiyor. Kalanı 55°'nin kutup tarafına özgü; hangi enlemin ne kadar önceden haber verdiği `19`'da.
- **%3 eşiği bu boyda bir pay için yüksek.** Gerçek pay %2 ise kural 103 kümede %14 olasılıkla "desteklendi" diyor, %3 ise %50, %5 ise %99 (`power.csv`). Ne yapılacağı `17`'de soruldu.
- **Bir fırtına 1. sorunun üçte birini taşıyor.** Ekim 2003 (küme 45) çıkarılıp her şey baştan kurulunca H1 +7,2; H1b değişmiyor (+2,0). Öteki fırtınalar ve katların dağıtımı: `21`, "Sayılar ne kadar oynak".

- **Fırtınanın tepesinde yayımlanmış en iyi modelden iyi değil** (`engineering.csv`, 31 Aralık). Her fırtınanın en yüksek geçişinde hata: Liu ve ark. 2010, son geçişe göre ayarlanmış, %18,7; M %21,3; Mc %18,5; JB2008 ve NRLMSIS 2.1, ayarlanmış, %30,4 ve %27,9. Hepsi tepeyi düşük veriyor, %12-20. Bütün geçişlerde sıra başka: Mc %7,7, M %8,4, Liu %10,2, NRLMSIS 2.1 %11,8, JB2008 %12,3.
- **Kazanç, L1'in zaten bildiği bir şey değil** (`l1_lead.csv`, 31 Aralık). Bütün modeller, tabanlar da, L1'in ölçtüğü ama henüz varmamış rüzgarı (ortanca 48 dakika) bilince 1. soru +%10,0 [+7,8, +12,3], 2. soru +%2,1 [+1,0, +3,0], 3. soru +3,1 puan [+1,7, +4,3], 5. soru %64 [37, 86]. Sabit 30, 45 ve 60 dakika da aynısını veriyor (`kanit/surucu_bilgisi_2026-12-31.py`).

### 30 Aralık düzeltmesi

Aynı soruların yanıtı ham dosyalardan, projenin kodu olmadan ikinci kez hesaplandı (`kanit/bagimsiz_hesap_2026-12-30.py`, `…_cikti_2026-12-30.txt`): ayrı okuma, ayrı bölütleme, ayrı sürücüler, scikit-learn. 55 fırtınanın hepsi, 17 081 satırın 17 070'i ve bütün sütunlar tutuyor (geçiş ortalamalarında tipik fark %0,02). Tutmayan yerlerde plan ile kod ayrıydı:

| Ne | Planda | Kodda | Şimdi |
| --- | --- | --- | --- |
| Son şoktan beri süre | 48 saatte doyar (`06`) | Doymuyordu; keşifte 1 700 saate, sakin yıllarda aylara çıkar ve doğrusal modeli sürükleyebilir | 48 saat |
| Anlık güneş rüzgarı | Son 30 dakikanın ortalaması (`06`) | Tek dakika; boşsa eğitim ortalaması yazılıyordu (hızda satırların %11'i) | Son 30 dakika |
| Hafıza sütunları | — | Ağırlığın yarısı eksikse boş | Yirmide biri yeter: havuz kuralının izin verdiği 3 saatlik boşlukta 1 saatlik hafıza da dolu kalır |
| Ters deneyin sürücüleri (3. soru) | t0'da bilinenler | Bir önceki kutup geçişinden, 25 dakikaya kadar bayat | Kendi t0'ından |

Boşluk kuralı kutupsuz modellerin hatasıyla seçildi, kazanca bakılarak değil: B3c'nin hatası 8,34'ten 8,08'e indi. Kazançlar da değişti: H1 +9,3'ten +10,7'ye, H1b +2,9'dan +3,5'e, 3. soru +2,7'den +4,3'e, 5. soru %96'dan %87'ye. Hepsi eski aralıkların içinde.

**Aynı günün akşamı kontrol tamamlandı.** Buradaki H1b +%3,5 ve 5. soru %87, kontrolün altı saatin yalnız yarısını bildiği sürümden. Şimdiki sayılar yukarıdaki tabloda; neden ve ne kadar değiştiği `19`, "Kontrol neden değişti". İkinci elden hesap yeni kontrolle de tutuyor: H1b ikisinde de +%1,9, 3. soru +4,2 ve +4,0. 29 Aralık'ın ve bu sabahın paketindeki sayıları kullanma.

## Önce şunu bil: M'nin B3'ü geçmesi kutup bilgisi demek değil

Sentetik yıllarda, kutuptan ekvatora **hiçbir şey taşınmıyorken** de M, B3'ten iyi çıkıyor. Dünyaların hata düzeyi pilotunkine ayarlı; doğru yanıt sıfır (betik ve çıktı: `kanit/sahte_kazanc_2026-12-28.py`, `…_cikti_2026-12-28.txt`; 28 Aralık'ın daha gevşek kontrolüyle):

| Dünya | Küme | M / B3 | Mm / B3m | Mn / B3n | **Mc / B3c** |
| --- | --- | --- | --- | --- | --- |
| Kutup payı 0, bir yıl, sekiz dünya | 26-27 | +0,8 … +2,9 | −0,9 … +1,2 | +0,4 … +1,9 | **−0,9 … +0,5** |
| Kutup payı 0, beş yıl, A yasası | 137 | +2,3 [+1,6, +2,9] | +0,6 [+0,2, +0,9] | +2,1 [+1,4, +2,8] | **+0,4 [+0,1, +0,7]** |
| Kutup payı 0, beş yıl, B yasası | 137 | +2,1 [+1,4, +2,8] | +0,4 [+0,1, +0,7] | +2,2 [+1,5, +2,8] | **+0,4 [+0,0, +0,7]** |
| Kutup payı 0,25, bir yıl, iki dünya | 26-27 | +7,3 ve +6,0 | +4,0 ve +3,3 | +6,3 ve +6,0 | **+2,4 [−1,4, +5,6] ve +3,8 [+1,5, +6,2]** |
| Kutup payı 0,25, beş yıl | 137 | +7,2 [+6,2, +8,3] | +4,8 [+3,9, +5,7] | +7,5 [+6,3, +8,6] | **+4,9 [+4,0, +5,9]** |

RMSE azalması, yüzde. "Beş yıl" ana analizin boyutu.

B3'e karşı %2 dolayında bir kazanç hiçbir şey söylemiyor; ana analiz boyutunda aralığı bile sıfırın üstünde. B3c'ye karşı aynı dünyalar +%0,4'te kalıyor, eklenen sinyal +%4,9 veriyor: %3 eşiği ikisinin ortasına düşüyor. Otuz kümeyle ise H1b çoğu zaman karar veremez.

**Neden.** Kutup yoğunluğu, atmosferin sürücülere verdiği yanıtın ölçülmüş hali. B3 bu yanıtı kusurlu modelliyor (eğrilik, yerel zaman, gecikme, o günkü düzey); aynı yanıtın başka bir enlemde ölçülmüş olması tabanı onarıyor. Bunun için kutuptan ekvatora bir şey taşınması gerekmiyor.

- Yanıt tabanın varsaydığı gibi düz olunca kazanç sıfır; enlemlerin ortak kayması kalkınca yarıya iniyor.
- Eğriliği elle eklemek yetmiyor (B3n), aynı geçişlerin orta enlemini eklemek yetiyor (B3m). İkisini birden taşıyan B3c en güvenlisi.
- Gradient boosting kurtarmıyor: ağaçlar eğitim aralığının dışındaki fırtınada takılıyor ve kutup bloğuna daha da çok kazanç yazıyor (düz yanıtta +%8,9).
- Fırtına sayısını artırmak sahte kazancı küçültmüyor, kesinleştiriyor (beş yıllık satırlar).
- Permütasyon da kurtarmıyor: beş yıllık iki dünyada Mc / B3c'nin p'si 0,005, kazanç +%0,4 iken. Kutbun sürücülerle bağını koruyan koşullu permütasyon da aynısını veriyor (`21`).
- Eğrilik, doyma varsayımından gelmiyor: Liu ve ark. (2010) yoğunluğun kendisini birleşme alanıyla doğrusal buldu, doymasız (B yasası). Hedefimiz logaritma olduğu için yine eğri.

Bu yüzden:

1. Merdivene **B3c** eklendi: B3 + alçak ve orta enlemin, kutup bloğunun altı saatindeki bütün geçişleri + dört sürücünün eğrilebilen terimleri (3 ve 6 saatlik Em hafızası, son üç saatin ap30'u, son Dst; 16 sütun, sabitleri önceden belli). **Mc** = B3c + kutup. 30 Aralık akşamına kadar kontrol alçak enlemin üç saatini, orta enlemin de yarısını biliyordu (`19`).
2. `17`'de H1b artık Mc'nin B3c'yi geçmesini istiyor.
3. Gerçek veride ucuz bir denetim daha var: `latency.csv` içinde "polar passes only" satırının 24 saatlik ucu. Bir gün önceki kutup geçişi hâlâ kazandırıyorsa, o pay fırtınanın zamanlamasından gelmiyor. Keşifte bu uç sıfır (−0,3).

Terim sayısı bilerek az. Bütün sürücülerden 86 terim üretilince zayıf fırtınalı bir dünyada kontrolün hatası 12,7'den 13,5'e çıkıyor ve kutup bloğu +%8,5 [−0,0, +19,2] kazandırıyor görünüyor; 16 terimle hata 12,4, kazanç +%1,3 [−0,7, +3,0] (`kanit/terim_sayisi_2026-12-28.py`).

**1. soruda iki hesap neden aynı sayıyı vermiyor: +%9,3 ve +%10,7** (`kanit/iki_hesabin_farki_2026-12-31.py`). Aradaki 1,3 puanın 0,8'i tek bir öngörü anından: 29 Ekim 2003, 21.44. Güneş rüzgarı orada havuz kuralının tam sınırında. Proje, öngörünün yapıldığı dakikayı da sayıyor ve son 360 dakikanın 180'ini dolu buluyor; ikinci hesap saymıyor ve 179 buluyor. Biri o anı alıyor, öteki atıyor. Taban model o anda yoğunluğu yaklaşık üç kat fazla öngörüyor, tam kontrol öngörmüyor. O anın beş öngörüsü sayılmazsa proje +%9,9 veriyor. Kalan yarım puan, başa baş iki ceza arasındaki seçimden (0,2) ve Ekim 2003'te büyüyen küçük girdi farklarından. Kod hatası değil, ama 1. sorunun sayısı tek bir ana bu kadar bağlı. 2. sorununki değil: hiçbir an onu 0,1 puandan çok oynatmıyor. Her koşunun raporu artık en etkili anı adıyla yazıyor (`instants.csv`).

## Nasıl koşulur

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py durum                 # ne var, ne eksik
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py hepsi --pilot results/pilot_20261006
```

`hepsi` etiket istemeyen bütün adımları sırayla yapar: hazırlık, havuz, keşif, ikincil analizler, şekiller, tablolar, zip. Yarıda kesilirse aynı komut kaldığı yerden sürer. Ana koşudan (`kos`) sonra aynı parçalar onun klasörüyle çalışır: `genislet results/ana_<tarih>`, `sekiller …`, `paket …`.

**Kapsam kilidi.** `genislet` yalnız bitmiş bir koşu klasörünü alır; o koşunun görmediği fırtınaya ulaşamaz. Pilotun görmediği kümelere giden tek yol etiketli `kos`.

## Parçalar

Her biri `<koşu>/genis/` altına tablo yazar; hepsi `rapor.md` içinde toplanır. En üstte beş araştırma sorusunun yanıtı ve o yanıtların yazdırdığı cümle durur (`sorular.csv`, `19`), altında bütün hipotezler, tutmayanlar dahil (`hipotezler.csv`). Her karşılaştırmada fırtına (`n_storms`) ve öngörü (`rows`) sayısı yazar.

| Parça | Soru | Bakılacak tablo |
| --- | --- | --- |
| `unseen` | Beş sorunun yanıtı yalnız pilotun görmediği kümelerde değişiyor mu: modeller koşunun kendi modelleri, sayılan hata yalnız o kümelerin (31 Aralık'ta eklendi; koşu `--pilot` ile yapılmışsa) | `unseen.csv` |
| `models` | Kutup bloğu daha güçlü ya da başka türden bir tabanı da geçiyor mu; yayımlanmış modeller nerede duruyor | `added.csv`, `models.csv`, `model_set.csv`, `phases_sigma.csv` |
| `conditions` | Fırtına evresi, yerel zaman, yarımküre, mevsim, şiddet, yükseklik. Yükseklik mi, güneş etkinliği mi: biri değişirken öteki sabit (31 Aralık'ta eklendi: `21`, "Kazanç iki yarıda aynı değil") | `conditions.csv`, `altitude_or_sun.csv` |
| `l1_lead` | L1 rüzgarı varmadan yarım saat ile bir saat önce ölçüyor. Bütün modeller bunu bilseydi beş soru ne derdi (31 Aralık'ta eklendi: `23`) | `l1_lead.csv` |
| `engineering` | Yayımlanmış modellerin yanında, aynı geçişlerde: yoğunluk, sürüklenme ve fırtına tepesi hatası, beş öngörü süresinde (31 Aralık'ta eklendi: `23`) | `engineering.csv` |
| `latency` | Veri 45 dk ile 1 gün geç gelirse kazançtan ne kalıyor | `latency.csv` |
| `satellites` | Kazanç termosferden mi, aletten mi: öteki uydunun kutup geçişleri | `cross_satellite.csv` (iki uydulu koşuda) |
| `travel` | Kutuptaki sapma ekvatordakiyle kaç saat arayla uyuşuyor (hız ölçümü değil) | `travel_time.csv` |
| `mechanism` | Kutup önden mi gidiyor, yoksa bütün enlemler aynı durumu mu paylaşıyor | `timing.csv`, `direction.csv`, `direction_lead.csv` |
| `latitudes` | Öngörüye sekiz geçiş daha eklenecekse hangi enlemden, ne kadar önceden (`19`). Kontrol 30-40° ve 55-63°'yi de bilseydi 2. sorudan ne kalırdı | `latitudes.csv`, `latitudes_shift.csv`, `latitudes_control.csv` |
| `level` | Kazanç, eklenen geçişlerin onardığı bir düzeyden fazlası mı: her yoğunluk son geçişe göre, yükseklik ve F10.7 yok (31 Aralık'ta eklendi, `22`) | `level.csv`, `level_timing.csv` |
| `epochs`, `example` | Ortalama fırtına ve ortanca kazançlı tek fırtına | `epoch_curves.csv` |
| `orbit` | 4,5 saat sonra iz boyunca kaç metre; yayımlanmış modeller de içinde | `orbit.csv` |
| `intervals` | Yeni bir fırtına için %50, 80, 90 aralığı: kapsama ve genişlik | `intervals.csv` |
| `choices` | Başka savunulabilir seçimlerle sonuç değişir miydi (bu fırtınalarda hiçbir şeyi değiştirmeyen seçenek sayılmaz) | `choices_summary.csv` |
| `nulls` | Sıfır dünyası başka türlü kurulsa p değişir miydi: beş yol, biri kutbun sürücülerle bağını koruyor | `nulls.csv` |
| `injection` | Bilinen boyda bir kutup sinyali eklenince analiz ne kadarını buluyor | `injection.csv` |
| `power` | Gerçek kazanç %x ise karar kuralı kaç koşuda "desteklendi" der | `power.csv` |

### Kutup bloğunun sınandığı tabanlar

| Taban → kutuplu | Tabana eklenen | Ne sorar |
| --- | --- | --- |
| B3 → M | (kayıtlı ana karşılaştırma) | H1 |
| **B3c → Mc** | Aynı altı saatin alçak ve orta enlem geçişleri + eğrilebilen sürücü terimleri | **Kutba özgü mü (H1b)** |
| B3m → Mm | Yalnız kutba giderken geçilen sekiz orta enlem parçası | Fazladan taze yoğunluk mu |
| B3n → Mn | Yalnız eğrilebilen terimler | Tepkinin eğriliği mi |
| B3a → Ma | AE, AL, PC | Kutup indeksleri yetiyor mu |
| B3h → Mh | W05 ısıtması ve ΔT | Modellenmiş kutup ısınması yetiyor mu |
| B3e → Me | NRLMSIS 2.1, JB2008, Liu tahminleri | Yayımlanmış model yetiyor mu |
| B3g → Mg | B3c + AE, AL, PC + W05 ısıtması ve ΔT | Kutba giren enerjinin eldeki bütün ölçüleri yetiyor mu |
| B3x → Mx | Yukarıdakilerin hepsi | En güçlü taban |
| B2 → B2p | Sürücüler çıkarılır | L1 kesilirse kutup ne kadar kurtarır |
| Ağaçlar | Aynı öznitelikler, gradient boosting | Model sınıfına bağlı mı |

Bütün satırlar aynı katlarla ve fırtınalar eşit ağırlıkla puanlanır; p değerleri Holm ile düzeltilir, yanlarında fırtına düzeyinde Diebold-Mariano ve Clark-West sınaması durur. Clark-West'e dayanarak bir şey söyleme: "büyük model fazladan herhangi bir şey biliyor mu" diye sorar ve kutup payı 0 olan dünyada da "evet" der.

### Yayımlanmış modeller

| Model | Kaynak | Not |
| --- | --- | --- |
| NRLMSIS 2.1, fırtına kipi | `pymsis` | t0'da bilinen son tam ap aralığıyla |
| JB2008 | `physics/jb2008.py` | pyatmos'un çevirisinin numpy'ye aktarımı; 4 000 noktada göreli fark 1e-13'ün altında |
| Liu ve ark. 2010 | ρ = 0,5·Em + ρ_ortam, Em 3 saat hafızalı ve gecikmeli | Yalnız alçak enlem |
| DTM2020 | kullanıcının kurduğu `swami` | İsteğe bağlı, `hazirla --dtm`. Kaynağı ve lisansı okundu (sürüm `a488a7c`), çalıştırılmadı: kullanmak lisansı kabul etmek demek (`23`, madde 7). Yoğunluğu g/cm³ veriyor, uyarlayıcının varsaydığı gibi. Paket her nokta için ayrı bir program başlatıyor; kabul edilirse noktaları toplu veren küçük bir sürücü yazılacak |

Her biri üç biçimde: olduğu gibi; aynı sektörün son geçişine göre ayarlanmış; hedef anının **ölçülmüş** indeksleriyle (öngörü değil, üst sınır). Wang ve ark. 2026 ile Bruinsma ve ark. 2021'in bildirdiği değerler `configs/published_scores.toml` içinde ve tabloda yan yana; onların enlem ve uydu karışımı bizimkinden farklı, doğrudan yarıştırma.

**Lisans, sen karar vereceksin.** JB2008'in asıl Fortran koduna Space Environment Technologies değiştirme yasağı koyuyor (`02`). Depodaki dosya MIT lisanslı pyatmos'tan geliyor, ama o da aynı kodun çevirisi. Depo herkese açık ve ara sürümle birlikte kod da orada (29 Aralık): SET'e bir e-postayla sor; izin çıkmazsa `physics/jb2008.py` testi ve iddiasıyla silinir, yalnız JB2008 satırı düşer (bu durum test ediliyor). DTM2020'nin lisansını da kurmadan önce okuyup kabul etmen gerekir.

## Hesabın doğruluğu

- **İki ayrı çapraz doğrulama.** Ridge bir kez satırlarla, bir kez fırtına başına çarpım toplamlarıyla çözülüyor; ana koşu H1'i ikisiyle de hesaplar ve öngörüler 1e-6'dan fazla ayrılırsa rapora "bu koşuyu kullanma" yazar. İkincisi çok daha hızlı; yüzlerce yeniden uydurma isteyen tablolar onun sayesinde dakikalar sürüyor.
- **Permütasyon** iki yoldan: yeniden uydurma ve saklı toplamlar (47 kat hızlı, fark 4e-9'un altında).
- **Uncertis** azalmayı, aralıkları, Holm'ü ve t sınamasını kendi koduyla yeniden hesaplıyor (`scripts/capraz_denetim.py`).
- **YKN** on bir işlevin neyi, hangi durumda gösterdiğini tutuyor; kod değişince iddia düşüyor (`ykn test`).
- **Sentetik yıl** (`ana_analiz.py ikiz`): ham dosyaların kendisi üretilip gerçek komutlarla okunuyor, yanıtı önceden biliniyor. `--sinyal 0` ile kutup bilgisi sıfır.

## Sınırlar

- Sentetik dünya bizim varsayımlarımızla kuruldu. "Analiz bu tuzağı yakalıyor" der, "termosfer böyledir" demez.
- Gecikme eğrisi kesin ürünle hesaplanır; hızlı ürün ayrıca daha gürültülüdür, yani gerçek kayıp daha büyük olur.
- `orbit` yalnız alçak enlemdeki 1-4,5 saatlik öngörünün hatasını sayar; toplam iz boyu hatası daha büyüktür.
- JB2008 için bilinen ΔTc son tam saatin değeridir; bir kurum burada kendi Dst öngörüsünü kullanırdı.
- **Öngörünün kendi dakikası.** Buradaki keşif sayılarında sürücüler, öngörünün yapıldığı dakikanın değerini de içeriyor: en çok 59 saniye sonrası. 31 Aralık'ta kural değişti, yalnız bitmiş dakikalar okunuyor (`23`, madde 2); onay bekliyor. Aynı keşif yeni kuralla: M / B3 +%9,5 [+7,2, +12,0], Mc / B3c +%1,9 [+0,8, +2,8], 3. soru +4,2 puan [+2,4, +5,6], 5. soru %65 [34, 91]; dört yanıt da aynı. M / B3'ü indiren, 29 Ekim 2003 21.44'ün artık havuzda olmaması. Tek bir an da artık 0,2 puandan çok oynatmıyor, ikinci elden hesapla fark da 0,2 puan.
- **OMNI'nin damgası.** Rüzgar, yay şokuna vardığı anla damgalı. 2001-2006'da dakikaların %6-12'sini Dünya'ya yakın bir uydu (çoğunlukla Geotail) ölçmüş, vardıktan birkaç dakika sonra. Ana havuzdaki öngörü anlarının %3,7'sinde son bir saatin içinde böyle, o anda henüz ölçülmemiş bir dakika var (ortanca 3 dakika sonra ölçülmüş). Tabanda da kutuplu modelde de aynı; düzeltilmedi.
- **Sakin başvuru 40 gün sonrasını biliyor.** NRLMSIS, F10.7'nin güne ortalanmış 81 günlük ortalamasını ister. Yalnız önceki 81 günle kurulunca yoğunluk oranları ortanca %8 kayıyor, ama bir fırtınanın bütün geçişleri birlikte; yanıtlar değişmiyor: +%10,2, +%2,2, +3,4 puan, %75 (`kanit/f107_ortalamasi_2026-12-31.py`).
- **Rüzgar mı, yoğunluk mu.** İvmeölçer, iz boyunca esen rüzgarı yoğunluktan ayıramaz: kutupta 500 m/s, %13 yoğunluk gibi görünür. Öngörünün değerini etkilemez; "kutupta yoğunluk arttı" okumasını etkiler. Büyüklüğü bir rüzgar modeliyle verilmedi.
- Koşul tabloları çok sayıda karşılaştırma içerir. Bir satır öne çıkıyorsa hipotezdir, bulgu değildir.

## Süre

2001-2015'in tamamını taklit eden sentetik dosyalarla, bir çekirdekte ölçüldü (149 küme, uyduların uçtuğu yıllar, gerçek apexpy; `kanit/tam_donem_provasi_cikti_2026-12-28.txt`):

| Adım | Süre | En çok bellek |
| --- | --- | --- |
| `hazirla` | 9 dk | 2,0 GB |
| `hepsi`, pilotun 25 kümesiyle, hazırlık dahil | 14 dk | 2,0 GB |
| `hepsi`, hiçbir şey değişmemişken ikinci kez | 11 s | 0,9 GB |
| `kos`, 144 küme, 68 bin satır | 1,5 dk | 1,3 GB |
| `genislet`, aynı koşu | 16 dk; beşer dakikası gradient boosting ve 432 seçenek bileşimi | 1,3 GB |

Gerçek yoğunluk kayıtları 30 s değil 10 s aralıklı; öyle dosyalarla `hazirla` fırtına başına 1,4 kat uzun sürdü. Başlamadan önce 3 GB boş bellek olsun; ekimdeki `MemoryError` 1,6 GB boşken çıkmıştı (`14`).

# 18 — Karşılaştırmalar ve dayanıklılık analizleri

28 Aralık 2026. Ana analizin (`17`) yanında koşulan her şey burada. Hepsi **ikincil**: karar kuralına girmez, makalede ve posterde "ikincil" ya da "keşif" diye yazılır. Buradaki sayılar, yanında "keşif" yazanlar dışında sentetik. Keşif: CHAMP, pilotun gördüğü kümelerden 24'ü, 28 Aralık.

## Önce şunu bil: M'nin B3'ü geçmesi kutup bilgisi demek değil

Sentetik yıllarda, kutuptan ekvatora **hiçbir şey taşınmıyorken** de M, B3'ten iyi çıkıyor. Dünyaların hata düzeyi pilotunkine ayarlı; doğru yanıt sıfır (betik ve çıktı: `kanit/sahte_kazanc_2026-12-28.py`, `…_cikti_2026-12-28.txt`):

| Dünya | Küme | M / B3 | Mm / B3m | Mn / B3n | **Mc / B3c** |
| --- | --- | --- | --- | --- | --- |
| Kutup payı 0, bir yıl, sekiz dünya | 26-27 | +0,8 … +2,9 | −0,9 … +1,2 | +0,4 … +1,9 | **−0,9 … +0,5** |
| Kutup payı 0, beş yıl, A yasası | 137 | +2,3 [+1,6, +2,9] | +0,6 [+0,2, +0,9] | +2,1 [+1,4, +2,8] | **+0,4 [+0,1, +0,7]** |
| Kutup payı 0, beş yıl, B yasası | 137 | +2,1 [+1,4, +2,8] | +0,4 [+0,1, +0,7] | +2,2 [+1,5, +2,8] | **+0,4 [+0,0, +0,7]** |
| Kutup payı 0,25, bir yıl, iki dünya | 26-27 | +7,3 ve +6,0 | +4,0 ve +3,3 | +6,3 ve +6,0 | **+2,4 [−1,4, +5,6] ve +3,8 [+1,5, +6,2]** |
| Kutup payı 0,25, beş yıl | 137 | +7,2 [+6,2, +8,3] | +4,8 [+3,9, +5,7] | +7,5 [+6,3, +8,6] | **+4,9 [+4,0, +5,9]** |

RMSE azalması, yüzde. "Beş yıl" ana analizin boyutu.

B3'e karşı %2 dolayında bir kazanç hiçbir şey söylemiyor; ana analiz boyutunda aralığı bile sıfırın üstünde. B3c'ye karşı aynı dünyalar +%0,4'te kalıyor, gerçek sinyal +%4,9 veriyor: %3 eşiği ikisinin ortasına düşüyor. Otuz kümeyle ise H1b çoğu zaman karar veremez.

**Neden.** Kutup yoğunluğu, atmosferin sürücülere verdiği yanıtın ölçülmüş hali. B3 bu yanıtı kusurlu modelliyor (eğrilik, yerel zaman, gecikme, o günkü düzey); aynı yanıtın başka bir enlemde ölçülmüş olması tabanı onarıyor. Bunun için kutuptan ekvatora bir şey taşınması gerekmiyor.

- Yanıt tabanın varsaydığı gibi düz olunca kazanç sıfır; enlemlerin ortak kayması kalkınca yarıya iniyor.
- Eğriliği elle eklemek yetmiyor (B3n), aynı geçişlerin orta enlemini eklemek yetiyor (B3m). İkisini birden taşıyan B3c en güvenlisi.
- Gradient boosting kurtarmıyor: ağaçlar eğitim aralığının dışındaki fırtınada takılıyor ve kutup bloğuna daha da çok kazanç yazıyor (düz yanıtta +%8,9).
- Fırtına sayısını artırmak sahte kazancı küçültmüyor, kesinleştiriyor (beş yıllık satırlar).
- Eğrilik, doyma varsayımından gelmiyor: Liu ve ark. (2010) yoğunluğun kendisini birleşme alanıyla doğrusal buldu, doymasız (B yasası). Hedefimiz logaritma olduğu için yine eğri.

Bu yüzden:

1. Merdivene **B3c** eklendi: B3 + M'nin sekiz kutup geçişinin hemen önündeki sekiz orta enlem parçası + dört sürücünün eğrilebilen terimleri (3 ve 6 saatlik Em hafızası, son üç saatin ap30'u, son Dst; 16 sütun, sabitleri önceden belli). **Mc** = B3c + kutup. Kontrol, M'nin kutup olmayan her üstünlüğünü alıyor.
2. `17`'de H1b artık Mc'nin B3c'yi geçmesini istiyor.
3. **Keşifte** M, B3'ü +%9,3 [+7,0, +11,6] geçiyor; Mc, B3c'yi +%2,9 [+1,2, +4,4]. İkincisi sıfır dünyalarının hepsinden büyük ama %3 eşiğinin hemen altında: kurala göre karar verilemedi. Kazancın üçte ikisi kutba özgü değil, üçte biri bu kontrole dayanıyor.
4. Gerçek veride ucuz bir denetim daha var: `latency.csv` içinde "polar passes only" satırının 24 saatlik ucu. Bir gün önceki kutup geçişi hâlâ kazandırıyorsa, o pay fırtınanın zamanlamasından gelmiyor.

Terim sayısı bilerek az. Bütün sürücülerden 86 terim üretilince zayıf fırtınalı bir dünyada kontrolün hatası 12,7'den 13,5'e çıkıyor ve kutup bloğu +%8,5 [−0,0, +19,2] kazandırıyor görünüyor; 16 terimle hata 12,4, kazanç +%1,3 [−0,7, +3,0] (`kanit/terim_sayisi_2026-12-28.py`).

## Nasıl koşulur

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py durum                 # ne var, ne eksik
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py hepsi --pilot results/pilot_20261006
```

`hepsi` etiket istemeyen bütün adımları sırayla yapar: hazırlık, havuz, keşif, ikincil analizler, şekiller, tablolar, zip. Yarıda kesilirse aynı komut kaldığı yerden sürer. Ana koşudan (`kos`) sonra aynı parçalar onun klasörüyle çalışır: `genislet results/ana_<tarih>`, `sekiller …`, `paket …`.

**Kapsam kilidi.** `genislet` yalnız bitmiş bir koşu klasörünü alır; o koşunun görmediği fırtınaya ulaşamaz. Pilotun görmediği kümelere giden tek yol etiketli `kos`.

## Parçalar

Her biri `<koşu>/genis/` altına tablo yazar; hepsi `rapor.md` içinde toplanır.

| Parça | Soru | Bakılacak tablo |
| --- | --- | --- |
| `models` | Kutup bloğu daha güçlü ya da başka türden bir tabanı da geçiyor mu; yayımlanmış modeller nerede duruyor | `added.csv`, `models.csv`, `model_set.csv`, `phases_sigma.csv` |
| `conditions` | Fırtına evresi, yerel zaman, yarımküre, mevsim, şiddet | `conditions.csv` |
| `latency` | Veri 45 dk ile 1 gün geç gelirse kazançtan ne kalıyor | `latency.csv` |
| `satellites` | Kazanç termosferden mi, aletten mi: öteki uydunun kutup geçişleri | `cross_satellite.csv` (iki uydulu koşuda) |
| `travel` | Kutuptaki sapma ekvatora kaç saatte geliyor | `travel_time.csv` |
| `epochs`, `example` | Ortalama fırtına ve ortanca kazançlı tek fırtına | `epoch_curves.csv` |
| `orbit` | 4,5 saat sonra iz boyunca kaç metre | `orbit.csv` |
| `intervals` | Yeni bir fırtına için %50, 80, 90 aralığı: kapsama ve genişlik | `intervals.csv` |
| `choices` | Başka savunulabilir seçimlerle sonuç değişir miydi (bu fırtınalarda hiçbir şeyi değiştirmeyen seçenek sayılmaz) | `choices_summary.csv` |
| `nulls` | Sıfır dünyası başka türlü kurulsa p değişir miydi: dört yol | `nulls.csv` |
| `injection` | Bilinen boyda bir kutup sinyali eklenince analiz ne kadarını buluyor | `injection.csv` |
| `power` | Gerçek kazanç %x ise karar kuralı kaç koşuda "desteklendi" der | `power.csv` |

### Kutup bloğunun sınandığı tabanlar

| Taban → kutuplu | Tabana eklenen | Ne sorar |
| --- | --- | --- |
| B3 → M | (kayıtlı ana karşılaştırma) | H1 |
| **B3c → Mc** | Aynı geçişlerin orta enlem parçaları + eğrilebilen sürücü terimleri | **Kutba özgü mü (H1b)** |
| B3m → Mm | Yalnız orta enlem parçaları | Fazladan taze yoğunluk mu |
| B3n → Mn | Yalnız eğrilebilen terimler | Tepkinin eğriliği mi |
| B3a → Ma | AE, AL, PC | Kutup indeksleri yetiyor mu |
| B3h → Mh | W05 ısıtması ve ΔT | Modellenmiş kutup ısınması yetiyor mu |
| B3e → Me | NRLMSIS 2.1, JB2008, Liu tahminleri | Yayımlanmış model yetiyor mu |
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
| DTM2020 | kullanıcının kurduğu `swami` | İsteğe bağlı, `hazirla --dtm`; gerçek paketle burada denenmedi |

Her biri üç biçimde: olduğu gibi; aynı sektörün son geçişine göre ayarlanmış; hedef anının **ölçülmüş** indeksleriyle (öngörü değil, üst sınır). Wang ve ark. 2026 ile Bruinsma ve ark. 2021'in bildirdiği değerler `configs/published_scores.toml` içinde ve tabloda yan yana; onların enlem ve uydu karışımı bizimkinden farklı, doğrudan yarıştırma.

**Lisans, sen karar vereceksin.** JB2008'in asıl Fortran koduna Space Environment Technologies değiştirme yasağı koyuyor (`02`). Depodaki dosya MIT lisanslı pyatmos'tan geliyor, ama o da aynı kodun çevirisi. Depo herkese açılmadan ya da kod makaleyle yayımlanmadan önce SET'e bir e-postayla sor; izin çıkmazsa `physics/jb2008.py` testi ve iddiasıyla silinir, yalnız JB2008 satırı düşer (bu durum test ediliyor). DTM2020'nin lisansını da kurmadan önce okuyup kabul etmen gerekir.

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

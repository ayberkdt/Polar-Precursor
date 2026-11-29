# 15 — Ön kayıt belgesi, sürüm 1 (danışmana gidecek tek sayfa)

Taslak: 6 Ekim 2026, pilot sonrası (`14`). **Sürüm 1: 30 Kasım 2026, Ayberk tarafından onaylandı** (18 maddenin dördü seçenekler arasından seçildi, kalanlar önerildiği gibi; madde 18 taslakta yoktu, onay sırasında eklendi). Danışman onayı: bekliyor.

Kaynak: `07` "Ön kayıt belgesinde sabitlenecek kararlar", `00` "Senden karar bekleyenler", pilot kapı raporu (`kanit/pilot_v3_sektorlu_rapor_2026-10-06.md`, `kanit/pilot_v4_b3t2_rapor_2026-10-06.md`), iskelet bulgusu (`13`), havuz sayımı (`kanit/havuz_senaryolari_2026-11-30.txt`). `configs/main.toml` bu maddelerden üretilir ve her koşunun `manifest.json` içindeki `config_digest` bu belgeye bağlanır. Bu sürümden sonra hiçbir madde değişmez; değişirse yeni sürüm ve tarih.

## A. Soru ve hipotezler

**Soru.** Fırtına sırasında, 60-270 dakika öncesinden, yüksek enlem (|QD enlem| > 63°) geçiş yoğunluğu, alçak enlem (|QD enlem| < 30°) geçiş yoğunluğunun kestirimine, güneş rüzgarı/indeks sürücülerinin ve uydunun kendi alçak enlem geçmişinin ötesinde katkı veriyor mu?

| Hipotez | İfade | Yön | Pilot (keşif) |
| --- | --- | --- | --- |
| H1 (birincil) | M (B3 + kutup geçişleri), B3'ten daha düşük fırtına dışı hata verir | tek yönlü | +6,0 % [+3,3, +9,9] |
| H2 | Kazanç 105-195 dk kutularında en yüksektir | betimsel | evet; 60-105 dk'da kazanç yok |
| H3 | Kazanç fırtına şiddetiyle değişir | iki yönlü (literatür çelişkili, `06`) | aşırı/şiddetlide büyük, zayıfta sıfır |
| H4 | B3 (kendi geçmişi + sürücüler), D'den (yalnız sürücüler) 1-4 saatte belirgin iyidir | tek yönlü | +56 % |
| H1b | M'nin kazancı kutba özgüdür: M, B3t'nin iki tanımını da geçer (kural madde 15) | tek yönlü | (a) +2,9 % [+0,8, +5,8], (b) +3,6 % [+0,6, +7,3]; madde 15 kuralıyla pilot "kutba özgü değil" okunurdu |

## B. Sabitlenen kararlar

| # | Madde | Karar | Gerekçe (ölçülmüş) |
| --- | --- | --- | --- |
| 1 | Fırtına kümesi | Richardson-Cane 5.1 (30 Tem 2026 sürümü, `05`), rahatsızlık 2001-05-01 … 2015-12-31, OMNI 1 dk SYM-H ile sınıf; **birincil havuz: küme sınıfı ≥ orta (min SYM-H < −50 nT)**; zayıf sınıf ikincil | Pilotta zayıf sınıfta ortalama d_s = 0,0000 (6 küme); orta ve üstünde 0,0008-0,0050. Havuz 103 küme (D). Seçilmeyen seçenekler: güçlü ve üstü 46 küme, hepsi 174 küme |
| 2 | Birim ve ağırlık | Birim = fırtına kümesi (57 sa kuralıyla birleşmiş olaylar); fırtına başına tek d_s, **eşit ağırlık** | Pilotta havuz RMSE tek aşırı katla bozuldu (B3k), eşit ağırlıklı ölçüt sağlam kaldı (`14`) |
| 3 | Uydular | **CHAMP ve GRACE-A**; GRACE-B yok; **GRACE-A 2007-2009 birincil testin dışında**, duyarlılık analizi olarak raporlanır | `01`: güneş minimumunda GRACE-A'da radyasyon basıncı aerodinamik ivmenin ≈ %100'ü, taban belirsizlik oranın %10-50'si. Havuzu 104'ten 103'e indiriyor (D) |
| 4 | Öngörü süresi havuzu | 60-270 dk; kutular 60-105, 105-150, 150-195, 195-240, 240-270 | `04`; pilotta kutu başına 30 fırtına doldu |
| 5 | Sürücü katmanı A | Gerçek zamanlı erişilebilir: OMNI 1 dk L1 (hız, n, By, Bz; Em, Newell, gecikme pencereleri, hafıza integralleri), **SYM-H yok**, ap30 + saatlik Dst (aralık sonu nedenselliği), şok bayrağı, geometri | `02`: gerçek zamanlı SYM-H yok; pilot bu katmanla koştu |
| 6 | Referans yoğunluk | NRLMSIS 2.1, gözlenen F10.7 (önceki gün) ve 81 günlük ortalama, **F10.7 radyo patlaması taraması açık** (oran 1,5 × 7 günlük komşu ortancası), Ap = 4 tüm yuvalarda, iz üstünde 60 s düğümle içdeğerleme | `03` (Ap = 4 ≡ anahtar kapalı, pymsis ile doğrulandı); adım hatası 0,0015 (`13`); 2001-2015'te 12 patlama günü, NRLMSIS bunlarda NaN veriyordu (`14`) |
| 7 | Birincil ölçüt ve test | d_s = MSE_B3,s − MSE_M,s; göreli RMSE azalması; küme bootstrap %95, 10 000, tohum 20270207; bootstrap'in iç içe model cezasıyla M aleyhine muhafazakâr olduğu bilinir (`13` iskelet: sıfır durumunda −0,5 %) | İskelet testi PASS (yanlış pozitif %0, geri bulma %100) |
| 8 | Doğrulayıcı test | Kutup bloğunu sınıf × öngörü kutusu içinde fırtınalar arasında karıştır; 1000 permütasyon, tohum 20270207; M aynı katlar ve aynı cezayla yeniden uydurulur (ceza yeniden ayarlanmaz: belgelenmiş sadeleştirme) | Sentetik kanıt: sıfırda p = 0,14-0,56, katkıda p = 0,005 (`13`) |
| 9 | En küçük anlamlı etki | **Göreli RMSE azalması ≥ %3** (ana plan kapı eşiğiyle aynı) | Pilot SD(d_s) = 0,00192; pilot etkisi 0,68 SD; 103 küme 2,8/√103 = 0,28 SD saptar |
| 10 | Model sınıfı | Ridge birincil; ceza iç döngüde (5 kat, gruplu) ızgaradan {0,01 … 1000}; ölçekleme ve doldurma kat içinde; **gradient boosting ikincil** (aynı girdiler, aynı katlar) | Pilot: doğrusal kahin aşırı fırtınada ekstrapole etti (`14`) |
| 11 | Hipotez yönleri | H1 tek yönlü; H2 betimsel; H3 iki yönlü; H4 tek yönlü; H1b tek yönlü | `07` + pilot |
| 12 | Çapraz doğrulama | Dış 10 kat, gruplar epok sırasına göre dönüşümlü; iç 5 kat; tampon 57 sa (küme kuralı); fırtına dışı tahminler; aynı kümenin iki uydusu aynı katta | `07`; pilotta tampon ihlali yok |
| 13 | Çoklu test | Birincil test tek (havuz). Öngörü kutusu başına 5 test ikincil, Holm; ayrıştırmalar (evre, sınıf, yerel zaman, mevsim, yarımküre, uydu) keşif etiketli | `00` "Çoklu test" |
| 14 | Sürücüsüz örnekler (L1 boşluğu) | **Birincil test yalnız L1 sürücü kapsamı olan örneklerde.** Sürücüsüz örnekler (doldurma + `solar_wind_available` bayrağıyla) ayrı ikincil analiz. Sürücüsüz örnek oranı ve bu kuralla düşen küme sayısı ana analizden önce ölçülür ve raporlanır | Pilotta satırların %22'sinde L1 eksikti ve doldurularak modele girdi; en büyük iki fırtınanın ana evresi sürücüsüz (`02`). Doldurulan satırda kutup kazancı "sürücü eksikliğini telafi" olarak okunabilir |
| 15 | B3t tanımı ve H1b kuralı | İki tanım da raporlanır: (a) t0'dan önceki son orta enlem parçası (M'den birkaç dk bayat), (b) kutup geçişinden sonraki, hedeften önceki orta enlem parçası (M'den taze). **H1b kabul: M, her iki tanımı da nokta tahmininde ≥ %3 geçer ve her iki karşılaştırmada bootstrap %95 alt sınırı > 0** | `04` satır 105; pilot: (a) +2,9 % [+0,8, +5,8], (b) +3,6 % [+0,6, +7,3] (`14` koşu 4). Alt sınır şartı H1 ile aynı ölçüyü kullanmak için eklendi |
| 16 | Epok | Rahatsızlık zamanı Richardson-Cane; ana evre başlangıcı kural 2 (`05`); duyarlılık ±30 dk ikincil | `05` |
| 17 | Pilot fırtınaları | Ana havuzda kalır; pilot sonucu keşif etiketli; ön kayıt sonrası aynı 2001-2005 verisi yeniden koşulur ve o koşu doğrulayıcıdır | `07` |
| 18 | İki uydulu kümeler (yeni) | **Uyduya ayrı model**: her uydu için merdivenin her modeli ayrı uydurulur, katlar küme düzeyinde ortak. Uydu × küme d_s'i uydu içinde hesaplanır; **küme d_s = o kümenin uydu d_s'lerinin eşit ağırlıklı ortalaması**; kümeler eşit ağırlıklı (madde 2). Permütasyon kutup bloğunu uydu içinde karıştırır | Havuzdaki 103 kümenin 40'ı iki uydulu. CHAMP-GRACE irtifa farkı 2003'te 85 km, 2009'da 150 km (`01`): tek modelde iki uydu aynı katsayıyı paylaşamaz. Seçilmeyen seçenekler: tek havuz + uydu göstergesi; CHAMP birincil, GRACE-A tekrar |

## C. Önceden yazılan kapı/karar kuralı (ana analiz)

- H1 kabul: birincil bootstrap alt sınırı > 0 **ve** permütasyon p < 0,05 **ve** nokta tahmini ≥ %3.
- H1 kabul ve H1b kabul (madde 15): sonuç "kutup geçişleri, taze orta enlem ölçümünün ötesinde kutba özgü bilgi taşır" olarak yazılır.
- H1 kabul ama H1b ret: sonuç "taze ölçüm değeri; kutba özgü kısım %3'ün altında ya da belirsiz" olarak yazılır. Tez başlığı buna göre yeniden kurulur.
- H1 ret: H4 ve zamanlama (H2) ana katkı olur.

## D. Veri ve kapsam (sabit)

CHAMP 2001-05 … 2010-09 ve GRACE-A 2002 … 2015 fırtına pencereleri (ESA/TU Delft V2, `01`); OMNI HRO 1 dk 2001-2015; GFZ günlük + Hp30 (F10.7 patlama taraması açık, `02`); Kyoto Dst saatlik.

**Uydu × küme kapsam eşiği: %70** (bulunan gün / gereken gün); altındaki çift düşer, küme diğer uyduda kalabilir.

**Havuz sayımı** (`scripts/havuz_senaryolari.py`, çıktı `kanit/havuz_senaryolari_2026-11-30.txt`; kaynak `results/kapsam_20261006/` sürücüsüz tasarım). Katalogda 2001-2015'te 117 küme ≥ orta; en az bir uyduda örnekli 108 (iki uyduda 43). Kurallar sırayla uygulanınca:

| Kural | Küme | İki uydulu | Satır |
| --- | --- | --- | --- |
| örnekli, ≥ orta | 108 | 43 | 95 206 |
| + rahatsızlık ≥ 2001-05-01 (madde 1) | 104 | 43 | 89 636 |
| + GRACE-A 2007-2009 dışarıda (madde 3) | 104 | 41 | 89 017 |
| + kapsam ≥ %70 (D) | **103** | **40** | **88 690** |

Eşik %50 ile %90 arasında havuz 103 kümede kalıyor; eşik seçimi sonucu belirlemiyor. Blok başına 48 / 10 / 45; sınıf başına orta 57, güçlü 27, şiddetli 14, aşırı 5. Madde 14 (yalnız sürücülü örnekler) bu sayıyı daha da düşürebilir; ana analizden önce ölçülür.

**Düzeltme (30 Kas 2026):** 6 Ekim taslağında bu bölüm 119 / 110 / 44 diyordu. Bu sayılar kayıtlı kapsam dosyalarından yeniden üretilemedi; çıktısı kaydedilmemiş bir sayımdan geliyorlardı. Kayıtlı dosyalardan üç ayrı yoldan sayım 117 / 108 / 43 veriyor; tablo bu sayımla yazıldı.

## E. Analiz hattı (sabit, kod sürümüyle)

`scripts/pilot_kos.py` yapısı: `build_storm_catalog` → küme → `build_dataset` (DESIGN_VERSION 3) → `run_experiment` → `gate_report`. Her koşu `manifest.json` ile commit ve veri SHA-256'larını kaydeder. Madde 3, 14, 15, 18 ve D'nin kodu yazılıp testlendikten sonra kod etiketlenir (`git tag on-kayit-v1`); ana analiz bu etiketten koşar.

## Açık

- [x] 18 kararın her biri (30 Kas 2026, Ayberk).
- [x] Uydu kapsam eşiği (D): %70.
- [ ] Danışman onayı.
- [ ] Madde 3, 14, 15, 18 ve D'nin kodu; sonra `on-kayit-v1` etiketi.
- [ ] Oliveira/Zesta e-postası (karar 3, `05`): listeyi istemek (kıyas için), analizi değiştirmez.

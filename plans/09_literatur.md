# 09 — Literatür konumu ve okuma planı

Hazırlanma: 5 Ekim 2026. Ana plan: `../00_ana_plan.md`, "Literatür konumu".

**Erişim durumu.** Wiley (AGU dergileri) ve ScienceDirect bu oturumda otomatik erişimi reddetti (403 / bot denetimi). Aşağıda `[ÖZET]` işaretli her şey OpenAlex/Crossref üzerinden okunan özettir; tam metin okunmadı. `[OKUNDU]` tam metin açıldı.

## Yenilik iddiasının bugünkü durumu

Yüksek enlemde ölçülmüş yoğunluğu, sürücüler ve alçak enlemin kendi geçmişi verilmişken, alçak enlem yoğunluğunun gecikmeli tahmin girdisi olarak sınayan bir çalışma **bulunamadı**. Dayanak: dört web araması, üç OpenAlex araması, Weimer 2023'e atıf yapanların tam listesi; hepsi özet düzeyinde. AGU/AMOS bildiri özetleri kötü dizinleniyor. Bu, yokluğun kanıtı değil.

**Ana plandaki bir iddia zayıfladı.** Ana plan "okunan ML modellerinin hiçbiri uydunun kendi yakın geçmiş yoğunluğunu girdi olarak kullanmıyor" diyor. 2026'da bunu yapan en az bir çalışma var:

- **Zhang ve ark. 2026**, Space Weather, doi 10.1029/2026SW005105 `[ÖZET]`: iTransformer, "forecasts thermospheric density over the next 24 hr using observations from the preceding 24 hr"; CHAMP, GRACE-A, GRACE-C, GOCE, TM02; MSISE-00'a göre artık.

Bu, H4'ün ("kendi geçmişini kullanan B3, yalnız sürücü modelinden belirgin iyi") yenilik değerini düşürür; H4 artık "ilk kez gösterildi" diye değil, "1-4 saatte, fırtına gruplu doğrulamayla, ne kadar" diye yazılmalı. Tam metni okumadan H4'ü tezin yedek ayağı sayma.

## Güncelleme: ikinci okuma turu (5 Eki 2026, sonradan)

Wiley, ScienceDirect, ESSOAr ve GFZpublic yine 403 verdi. Başka yollardan dört kaynak tam okundu; Zhang 2026'nın makalesi yerine yazarların açık eğitim betiği okundu.

**AETHER-P3** ([arXiv 2608.00352](https://arxiv.org/pdf/2608.00352)) `[OKUNDU, tam]`

- **Ölçülmüş yoğunluk girdi değil**, yalnız eğitim hedefi. Girdiler (Denk. 3-8): gelecekteki konumlar; geçmiş penceresinde JB2008 ve NRLMSISE-00 yoğunlukları; F10.7, F10.7A, F30; Dst, Ap30; Bz, v, proton yoğunluğu, AE.
- 10 dakikalık çözünürlük, 3 saat girdi, 6 saat ufuk. CHAMP, GRACE-A, GOCE, Swarm-C ile eğitim.
- Bölme: test aralığıyla örtüşen pencereler çıkarılmış; rastgele değil. Fırtına testi tek olay (10-13 May 2024).
- Fırtına başarımı (Tablo 4-5): aşırı olayda R 0,89-0,90, göreli hata 0,23-0,35; ana evrede R 0,77-0,80.
- Ufuk başına sayı yalnız sakin testlerde. Enlem ayrımlı analiz, kalıcılık tabanı, sürücü ablasyonu yok.
- Bizim için: D basamağının (yalnız sürücü) en yakın yayınlanmış karşılığı. Ana plandaki "kendi geçmişini kullanmıyor" tespiti bu model için doğru.

**Zhang ve ark. 2026** (makale `[ÖZET]`; kod [Zenodo 22022981](https://zenodo.org/records/22022981), `train_pure_itrans.py` `[OKUNDU]`)

- **Kendi ölçülmüş yoğunluk geçmişi girdi**: `ln(gözlem) − ln(MSISE)` artığı, 24 saatlik pencere, 60 s aralık.
- Yardımcı girdiler: F10.7, F10.7A, ap; gün ve yerel saat; irtifa, enlem, boylam. **Güneş rüzgarı yok.**
- Yardımcı girdiler geçmişi **ve tahmin penceresini** kapsıyor: gelecekteki ap ve F10.7 modele veriliyor. Bizim B3k (kahin) basamağının karşılığı; gerçek zamanlı bir tahmin değil.
- Bölme: kesintisiz parça içinde kronolojik, %85 eğitim, 12 saat boşluk; test için tüm yıl/uydu ayrılmış (2008 CHAMP, 2008 ve 2014 GRACE-A). Fırtına gruplu değil.
- Özetten: CHAMP 2008'de R² 0,9052, ortalama mutlak yüzde hata %77,66'dan %11,56'ya; **24 saatlik en büyük konum hatasında CHAMP için %24,6 azalma**.
- Fırtına örnekleri: Mart 2008 CHAMP, Mart 2015 GRACE-A (makalede Tablo 6; okunmadı).
- Kodda 1, 3, 6, 12, 24 saatlik hata hesaplanıyor, ama baştan birikimli pencere olarak; sayılar okunan dosyalarda yok.
- Enlem bandı analizi yok (enlem yalnız girdi). Sürücü-yalnız karşılaştırma tabanı özetten görünmüyor.
- Sınır: okunan betik "V4.3-Baseline"; yayınlanan model bunun bir türevi olabilir.

**H4 için sonuç.** Zhang 2026 "kendi geçmişi işe yarar"ı gösteriyor, ama (a) gelecek ap ile, (b) güneş rüzgarı olmadan, (c) kronolojik bölmeyle, (d) 24 saat ufukta, (e) sürücü-yalnız tabana karşı değil. H4'ün kalan özgün kısmı: 1-4 saatte, yalnız tahmin anına kadarki sürücülerle, fırtına gruplu doğrulamayla, sürücü-yalnız modele göre artış. Dar ama savunulabilir. Ayrıca Zhang konum hatası sonucu veriyor; yörünge bölümünde kıyas noktası.

**Oliveira ekibinin kalibrasyonu** (Zesta ve Oliveira 2019 `[OKUNDU]`): her uydu ayrı ayrı JB2008'e göre kalibre ediliyor, birbirine göre değil. Düşük etkinlik dönemleri |SYM-H| < 30 nT; gözlem/model oranına 15. dereceden polinom, uydu başına `f(t)`; analiz edilen oran `ρ / (f(t)·ρ0(t))`, `ρ0` Dst = 0 ile JB2008. Bizim fırtına başına `b_s` bunun yerel karşılığı.

**Hâlâ yalnız özet:** Wang 2022/2023 (girdi listesi ve ufuk bilinmiyor), Oliveira 2017 JGR (159 fırtına bilgisi yalnız arama özetinden), Newell 2007, Emmert 2017, Sutton 2009, Hejduk ve Snow 2018. Bruinsma ve Forbes 2009/2010 için açık kopya yok. Hepsi yayıncıda açık ya da üniversite erişimiyle açılır; normal tarayıcıdan bak.

## Önce okunacaklar (öncelik sırasıyla)

| # | Çalışma | Neden | Durum |
| --- | --- | --- | --- |
| 1 | Zhang ve ark. 2026, doi 10.1029/2026SW005105 | Kendi geçmişi girdi; H4'e en yakın. Girdi listesi, bölme biçimi, 1-4 saatteki başarım, enlem ayrımı var mı? | `[ÖZET]` |
| 2 | Wang ve Bai, AETHER-P3, [arXiv 2608.00352](https://arxiv.org/abs/2608.00352) | 3 saat girdi penceresiyle 6 saate kadar tahmin; ufuk bizimkiyle aynı. Girdi penceresinde ölçülmüş yoğunluk var mı, özetten anlaşılmıyor | `[ÖZET]` arXiv, açık |
| 3 | Wang ve ark. 2022, doi 10.1029/2021SW002950 | LSTM topluluğu; **GOCE ile eğitim, Swarm-C ile test**, taban NRLMSISE-00. Girdi listesi ve ufuk özetten çıkmıyor | `[ÖZET]` Altın açık erişim; normal tarayıcıda açılır |
| 4 | Wang ve ark. 2023, doi 10.1029/2023SW003576 | "short-time prediction ... along the satellite orbit"; CHAMP, GOCE, Swarm-C | `[ÖZET]` |
| 5 | Oliveira ve ark. 2017 JGR, doi 10.1002/2017JA024006 + ek dosyalar | 159 ve 168 farkı; fırtına listesi; ara kalibrasyon | `[ÖZET]` |
| 6 | Weimer ve ark. 2023, doi 10.1029/2022SW003410 | Gecikme haritaları; H2'nin dayanağı | [Açık PDF](https://spacewx.com/wp-content/uploads/2023/06/Space-Weather-2023-Weimer-Global-Variations-in-the-Time-Delays-Between-Polar-Ionospheric-Heating-and-the-Neutral.pdf) |
| 7 | Cheng ve ark. 2024, doi 10.1029/2024SW004010 | CHAMP yoğunluğu WAM'e asimile, Kasım 2003; "ölçüm başka yere bilgi taşır"ın fizik modeli karşılığı | `[ÖZET]` |
| 8 | Sutton, Forbes ve Knipp 2009, doi 10.1029/2008JA013667 | Alçak enlem 3-4 sa, orta-yüksek 2 sa altı | `[ÖZET]` |
| 9 | Bruinsma ve Forbes 2007 (10.1029/2007GL030243), 2009 (10.1016/j.asr.2008.10.031), 2010 (10.1016/j.jastp.2010.06.010) | Gezen atmosferik bozulma hızları | 2007 `[ÖZET]`, diğerleri açılamadı |
| 10 | Weimer ve ark. 2020, EXTEMPLAR, doi 10.1029/2019SW002355 | Poynting akısı sürücülü ekzosfer sıcaklığı modeli | `[ÖZET]` |

Ana plandaki not düzeltmesi: Wang 2022 CHAMP/GRACE değil GOCE/Swarm-C kullanıyor.

## Fizik: doğrulanmış sayılar

| Kaynak | Bulgu | Durum |
| --- | --- | --- |
| Oliveira ve ark. 2017 (bildiri, [arXiv 1710.07743](https://arxiv.org/pdf/1710.07743)) | Yüksek enlem ilk 1,5 sa; ekvator 3 sa içinde; soğuma yaklaşık 21. saatte | `[OKUNDU]` |
| Zesta ve Oliveira 2019 ([NTRS](https://ntrs.nasa.gov/api/citations/20200000388/downloads/20200000388.pdf)) | Aşırı fırtınada "reach the equator only 1.5 hr after storm onset"; en yükseğe 9,5 sa, toparlanma 22 sa | `[OKUNDU]` |
| Sutton ve ark. 2009 | "between 3 and 4 h at low latitudes while less than 2 h at midlatitudes to high latitudes"; üç fırtına, 20-29 Tem 2004; gece tarafı daha belirsiz | `[ÖZET]` |
| Bruinsma ve Forbes 2007 | Gündüz tarafı bozulmalar %20-30 genlik; kuzeyden 730 m/s, güneyden 460 m/s; tek olay, 29 May 2003 | `[ÖZET]` |
| Weimer ve ark. 2023 | 60°-30° coğrafi enlem arasında kısa-uzun gecikme arasında sert geçiş; gecikme 18-20 yerel saatte en uzun; gündüz ekvator geceden erken | `[ÖZET]` |

Hepsi sürücüden (ya da ısıtmadan) yoğunluğa gecikme ya da tasvir. Yoğunluktan yoğunluğa gecikmeli tahmin yok.

## Weimer 2023'e atıf yapanlar (tam liste, OpenAlex, 5 kayıt = 3 ayrı çalışma)

| Çalışma | Ne yapıyor | Bizimle ilişki |
| --- | --- | --- |
| Billett ve ark. 2024, doi 10.1029/2023SW003748 (+2 ön baskı) | 2022 Starlink fırtınaları; Swarm-C ve GRACE-FO yoğunluğu, AMPERE akımları; tasvir | Yüksek enlem gözleminin önemini savunuyor, ama akım gözlemi; tahmin deneyi yok |
| Bag ve ark. 2023, doi 10.1016/j.asr.2023.09.064 | NO soğuma, örnek olaylar | İlgisiz (başlıktan) |
| Cheng ve ark. 2024, doi 10.1029/2024SW004010 | CHAMP yoğunluğunun WAM'e asimilasyonu | Ruhen en yakın; enlem gecikmeli sınama yok |

Hiçbiri bir enlemdeki ölçülmüş yoğunlukla başka bir enlemi önceden tahmin etmiyor (özetlerden).

## Yakın çalışmalar tablosu (2023-2026)

| Çalışma | Yaptığı | Farkı |
| --- | --- | --- |
| Zhang 2026 (10.1029/2026SW005105) | Kendi geçmişiyle 24 sa tahmin | Enlem ayrımlı öncül sınaması ve sürücülere göre artış sınaması yok (özetten) |
| AETHER-P3 (arXiv 2608.00352; Space Weather 24(6), 10.1029/2026SW004968) | 6 saate kadar, 3 saat girdi penceresi | Özete göre girdiler uzay havası ve ampirik model tahminleri; ölçülmüş yoğunluk anılmıyor |
| Briden ve ark. ([arXiv 2310.16912](https://arxiv.org/abs/2310.16912)) | "historical atmospheric density data" ile Transformer | Model alanlarıyla eğitilmiş indirgenmiş küresel durum |
| Bös ve ark. ([arXiv 2511.06105](https://arxiv.org/abs/2511.06105)) | 3 güne kadar Transformer | Girdiler özetten belli değil |
| STORM-AI yarışması 2026 (10.22541/essoar.177170467.73030997/v1) | Yörünge ortalaması yoğunluk, 3 gün | Yerinde yoğunluk öncülü yok. Mayıs 2024 fırtınasında JB2008'e göre kazancın %6,1'e düştüğünü bildiriyor; gerekçe bölümü için alıntılanabilir |
| Forootan ve ark. 2023 (10.1038/s41598-023-47440-x) | CHAMP/GRACE/Swarm ile NRLMSISE-00 kalibrasyonu, kısa vadeli tahmin | Küresel ölçekleme |
| Acciarini ve ark. 2024, Karman (10.1029/2023SW003652) | Ampirik model girdileriyle ML | Yoğunluk geçmişi yok |

Yöntem öncülü: arXiv 2206.13992, manyetosfer-iyonosferde aktarım entropisi (açılmadı; Bz'den indekslere, yoğunluğa değil).

## Model değerlendirme ölçütleri ve gecikme (28 Ara 2026)

| Çalışma | Ne buldu | Bizim için |
| --- | --- | --- |
| Wang ve ark. 2026, Space Weather 24(4), doi 10.1029/2025SW004782 `[ÖZET + TU Delft kopyası]` | CCMC modelleri, 2001-2023 arası 151 fırtına. DTM2020 en iyi, ardından JB2008 ve DTM2013; **sürüklenme için ölçüt olarak MSIS yerine DTM2020 ve JB2008'i öneriyor** | "Neden NRLMSIS?" sorusu gelecek. Referansımız yalnız irtifa ve yerel zamanı kaldırıyor; JB2008 ayrıca yarıştırılıyor, DTM2020 isteğe bağlı (`18`). μ, σ ve evre tanımı (ap ≥ 80) buradan alındı |
| Bruinsma ve Laurens 2024, JSWSC 14, 28, doi 10.1051/swsc/2024027 `[ÖZET]` | 152 fırtına, ap ≥ 80 ile seçilmiş; fırtına öncesiyle sapma giderme | Aynı ölçü |
| Bruinsma ve ark. 2021, JSWSC 11, 12, doi 10.1051/swsc/2021002 `[ÖZET]` | 13 fırtına, dört evre | Aynı ölçünün ilk sürümü |
| Constant ve ark. 2026, doi 10.1029/2025EA004914 `[ÖZET]` | Yoğunluk ürünleri ölçümden yaklaşık 45 dk ile 2 gün sonra | `latency` parçasının ekseni |

Skorlar `configs/published_scores.toml` içinde; enlem ve uydu karışımları bizimkinden farklı.

## Mayıs 2024 fırtınası: kutuptan ekvatora gecikmeyi ölçenler (31 Ara 2026)

| Çalışma | Ne buldu | Bizim için |
| --- | --- | --- |
| Ai ve ark. 2026, Earth Planet. Phys. 10(1), 105-116, doi 10.26464/epp2026003 `[ÖZET + arama özetleri]` | Beş TianMu-1 uydusu, aynı fırtına, ayrı yerel saatler. Büyük ölçekli bozulmalar yüksek enlemde başlıyor, ekvator yakınında yaklaşık 3 saat sonra görünüyor; gecikme grafikten okunmuş | Gecikmenin büyüklüğü bizim en iyi öngörü süremizle aynı. Tek fırtına, istatistik yok, öngörü yok |
| Wei ve ark. 2026, GRL 53(12), e2026GL123318, doi 10.1029/2026GL123318 `[ÖZET]` | 14 uydu (TianMu, Swarm, GRACE-FO), ~510 km. Atmosfer dalgaları 450-1100 m/s ile iniyor, iyonosferdekilerin yarım saat kadar gerisinde | O hızla 63°'den 15°'ye 1,5-3,6 saat: 60-270 dakikalık pencerenin içinde. Kutup ölçümü öngörücü olarak sınanmamış |

Weimer ve ark. 2023'ün gecikmeleri de uyumlu: 60°'nin kutup tarafında bir saatten az, 30°'nin altında 3-5 saat; aradaki 2-4,3 saat, kutbun öne geçtiği sürelerle aynı aralık.

İkisi de `22`'deki dış sınamanın en güçlü fırtınasını inceliyor. Soru hâlâ açık: gecikme biliniyor, ama kutup geçişinin, sürücüler ve uydunun kendi geçmişi verilmişken, ne kadar öngörttüğü ölçülmemiş.

## Yinelenebilir tarama (31 Ara 2026)

"Bildiğimiz kadarıyla" diyebilmek için aynı sorgularla yeniden yapılabilen bir tarama. Kaynak OpenAlex (`api.openalex.org/works`), alan başlık ve özet (`title_and_abstract.search`). Aranan: yüksek enlemde **ölçülmüş** yoğunluğun, sürücüler ve alçak enlemin geçmişi bilinirken, alçak enlem öngörüsüne ne kattığını ölçen çalışma.

| Sorgu | Yıldan beri | Kayıt | Okunan başlık |
| --- | --- | --- | --- |
| (thermosphere OR thermospheric) AND density AND (forecast OR forecasting OR prediction OR predicting) AND (polar OR "high latitude" OR auroral) AND storm | 2000 | 74 | en ilgili 50 |
| (thermosphere OR thermospheric OR "neutral density") AND density AND (CHAMP OR GRACE OR Swarm OR accelerometer) AND (forecast OR forecasting OR predicting OR prediction) AND (neural OR "machine learning" OR "deep learning" OR transformer OR LSTM) AND (storm OR storms OR geomagnetic) | 2010 | 26 | hepsi |
| (thermosphere OR thermospheric OR "neutral density") AND density AND (precursor OR precede OR precedes OR "lead time" OR "early warning" OR "time lag" OR "time delay" OR lagged OR predictor) AND (polar OR auroral OR "high latitude" OR "high latitudes") AND (equatorial OR equator OR "low latitude" OR "low latitudes") AND (storm OR storms) | 2000 | 26 | hepsi |
| (thermosphere OR thermospheric) AND density AND (CHAMP OR GRACE OR Swarm OR accelerometer OR accelerometers) AND (assimilation OR assimilating OR assimilated OR nowcast OR nowcasting) AND (forecast OR forecasting OR forecasts) | 2000 | 35 | hepsi |
| ("traveling atmospheric disturbance" OR "traveling atmospheric disturbances" OR "travelling atmospheric disturbances") AND density AND (forecast OR forecasting OR prediction OR predicting OR predictive OR predictability OR "machine learning") | 2000 | 9 | hepsi |
| `cites:W4362705618` (Weimer 2023'e atıf) | — | 5 | hepsi |

**Sonuç: aranan çalışma çıkmadı.** Başlığı yakın duranların özeti okundu:

| Çalışma | Yaptığı | Farkı |
| --- | --- | --- |
| Thomsen, Themens ve Forootan 2026, Earth Space Sci. 13(12), doi 10.1029/2026EA005268 `[ÖZET]` (EGU26-4384'ün makalesi) | NRLMSIS 2.1'i GRACE yoğunluğuyla düzeltiyor; model her gün önceki üç günün ölçümleriyle yeniden ayarlanıyor. Mart 2015 fırtınasının ana evresinde log-RMSE %25 iniyor | Kendi ölçümünü kullanan en yakın iki işten biri (öteki Zhang 2026). Enlemler ayrılmıyor; hangi enlemin ne kattığı sorulmuyor |
| Wang ve Bai 2026, AETHER-P3, Space Weather 24(6), doi 10.1029/2026SW004968 `[ÖZET]` (arXiv 2608.00352'nin makalesi) | 6 saate kadar öngörü; girdi son üç saatin uzay havası, JB2008 ve NRLMSISE-00 tahminleri | Özete göre ölçülmüş yoğunluk girmiyor. Aşırı fırtınada noktasal öngörünün becerisi düşüyor |
| JGR 2026, doi 10.1029/2025JA034887 `[ÖZET]` | Yoğunluktan yeni bir termosfer bozulma indeksi; fırtınalarda jeomanyetik karşılığıyla uyum en çok bir saatten kısa gecikmede | Öngörü "gelecek iş" diye anılıyor |
| Gershman 2026, NASA TM, doi 10.64631/wype6021 `[ÖZET]` | Zaman ortalaması sürüklenme, güneş ve jeomanyetik enerji ölçülerinin doğrusal bileşimi; 7 güne kadar | Zaman ortalaması; enlem ayrımı yok |
| EGU21-10552 `[ÖZET]` | Swarm yoğunluğu CTIPe'ye asimile ediliyor (Mart 2015) | Özete göre etki enleme ayrılmıyor |

**Ne kadarını söyler.** Yalnız başlık ve özet, yalnız OpenAlex, yalnız İngilizce sorgular. Bir makalenin içinde yan sonuç olarak duran böyle bir sınama görünmez; AGU ve AMOS bildirileri eksik dizinli. Yazılacak cümle: *"To our knowledge, no study has measured what polar passes add to forecasts of low-latitude density once the drivers and the satellite's own passes at other latitudes are known."* "İlk kez" yazılmaz. Taramanın tarihi yöntemde verilir; makale gönderilmeden sorgular bir kez daha koşulur.

**Özgünlük nereye dayanır.** Kutbun fırtınaya önce yanıt verdiği ve bozulmanın ekvatora saatler sonra vardığı biliniyor (yukarıda, "Fizik"); buna yeni denmez. Yeni olan, bu sıranın öngörüye ne kattığının ölçülmesi: ne kadar, hangi enlemden, kaç saat önceden, alet ve kaçan enerji dışlandıktan sonra.

## Konumlama cümlesi (taslak, tam metin okumalarından sonra kesinleşir)

Fiziksel gecikme iyi belgelenmiş (ekvatora ortalama 3 saat, aşırı fırtınada 1,5 saat). Makine öğrenmesi modelleri ya ölçülmüş yoğunluğu hiç kullanmıyor ya da uydunun tüm geçmişini enlem ayırmadan kullanıyor. Açık kalan soru: yüksek enlem ölçümünün, sürücüler ve alçak enlem geçmişi bilinirken, kattığı ek tahmin değeri.

## Yinelenecek taramalar

- [ ] Mart 2027 ve makale gönderilmeden: yukarıdaki altı sorgu; ek olarak Zhang 2026, Thomsen 2026 ve AETHER-P3'e atıf yapanlar. (31 Aralık'ta yapıldı; Weimer 2023'e ekimden beri iki yeni atıf, ikisi de ilgisiz: Gershman 2026 ve Ulinfun ve ark. 2026, fizik kısıtlı sinir ağları.)
- [ ] Google Scholar'da elle: "high-latitude density" + "precursor", "lagged" + "thermospheric density" + "low latitude".
- [ ] AGU Fall Meeting 2026 özetleri (Aralık): SA oturumları.

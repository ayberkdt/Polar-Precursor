# 21 — Kuralların ve sayıların sınavları

31 Aralık 2026; "Ana koşunun kendi fırtınalarında" ve "Kazanç iki yarıda aynı değil" yeni, gerisi 30 Aralık akşamından. `19`'daki beş sorunun kuralları ne sıklıkta yanılıyor, keşifteki sayılar ne kadar oynak, ölçüler neden böyle. Bütün denemeler tam kontrolün bugünkü haliyle yinelendi; yinelenmeyen yerde öyle yazıyor.

## Kural ne zaman "evet" diyor

Kural, "2., 3. ve 5. soru birlikte evet" demek. Gerçek yoğunluğa bakmadan iki yoldan sınandı. İkisinde de fırtınalar, yörüngeler, veri boşlukları ve güneş rüzgarı gerçek; yalnız yoğunluk uydurma.

**Ana analizin boyutunda.** Her denemede 2001-2005'in 44 gerçek kümesinden 103'ü çekiliyor, ana analizin havuzundaki şiddet karışımıyla; aynı küme birden çok gelebilir, her seferinde başka bir uydurma yoğunlukla. Bütün analiz her seferinde baştan koşuluyor (`kanit/kume_ornekleme_2026-12-30.py`). "Evet" diyen denemelerin yüzdesi, 24 kümeyle → 103 kümeyle:

| Uydurma dünya | 1 | 2 | 3 | 5 | **2, 3 ve 5 birlikte** |
| --- | --- | --- | --- | --- | --- |
| Hiçbir şey taşınmıyor; L1 ölçüldüğü kadar yanılıyor | 30 → 10 | 0 → 0 | 0 → 0 | 0 → 1 | **0 → 0** |
| Aynısının en güçlüsü: kutup enerjiyi erken gösterip çabuk unutuyor | 98 → 100 | 47 → 97 | 8 → 20 | 1 → 0 | **0 → 0** |
| Kutuptaki bozulmanın 0,28'i 130-170 dk sonra alçak enlemde | 100 → 100 | 65 → 100 | 58 → 100 | 37 → 91 | **19 → 91** |
| Aynısı, 0,4'ü | 100 → 100 | 91 → 100 | 90 → 100 | 66 → 97 | **57 → 97** |

1. ve 2. soru tek başına taşınmayı göstermez: hiçbir şey taşınmazken de evet diyebiliyorlar, 2. soru en güçlü rakipte fırtına arttıkça daha sık. Üçü birlikte, hiçbir şey taşınmayan 1100 denemenin hiçbirinde evet demedi.

**Ana koşunun kendi fırtınalarında.** 31 Aralık'ta aynı sınav ana havuzun bütün gerçek dosyalarıyla yapıldı: 102 küme, iki uydunun gerçek yörüngeleri ve boşlukları, dünya başına 20 çekiliş (`scripts/kor_dunyalar.py`; `kanit/kor_dunyalar_ana_havuz_2026-12-31.csv`). Yirmi çekilişten kaçı "evet" diyor:

| Uydurma dünya | 1 | 2 | 3 | 4 | 5 | **2, 3 ve 5 birlikte** |
| --- | --- | --- | --- | --- | --- | --- |
| Hiçbir şey taşınmıyor; L1 ölçüldüğü kadar yanılıyor | 0 | 0 | 0 | 3 | 0 | **0** |
| Aynısının en güçlüsü: kutup enerjiyi erken gösterip çabuk unutuyor | 20 | 20 | 2 | 17 | 0 | **0** |
| Hiçbir şey taşınmıyor; enerjinin bir kısmını hiçbir alet görmüyor | 5 | 0 | 0 | 4 | — | **0** |
| Kutuptaki bozulmanın 0,28'i 130-170 dk sonra alçak enlemde | 20 | 19 | 19 | 15 | 20 | **18** |
| Aynısı, 0,4'ü | 20 | 20 | 20 | 16 | 20 | **20** |

Yeniden çekilmiş kümelerin söylediği tutuyor: hiçbir şey taşınmayan 60 çekilişte kural hiç "evet" demedi, keşifteki kadar küçük bir payı 20 çekilişin 18'inde buldu. 4. soru (burada 43 küme, ana koşuda 40) yalnız aleti eler: taşınma yokken de sık sık "evet" diyor.

**Yalnız pilotun görmediği fırtınalarda.** 102 kümenin 24'ünü pilot görmüştü; 3. ve 5. soru ile okuma kuralı onlara bakıldıktan sonra kuruldu. Ana koşu bu yüzden beş soruyu bir de kalan 78 kümenin hatasıyla yanıtlıyor (`unseen.csv`; modeller aynı). Aynı çekilişlerde o 78 kümeyle, 20'de kaç "evet" (`kanit/kor_dunyalar_gorulmemis_2026-12-31.csv`):

| Uydurma dünya | 1 | 2 | 3 | 4 (23 küme) | 5 | **2, 3 ve 5 birlikte** |
| --- | --- | --- | --- | --- | --- | --- |
| Hiçbir şey taşınmıyor, en güçlüsü | 20 | 18 | 1 | 13 | 0 | **0** |
| Bozulmanın 0,28'i alçak enlemde | 20 | 19 | 19 | 10 | 16 | **15** |
| 0,4'ü | 20 | 20 | 20 | 17 | 20 | **20** |

Kural yine yanlış "evet" demiyor; küçük payı biraz daha sık kaçırıyor (18 yerine 15), çünkü aralıklar beşte bir geniş. Yani ana koşuda bütün havuz "evet", 78 küme "karar verilemedi" derse bu bir çelişki değil; işareti ters çıkarsa çelişkidir.

**Keşifte "karar verilemedi" çıkması beklenen bir şey.** Keşfin payı üçüncü satırdaki dünyanınki kadar (%2 dolayında). Orada kural, var olan önceliği 24 kümeyle beş denemenin ancak birinde görüyor, 103 kümeyle onda dokuzunda.

**Elle seçilmemiş dünyalarda.** Yukarıdaki dört dünya elle kuruldu. Burada 20 ayarın her biri geniş bir aralıktan rastgele çekildi; geçişleri gerçektekilere benzeyen 389 dünya kaldı (keşfin 24 kümesi). Her birinin doğrusu bilinir: kutup, L1'in göstermediği bozulmayı alçak enlemden ne kadar önce gösteriyor (`scripts/kor_dunyalar.py --rastgele`). "Evet" diyenlerin yüzdesi:

| Kutup gerçekte | Dünya | 2 | 3 | 5 | **Üçü birlikte** |
| --- | --- | --- | --- | --- | --- |
| Ortak bir bozulma yok | 19 | 16 | 16 | 16 | **11** |
| 1 saatten az önde | 119 | 23 | 11 | 22 | **1** |
| 1-2 saat önde | 89 | 37 | 8 | 35 | **3** |
| 2-3 saat önde | 79 | 48 | 28 | 42 | **18** |
| 3 saatten çok önde | 83 | 51 | 57 | 46 | **35** |

Kuralın "evet" dediği 49 dünyanın 46'sında kutup gerçekten en az bir buçuk saat önde; kalan üçün ikisinde de zayıf bir taşınma var (şekil: `kanit/rastgele_dunyalar_2026-12-30.png`). Tersi doğru değil: 24 kümeyle var olan önceliği çoğu zaman kaçırıyor, yani "karar verilemedi" yok demek değil. Nedenini de söylemez: kutuptan taşınma da, alçak enlemin aynı görünmeyen enerjiye saatlerce geç yanıt vermesi de aynı öngörüyü verir. Cümledeki sözcük bu yüzden "önceden gösteriyor", "kutuptan geliyor" değil.

## Keşif, yanıtı bilinen dünyaların neresinde

`scripts/kor_dunyalar.py` keşfin aynı fırtınalarında ölçülmüş yoğunluğun yerine yanıtı bilinen bir yoğunluk koyuyor. Bu dünyalarda her kuşağın yanıtı ve oynaklığı gerçek geçişlere göre ayarlı; her biri 24 kez, ortalama ± saçılım (`kanit/kor_dunyalar_2026-12-30.csv`, şekil `….png`):

| | Taşınmıyor | Taşınmıyor, en güçlü rakip | Taşınmıyor, enerji görünmüyor | **Taşınıyor, 0,28** | **Taşınıyor, 0,4** | **Keşif** |
| --- | --- | --- | --- | --- | --- | --- |
| 1. Değer, % | +2,1 ± 0,7 | +4,7 ± 0,9 | +2,6 ± 1,1 | +7,5 ± 0,9 | +10,2 ± 1,0 | **+10,7** |
| 2. Özgülük, % | +0,4 ± 0,3 | +2,1 ± 0,6 | +0,6 ± 0,4 | +2,1 ± 0,6 | +3,0 ± 0,6 | **+1,9** |
| 3. Öncülük, puan | −1,0 ± 1,0 | +0,1 ± 0,8 | −0,7 ± 0,7 | +1,6 ± 1,0 | +3,2 ± 1,0 | **+4,0** |
| 5. Kalan pay, % | — | 49 ± 25 | — | 81 ± 20 | 87 ± 14 | **68** |
| 24 dünyada kaç evet: 1 / 2 / 3 / 5 / üçü birlikte | 3 / 0 / 0 / 0 / **0** | 24 / 9 / 1 / 1 / **0** | 9 / 0 / 0 / — / **0** | 24 / 15 / 13 / 9 / **5** | 24 / 24 / 23 / 14 / **14** | evet, hayır, evet, kararsız |
| 2. sorunun kazancı beş süre kutusunda, % | 0,2 · 0,4 · 0,3 · 0,5 · 0,3 | 1,9 · 2,9 · 2,4 · 2,4 · 1,6 | 0,3 · 0,7 · 0,6 · 0,8 · 0,6 | 0,7 · 2,5 · 3,3 · 3,0 · 2,0 | 1,0 · 3,7 · 5,2 · 4,2 · 2,7 | **0,3 · 1,9 · 3,2 · 3,4 · 2,9** |
| Ters yönde aynısı, % | 1,7 · 2,7 · 2,8 · 3,5 · 3,3 | 0,8 · 1,2 · 1,2 · 1,3 · 1,3 | 1,4 · 2,4 · 2,5 · 2,8 · 2,8 | 1,7 · 2,7 · 2,7 · 3,3 · 3,2 | 1,6 · 2,6 · 2,6 · 3,1 · 3,0 | **2,3 · 1,2 · 1,1 · 0,5 · 0,1** |

- **Keşif, bozulmanın alçak enleme vardığı iki dünyanın yanında.** Hiçbir şey taşınmayan 72 dünyanın hiçbiri 1. ve 3. sorunun sayısına ulaşmadı. 2. sorununkine en güçlü rakip 24'te 14 kez ulaştı: o sayı tek başına ayırmıyor.
- **Kutuptan ekvatora örüntü 0,28'lik dünyanınki.** 3. sorunun sayısı ise ondan büyük, çünkü ters yön gerçek veride süreyle sönüyor, bu dünyalarda büyüyor. Uydurma dünyalar bu yönüyle gerçeğe benzemiyor; nedeni araştırılmadı.
- **Haber en yeni geçişte, ve yolda.** Tam kontrolün üstüne yalnız son biten kutup geçişi konunca beş süre kutusunda +%0,1 · 1,7 · 3,0 · 3,5 · 3,4 kazanılıyor; daha eski geçişler hiçbirinde %1'e varmıyor. Bozulmanın 170 ve 210 dakikada indiği uydurma dünyalarda da böyle: 0,5 · 1,8 · 4,0 · 5,4 · 3,5 ve 0,4 · 1,1 · 1,8 · 4,5 · 4,2. En güçlü rakipte değil: 2,0 · 3,0 · 2,8 · 2,6 · 1,6. Ters yönde en yeni alçak enlem geçişi hiçbir sürede %0,5'i geçmiyor (`kanit/hangi_gecis_2026-12-30.py`).
- **Bir resim, sınav değil.** O iki dünyanın ayarları keşfe bakarak elle seçildi. Sınav, beş sorunun görülmemiş fırtınalardaki yanıtı.

## Her rakip açıklamayı ayrı bir soru eliyor

İki uydulu sentetik yıllarda her seferinde yalnız bir neden var; soruların kodu ve kuralları aynen (`kanit/aciklamalar_2026-12-29.py`). Bütün enlemlerin birlikte oynamasını 3., aletin saatler içinde değişen hatasını 4., L1'in kaçırdığı enerjiyi 5. soru eliyor. Beşine birden "evet" yalnız kutuptan alçak enleme gerçekten bir şey taşınan dünyalarda çıktı. On bir dünyanın tablosu sabahki kontrolle, `…_cikti_2026-12-30.txt` içinde. En önemli ikisi yeni kontrolle yinelendi (67 ve 68 küme; 1, 2 ve 4 yüzde, 3 yüzde puanı, 5 kalan pay; kalın: kural "evet" diyor):

| Dünyada var olan neden | 1. Değer | 2. Özgülük | 3. Öncülük | 4. Alet | 5. Kalan |
| --- | --- | --- | --- | --- | --- |
| **Kutup 130-170 dk önde, dörtte biri alçak enleme iniyor** | **+6,4 [+5,3, +7,4]** | **+4,7 [+3,8, +5,6]** | **+3,2 [+2,4, +3,9]** | **+2,6 [+1,6, +3,4]** | **100 [94, 105]** |
| Hiçbir şey taşınmıyor; L1 Dünya'ya varan alanı kaçırıyor, kutup ona daha çabuk yanıt veriyor | **+4,2 [+3,3, +5,1]** | **+1,9 [+1,4, +2,4]** | +0,8 [−0,2, +1,7] | **+0,9 [+0,4, +1,4]** | 28 [16, 38] |

## L1 gerçekte ne kadar yanılıyor

Aynı elektrik alanını üç ayrı ölçü görüyor: L1'deki rüzgar, kutuptaki mıknatısölçer (PC), auroradakiler (AE). Hataları birbirinden bağımsızsa, ikişer ikişer kovaryansları gerçeği bilmeden her birinin hatasını verir (üçlü eşleme, Stoffelen 1998). Bir saatlik ortalamada, 53 orta ve üstü kümede tipik hata: **L1 1,5 kat**, PC 1,3, AE 1,2 (`kanit/l1_hatasi_2026-12-29.py`; 20 dakika ve 3 saat için çıktısı yanında). L1'inki üst sınır, çünkü PC ile AE'nin paylaştığı her şey "gerçek" sayılıyor. Yayımlanmış bağımsız tahmin aynı yönde: dakikalık değerlerde en az %30 (Sivadas ve ark. 2026, *Nature* 655). Üçü birlikte alanı beşte bir kadar belirsiz bırakıyor; 5. soru bu kadarını dışlayamaz.

## Sayılar ne kadar oynak

- **Tek fırtınaya bağlı değil, ama Ekim 2003 1. sorunun üçte birini taşıyor.** Her küme sırayla çıkarılıp her şey baştan kurulunca 1. soru +7,2 (Ekim 2003 çıkınca) ile +10,8, 2. soru +1,2 ile +2,3, 3. soru +2,3 ile +4,6 arasında. 3. sorunun aralığı hiçbirinde sıfıra inmiyor; 2. sorununki yalnız birinde iniyor (`kanit/tek_firtina_2026-12-30.py`).
- **1. soruda tek bir öngörü anı da ağır.** 29 Ekim 2003, 21.44'ün beş öngörüsü sayılmazsa +10,7 yerine +9,9; ondan sonrakiler 0,2 puan oynatıyor. 2. soruda en etkili anın payı 0,1 (`18`, "1. soruda iki hesap neden aynı sayıyı vermiyor").
- **Katların dağıtımı 24 kümede fark ediyor.** Hangi fırtınanın hangi kata düştüğü 150 kez rastgele seçildi (`kanit/kat_dagitimi_2026-12-30.py`). 1. sorunun ortancası +10,0, 2. sorununki +1,8. 3. sorunun kayıtlı sayısı (+4,0) üst uçta: ortanca +3,0, dağıtımların yarısı 2,6 ile 3,4 arasında, kayıpların ortalamasıyla +2,9 [+1,3, +4,3]. Biri çok ayrı düşüyor (−12,6): Ekim 2003 ile Temmuz 2004 aynı kata düşünce. 5. soruda ortalamayla da karar verilemiyor, 67 [28, 97]. Ana analizde dağıtımın payı küçük: 103 kümede ilk iki soruda ±0,1, 3. soruda ±0,2 puan, 5. soruda ±5.
- **Enlem örüntüsü katlara da tek bir fırtınaya da bağlı değil.** 100 rastgele dağıtımın 96'sında bir buçuk saat sonrası için en iyisi 40-55°, 100'ünde 3,6 saat sonrası için kutup. Kutbun 40-55°'den fazlası 100'ünde de süreyle büyüyor, ortalama +3,2 puan [+1,6, +4,7]; tek fırtına çıkınca +2,6 ile +4,3 arasında (`kanit/enlem_kat_dagitimi_2026-12-30.py`).
- **2. sorunun sayısı seçeneklerin çoğunda da %3'ün altında.** 144 seçenek bileşiminde ortanca +%1,9; %94'ünde kazanç var, %65'inde aralık sıfırın üstünde, %18'inde kazanç ≥ %3.
- **3. sorunun işareti sağlam, büyüklüğü değil.** Beş ayrı süre bölmesinin beşinde sıfırın üstünde, +2,3 ile +4,8 arasında; tam kontrol olmadan, M / B3 ile de evet, +4,5 [+2,1, +6,6] (`kanit/buyume_saglamlik_cikti_2026-12-30.txt`). Ham dosyalardan ikinci bir elden yapılan hesap +4,2 [+2,5, +5,6] veriyor.
- **Aralıklar biraz dar.** Fırtınalar yeniden çekilince %95'lik aralık gerçeği 24 kümeyle %82-89, 103 kümeyle %92-97 içeriyor. Kararı veren alt uç, gerçeğin üstünde 1. ve 2. soruda en çok %5, 3. soruda 24 kümeyle %7, 103 kümeyle %4 kalıyor (olması gereken %2,5).

## Kazanç iki yarıda aynı değil

Kümeler zamana göre ikiye bölününce kazancın çoğu ikinci yarıdan geliyor. Bitmiş keşif koşusunun fırtına başına kayıplarından, hiçbir model yeniden uydurulmadan (`kanit/iki_yari_2026-12-31.py`):

| Soru | İlk 12 küme: Ağu 2001 - Şub 2003, 401-450 km, güneş maksimumu | Son 12: Mar 2003 - Tem 2005, 358-406 km | Fark |
| --- | --- | --- | --- |
| 1. M / B3, % | +5,8 [+3,5, +8,1] | +12,7 [+9,0, +17,6] | +6,9 [+2,2, +12,3], p = 0,007 |
| 2. Mc / B3c, % | +0,6 [−0,4, +1,6] | +2,5 [+1,2, +3,6] | +1,9 [+0,2, +3,5], p = 0,06 |
| 3. Öncülük, puan | +1,6 [−0,4, +3,8] | +5,0 [+3,1, +6,7] | +3,5 [+0,5, +6,1], p = 0,03 |

- **Enlem örüntüsü iki yarıda da aynı, ilkinde yarı boyda.** Bir buçuk saat sonrası için en iyisi ikisinde de 40-55° (+%4,6 ve +%12,4), üç buçuk saat sonrası için kutup (+%6,9 ve +%14,9). Kutbun 40-55°'den fazlası süreyle +2,0 [−0,0, +4,1] ve +4,4 [+2,5, +6,1] puan büyüyor (`kanit/enlem_iki_yari_2026-12-31.py`).
- **Tek fırtınadan değil:** Ekim 2003 çıkınca ikinci yarı +10,2 [+8,6, +11,4], +2,6 ve +5,0.
- **Fırtınaların ve yörüngenin eseri de değil.** Aynı fırtınalar, yörüngeler, boşluklar ve sürücülerle, yasası bütün fırtınalarda aynı olan 160 uydurma dünyada ikinci yarı 1 puan dolayında önde; hiçbiri gerçekteki 6,9 puana varmıyor (`kanit/iki_yari_dunyalar_2026-12-31.py`). 2. sorunun farkı (+1,9) ise dünyaların %0-8'inde şansla da çıkıyor.
- **Neden olduğu bu veriden ayrılamaz.** Yükseklik, güneş akısı ve zaman birlikte değişiyor. Fırtına başına kazanç yükseklikle ters gidiyor (Spearman −0,40), F10.7 ile daha zayıf (−0,15). 400 km'nin altında +%12,1 ve +%2,8, üstünde +%6,5 ve +%0,6. Bir ipucu var: ilk yarıda fırtınaların göreli izi de küçük (fırtına içi yayılım 0,14 ln, ikincide 0,22; B3'ün hatası 0,071 ve 0,112). Güneş maksimumunda kutbun önceden gösterecek daha az şeyi olabilir.
- **Ana koşu ayırabilir, ölçüsü hazır** (`conditions` parçası, `altitude_or_sun.csv`). Keşifte tek uydu var ve yükseklik güneş akısıyla birlikte iniyor (küme başına r = 0,71). Ana havuzda ikisi ayrı gidiyor (r = 0,18) ve iki uydunun gördüğü 40 fırtınada GRACE-A, aynı güneşin altında CHAMP'in ortalama 105 km üstünde (78-201). Tablo iki yoldan soruyor: aynı fırtınalarda iki uydunun kazancı ne kadar farklı; bütün fırtınalarda, güneş aynıyken 100 km ve yükseklik aynıyken 50 birim F10.7 kazancı ne kadar değiştiriyor. Uydular aletleri ve yerel saatleriyle de ayrıldığı için aynı eğimler bir de uydu içinde yazılıyor. Kör provada 100 km'nin etkisi 1. soruda ±1,6, 2. soruda ±1,2 puana kadar ölçülebiliyor. Keşifte aynı ölçü yükseklikle azalma gösteriyor (100 km'de 2. soru −5,7 puan [−12,4, −0,6]), ama 24 kümeyle ve tek uyduyla bu bir ipucu, yanıt değil.
- **Düzeyi görmeyen modeller aynı farkı 1. soruda buluyor, 2. soruda bulmuyor.** Her yoğunluk son geçişe göre verilince (`22`) M / B3 +5,2 [+3,3, +7,1] ve +11,8 [+9,0, +14,5]; Mc / B3c ise +2,3 [+0,5, +4,2] ve +2,8 [+1,0, +4,4], bütün kümelerde +2,7 [+1,3, +3,9] (`kanit/duzeysiz_iki_yari_2026-12-31.py`). Kutba özgü küçük pay böyle bakınca iki yarıda da var.
- Bölme ve bu ikinci bakış sonuç görüldükten sonra seçildi; hiçbir karara girmez.

## Ölçüler nasıl seçildi

- **2. sorunun kontrolü:** M, kutuptan hiçbir şey gelmediğinde de B3'ü geçiyor; B3c bunu alıyor (`18`). İlke: kontrol, eklenen blok kadar geriye bakar ve kaynak bölgenin kenarında (55°) durur.
- **3. soru, geç pencere 150-195 dk:** 150-240 denendi, 130-170 dakikalık gecikmesi olan bir dünyada öncülüğü kaçırdı.
- **3. soru, ters yönün çıkarılması:** yalnız kutuptan ekvatora büyümeye bakmak daha az gürültülü, ama hiçbir şeyin taşınmadığı en güçlü rakipte ana analiz boyutunda %87 yanlış "evet" veriyor; ters yön çıkarılınca %20.
- **5. soru, sınır üçte iki:** ilk sınır yarıydı. Hiçbir şeyin taşınmadığı en güçlü rakip onu ana analiz boyutunda denemelerin %18'inde geçiyor, üçte ikiyi hiçbirinde.
- **Koşullu permütasyon** (kutbun tabandan beklenen kısmı fırtınada kalır, beklenmeyen kısım yer değiştirir): denendi, aynı sonucu verdi, eklenmedi.
- Eski sınavların betik ve çıktıları `kanit/` altında: `mekanizma_…`, `buyume_saglamlik_…`, `kor_dunyalar_…2026-12-29`.

# 19 — Araştırma soruları

30 Aralık 2026 sürümü. Sayılar düzeltilmiş kodla; 29 Aralık'takilerden farkı `18`'de, "30 Aralık düzeltmesi".

## Ana soru

CME fırtınalarında bir uydunun kutup geçişleri, alçak enlem termosfer yoğunluğunun 60-270 dakika sonraki değerini, sürücülerin ve alçak enlemin kendi geçmişinin ötesinde ne kadar iyi öngörtür, ve bu kazanç nereden gelir?

## Beş soru

| Soru | Ölçü | "Evet" ne zaman | Keşif: CHAMP, 24 küme |
| --- | --- | --- | --- |
| **1. Değer.** Kutup geçişleri öngörü hatasını ne kadar azaltıyor? | M / B3 (H1) | Kazanç ≥ %3, aralık sıfırın üstünde, p < 0,05 | **+%10,7** [+7,5, +14,4]: evet |
| **2. Kutba özgülük.** Taban aynı geçişlerin orta enlemini ve eğrilebilen sürücüleri de bilince ne kalıyor? | Mc / B3c (H1b) | Aynı ölçüt. Aralık yalnız %1'in üstündeyse "küçük bir pay" | **+%3,5** [+2,1, +4,7]: evet, kıl payı |
| **3. Öncülük.** Kutup önden mi gidiyor, yoksa bütün enlemler aynı durumu mu paylaşıyor? | Kazancın süreyle büyümesi, 150-195 dk eksi 60-105 dk; kutuptan ekvatora eksi ekvatordan kutba (Mc / B3c, süreye ayrı model) | Aralık sıfırın üstünde | **+4,3 puan** [+1,6, +6,6]: evet |
| **4. Atmosfer mi, alet mi?** Kutbu başka bir uydu ölçünce kazanç kalıyor mu? | Öteki uydunun kutup geçişleri, Mo / B3c | Aralık sıfırın üstünde | **Bakılmadı.** GRACE-A'nın puanları ana koşuya saklanıyor |
| **5. Kaçan enerji mi?** L1'in kaçırdığı enerji kutupta erken göründüğü için mi kazanıyoruz? | AE, AL, PC ve modellenmiş kutup ısıtması da tabandayken 2. sorunun kazancından kalan pay, (Mg / B3g) ÷ (Mc / B3c) | Aralık üçte ikinin üstünde | **%87** [62, 110]: karar verilemedi |

Koşular bu tabloyu kendileri doldurur (`genis/sorular.csv`). 1 ve 2 ön kayıtlı kararlar (`17`); 3, 4 ve 5 onların anlamını belirler, kararı değiştirmez.

**Kazanç:** ln(ρ / ρ_sakin) öngörüsünün RMSE'sindeki göreli azalma, modelin görmediği fırtınalarda, fırtınalar eşit ağırlıklı. %3,5 RMSE, ortalama karesel hatada %6,8 demek; yoğunluğun %3,5 değiştiği anlamına gelmez. Kutup \|QD\| > 63°, orta 40-55°, alçak < 30°.

## Hangi yanıt hangi cümleyi yazdırır

| Yanıt | Yazılabilen cümle |
| --- | --- |
| 1 hayır | Uydunun kendi geçmişi yetiyor (H4) |
| 1 evet, 2 hayır | Kazanç fazladan taze ölçümden ve kusurlu tabandan geliyor |
| 2 evet, 3 ya da 5 hayır | Kutup geçişinde, sürücülerde ve orta enlemde olmayan bilgi var; nereden geldiği gösterilemedi |
| **2, 3 ve 5 birlikte evet** | **Kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor** |
| 4 hayır | Yukarıdakilerin hepsinin yanına: tek ivmeölçerin kayması dışlanamadı |

"Kutuptan yola çıkıyor" beşi de evet çıksa yazılmaz: bozulmayı orada neyin başlattığını hiçbiri söylemez.

## Kural ne zaman "evet" diyor

Kural, "2., 3. ve 5. soru birlikte evet" demek. Gerçek yoğunluğa bakmadan iki yoldan sınandı. İkisinde de fırtınalar, yörüngeler, veri boşlukları ve güneş rüzgarı gerçek; yalnız yoğunluk uydurma.

**Ana analizin boyutunda.** Her denemede 2001-2005'in 44 gerçek kümesinden 103'ü çekiliyor, ana analizin havuzundaki şiddet karışımıyla; aynı küme birden çok gelebilir, her seferinde başka bir uydurma yoğunlukla. Bütün analiz her seferinde baştan koşuluyor (`kanit/kume_ornekleme_2026-12-30.py`). "Evet" diyen denemelerin yüzdesi, 24 kümeyle → 103 kümeyle:

| Uydurma dünya | 1 | 2 | 3 | 5 | **2, 3 ve 5 birlikte** |
| --- | --- | --- | --- | --- | --- |
| Hiçbir şey taşınmıyor; L1 ölçüldüğü kadar yanılıyor | 32 → 10 | 0 → 0 | 0 → 0 | 1 → 2 | **0 → 0** |
| Aynısının en güçlüsü: kutup enerjiyi erken gösterip çabuk unutuyor | 98 → 100 | 48 → 98 | 12 → 21 | 4 → 0 | **0 → 0** |
| Kutuptaki bozulmanın onda dördü 130-170 dk sonra alçak enlemde | 100 → 100 | 90 → 100 | 86 → 100 | 69 → 98 | **58 → 98** |

1. ve 2. soru tek başına taşınmayı göstermez: hiçbir şey taşınmazken de evet diyebiliyorlar, 2. soru en güçlü rakipte fırtına arttıkça daha sık. Üçü birlikte, hiçbir şey taşınmayan 1400 denemenin hiçbirinde evet demedi.

**Elle seçilmemiş dünyalarda.** Yukarıdaki üç dünya elle kuruldu. Burada 20 ayarın her biri geniş bir aralıktan rastgele çekildi; 2100 dünyadan, geçişleri gerçektekilere benzeyen 478'i kaldı (keşfin 24 kümesi). Her birinin doğrusu bilinir: kutup, L1'in göstermediği bozulmayı alçak enlemden ne kadar önce gösteriyor (`scripts/kor_dunyalar.py --rastgele`). "Evet" diyenlerin yüzdesi:

| Kutup gerçekte | Dünya | 2 | 3 | 5 | **Üçü birlikte** |
| --- | --- | --- | --- | --- | --- |
| Ortak bir bozulma yok | 21 | 24 | 14 | 24 | **0** |
| 1 saatten az önde | 149 | 19 | 11 | 19 | **1** |
| 1-2 saat önde | 111 | 41 | 5 | 40 | **2** |
| 2-3 saat önde | 98 | 45 | 31 | 36 | **16** |
| 3 saatten çok önde | 99 | 52 | 54 | 48 | **38** |

Kuralın "evet" dediği 58 dünyanın 56'sında kutup gerçekten en az bir buçuk saat önde (şekil: `kanit/rastgele_dunyalar_2026-12-30.png`). Tersi doğru değil: 24 kümeyle var olan önceliği çoğu zaman kaçırıyor, yani "karar verilemedi" yok demek değil. Nedenini de söylemez: kutuptan taşınma da, alçak enlemin aynı görünmeyen enerjiye saatlerce geç yanıt vermesi de aynı öngörüyü verir. Cümledeki sözcük bu yüzden "önceden gösteriyor", "kutuptan geliyor" değil.

## Keşif, yanıtı bilinen dünyaların neresinde

`scripts/kor_dunyalar.py` keşfin aynı fırtınalarında ölçülmüş yoğunluğun yerine yanıtı bilinen bir yoğunluk koyuyor. Dört dünyada da her kuşağın yanıtı ve oynaklığı gerçek geçişlere göre ayarlı; her biri kırk kez, ortalama ± saçılım (`kanit/kor_dunyalar_2026-12-30.csv`, şekil `….png`):

| | Taşınmıyor | Taşınmıyor, en güçlü rakip | Taşınmıyor, enerji görünmüyor | **Taşınıyor** | **Keşif** |
| --- | --- | --- | --- | --- | --- |
| 1. Değer, % | +2,0 ± 0,8 | +4,5 ± 1,0 | +2,5 ± 1,0 | +10,1 ± 1,0 | **+10,7** |
| 2. Özgülük, % | +0,3 ± 0,4 | +2,0 ± 0,7 | +0,5 ± 0,4 | +3,0 ± 0,7 | **+3,5** |
| 3. Öncülük, puan | −0,9 ± 0,8 | +0,4 ± 0,9 | −0,7 ± 0,8 | +2,9 ± 0,8 | **+4,3** |
| 5. Kalan pay, % | — | 61 ± 21 | — | 90 ± 11 | **87** |
| Kırk dünyada kaç evet: 1 / 2 / 3 / 5 / üçü birlikte | 5 / 0 / 0 / 1 / **0** | 40 / 14 / 9 / 2 / **0** | 13 / 0 / 0 / — / **0** | 40 / 38 / 39 / 27 / **26** | evet, evet, evet, kararsız |
| 2. sorunun kazancı beş süre kutusunda, % | 0,1 · 0,4 · 0,3 · 0,4 · 0,3 | 1,8 · 2,9 · 2,5 · 2,4 · 1,6 | 0,2 · 0,6 · 0,5 · 0,7 · 0,5 | 1,2 · 3,7 · 5,0 · 4,1 · 2,6 | **2,1 · 3,9 · 5,2 · 5,1 · 3,9** |
| Ters yönde aynısı, % | 1,7 · 2,7 · 2,8 · 3,5 · 3,5 | 0,8 · 1,1 · 1,2 · 1,3 · 1,3 | 1,5 · 2,4 · 2,6 · 2,9 · 2,9 | 1,6 · 2,5 · 2,5 · 3,1 · 3,1 | **4,9 · 3,1 · 3,7 · 3,2 · 0,9** |

- **Keşif, bozulmanın alçak enleme vardığı dünyanın yanında.** Hiçbir şey taşınmayan 120 dünyanın hiçbiri 1. ve 3. sorunun sayısına ulaşmadı, 2. sorununkine yalnız biri ulaştı.
- **3. sorunun sayısı orada bile bu kadar büyük değil** (en çok +4,1). Kutuptan ekvatora büyüme uyuyor: +3,1, o dünyada +3,8. Fazlası ters yönden geliyor (aşağıda, "Ters yön").
- **Haber yolda: en yeni geçiş, uzağa öngörüde daha çok işe yarıyor.** Yalnız son biten kutup geçişi eklenince 60-105 dakikaya öngörü %1,4, 150-195 dakikaya öngörü %4,9 iyileşiyor. Bozulmanın 130-170 dakikada indiği dünyada %0,8 ve %5,3; en güçlü rakipte %1,8 ve %2,6 (`kanit/hangi_gecis_2026-12-30.py`).
- **Bir resim, sınav değil.** O dünyanın ayarları keşfe bakarak elle seçildi. Sınav, beş sorunun görülmemiş fırtınalardaki yanıtı.

## Her rakip açıklamayı ayrı bir soru eliyor

Her satır, yalnız adı geçen nedenin var olduğu sentetik bir dünya: iki uydu, üç yıl, 67-68 küme, soruların kodu ve kuralları aynen (`kanit/aciklamalar_2026-12-29.py`, çıktısı `…_cikti_2026-12-30.txt`). 1, 2 ve 4 yüzde, 3 yüzde puanı, 5 kalan pay. Kalın: kural "evet" diyor.

| Dünyada var olan neden | 1. Değer | 2. Özgülük | 3. Öncülük | 4. Alet | 5. Kalan |
| --- | --- | --- | --- | --- | --- |
| Kusurlu taban: yalnız sürücülere yanıt | +1,5 [+0,7, +2,3] | −0,0 [−0,3, +0,2] | +0,0 [−0,7, +0,8] | +0,0 [−0,3, +0,3] | — |
| **Kutup 130-170 dk önde, dörtte biri iniyor** | **+6,1 [+4,7, +7,4]** | **+3,9 [+2,7, +4,9]** | **+1,9 [+1,1, +2,7]** | **+2,5 [+1,7, +3,3]** | **98 [93, 103]** |
| **Kutup önde, öngörü hataları gerçek fırtınalarınki kadar** | **+6,4 [+5,3, +7,4]** | **+4,7 [+3,9, +5,6]** | **+2,7 [+1,9, +3,5]** | **+2,7 [+1,7, +3,5]** | **101 [95, 105]** |
| Bütün enlemler birlikte, sürücüler göstermiyor | +0,8 [+0,3, +1,4] | +0,1 [−0,1, +0,3] | −0,2 [−0,7, +0,3] | **+0,8 [+0,1, +1,4]** | — |
| Bütün enlemler birlikte, iki kat güçlü; kutup sakin | +1,8 [+1,1, +2,6] | +1,0 [+0,5, +1,5] | −0,8 [−1,3, −0,2] | **+1,0 [+0,3, +1,7]** | **109 [97, 130]** |
| Aletin saatler içinde değişen hatası | +1,0 [+0,4, +1,6] | +0,1 [−0,1, +0,4] | −0,2 [−0,7, +0,3] | −0,1 [−0,3, +0,1] | — |
| Alet hatası, iki kat güçlü; kutup sakin | +2,1 [+1,2, +2,9] | +1,2 [+0,6, +1,8] | −0,2 [−0,8, +0,4] | −0,2 [−0,4, −0,1] | **100 [94, 108]** |
| Kutup önde **ve** bütün enlemler birlikte | +2,9 [+1,9, +3,8] | +1,5 [+0,7, +2,3] | **+0,8 [+0,3, +1,2]** | **+0,9 [+0,3, +1,5]** | **92 [72, 102]** |
| Sürücüler eksik ölçülüyor | +2,4 [+1,5, +3,2] | +0,6 [+0,3, +1,0] | +0,1 [−0,6, +0,9] | +0,4 [−0,1, +0,8] | 22 [−26, 45] |
| Aynısı, öngörü hataları gerçek fırtınalarınki kadar | **+4,2 [+3,3, +5,1]** | **+1,9 [+1,4, +2,4]** | −0,1 [−2,6, +1,6] | **+1,0 [+0,4, +1,5]** | 24 [13, 34] |
| Aynısı, yerdeki indeksler de gürültülü | **+4,2 [+3,3, +5,1]** | **+1,9 [+1,4, +2,4]** | −0,1 [−2,6, +1,6] | **+1,0 [+0,4, +1,5]** | 50 [40, 61] |

"—": 2. soruda kazanç yok, payı da yok. Ortak durumu 3., aletin hatasını 4., kaçan enerjiyi 5. soru eliyor. Beşine birden "evet" yalnız kutuptan alçak enleme gerçekten bir şey taşınan dünyalarda çıktı. En zorlu rakip son üç satır: L1'deki uydu Dünya'ya varan alanı kaçırıyor, kutup ona daha çabuk yanıt veriyor. 5. soru bunun için var.

## L1 gerçekte ne kadar yanılıyor

Aynı elektrik alanını üç ayrı ölçü görüyor: L1'deki rüzgar, kutuptaki mıknatısölçer (PC), auroradakiler (AE). Hataları birbirinden bağımsızsa, ikişer ikişer kovaryansları gerçeği bilmeden her birinin hatasını verir (üçlü eşleme, Stoffelen 1998). Bir saatlik ortalamada, 53 orta ve üstü kümede tipik hata: **L1 1,5 kat**, PC 1,3, AE 1,2 (`kanit/l1_hatasi_2026-12-29.py`; 20 dakika ve 3 saat için çıktısı yanında). L1'inki üst sınır, çünkü PC ile AE'nin paylaştığı her şey "gerçek" sayılıyor. Yayımlanmış bağımsız tahmin aynı yönde: dakikalık değerlerde en az %30 (Sivadas ve ark. 2026, *Nature* 655). Üçü birlikte alanı beşte bir kadar belirsiz bırakıyor; 5. soru bu kadarını dışlayamaz.

## Sayılar ne kadar oynak

- **Tek fırtınaya bağlı değil, ama Ekim 2003 1. sorunun üçte birini taşıyor.** Her küme sırayla çıkarılıp her şey baştan kurulunca 1. soru +7,2 (Ekim 2003 çıkınca) ile +10,8, 2. soru +2,4 ile +3,8, 3. soru +2,2 ile +5,2 arasında. Aralıkların alt ucu hiçbirinde sıfıra inmiyor (`kanit/tek_firtina_2026-12-30.py`).
- **Katların dağıtımı 24 kümede fark ediyor, en çok 5. soruda.** Hangi fırtınanın hangi kata düştüğü 200 kez rastgele seçilince 1. soru +10,0 ± 0,3, 2. soru +3,3 ± 0,3, 3. soru +3,9 ± 0,8, 5. soru 93 ± 7. Kayıtlı dağıtımla 5. soruda karar verilemiyor [62, 110]; dağıtımların ortalamasıyla yanıt evet [73, 111]. Yani o yanıt keşifte sınırda. Ana analizde dağıtımın payı küçük: 103 kümede ilk iki soruda ±0,1, 3. soruda ±0,2 puan, 5. soruda ±2 (`kanit/kat_dagitimi_2026-12-30.py`).
- **2. soru %3 eşiğinin üstünde ama kıl payı.** 144 seçenek bileşiminde ortanca +%3,5; %94'ünde kazanç var, %72'sinde aralık sıfırın üstünde, %60'ında kazanç ≥ %3. Eksiye düşen 8 bileşimin hepsi yalnız güçlü fırtınalar ve yalnız 60-150 dakika.
- **3. sorunun işareti sağlam, büyüklüğü değil.** Beş ayrı süre bölmesinin beşinde sıfırın üstünde, +2,6 ile +5,6 arasında; tam kontrol olmadan, M / B3 ile de evet, +4,5 [+2,1, +6,6] (`kanit/buyume_saglamlik_cikti_2026-12-30.txt`). Ham dosyalardan ikinci bir elden yapılan hesap +6,0, düzeltmeden önceki kod +2,7 veriyor.
- **Aralıklar biraz dar.** Fırtınalar yeniden çekilince %95'lik aralık gerçeği 24 kümeyle %84-90, 103 kümeyle %92-97 içeriyor. Kararı veren alt uç, gerçeğin üstünde 1. ve 2. soruda en çok %5, 3. soruda 24 kümeyle %8, 103 kümeyle %4 kalıyor (olması gereken %2,5).
- **Ters yön açık kaldı.** Alçak enlem geçişleri kutup öngörüsünü 60-105 dakikada %4,9 [3,1, 6,6] iyileştiriyor; 160 uydurma dünyada ortalama 1-2, en çok 3,6. Bir yörünge ve daha eski geçişler tek başlarına neredeyse hepsini veriyor (%4,5): taze bir haber değil, saatlerce süren ortak bir düzey gibi. Kısa ve uzun süren ortak düzey, alet kayması, fırtınaya göre değişen yanıt gücü denendi, hiçbiri bunu vermedi (`kanit/hangi_gecis_2026-12-30.py`). 3. sorunun sayısına 1,2 puan ekliyor; ters yön hiç sayılmasa da büyüme +3,1 [+1,6, +4,4].

**3. ve 5. sorunun ölçüsü keşif görüldükten sonra kuruldu.** Bu yüzden keşifteki yanıtları kanıt değil, görülmemiş fırtınalarda sınanacak birer öngörü.

## Ne söylenemez

- **"Kutuptan gelen dalgayı gördük"** ya da **"yayılım hızını ölçtük."** İki bandın açıklanamayan kısımları 3 saat arayla en çok uyuşuyor, ama kutuptan hiçbir şey taşınmayan sentetik yıllarda da böyle bir tepe çıkıyor: kutup sürücülere daha çabuk yanıt veriyor.
- **"p = 0,001, demek ki kutba özgü."** Hiçbir şey taşınmayan, ana analiz boyutundaki sentetik dünyalarda da p en küçük değerini alıyor, kazanç +%0,4 iken. Ayıran, kazancın büyüklüğü ve 3. ile 5. soru.
- **"105 dakikadan önce kazanç yok."** Kayıtlı model bütün sürelere aynı katsayıyı veriyor, ilk kutudaki −%0,2 oradan geliyor. Süreye ayrı modelle ilk kutuda +%2,1 [+0,5, +3,6].

## Ölçüler nasıl seçildi

- **2. sorunun kontrolü:** M, kutuptan hiçbir şey gelmediğinde de B3'ü geçiyor; B3c bunu alıyor (`18`).
- **3. soru, geç pencere 150-195 dk:** 150-240 denendi, 130-170 dakikalık gecikmesi olan bir dünyada öncülüğü kaçırdı. Değişiklik keşifteki sayıyı küçülttü.
- **3. soru, ters yönün çıkarılması:** yalnız kutuptan ekvatora büyümeye bakmak daha az gürültülü, ama hiçbir şeyin taşınmadığı en güçlü rakipte ana analiz boyutunda %91 yanlış "evet" veriyor; ters yön çıkarılınca %21.
- **5. soru, sınır üçte iki:** ilk sınır yarıydı. Ana analiz boyutunda, hiçbir şeyin taşınmadığı en güçlü rakip o sınırı denemelerin %39'unda geçti; üçte ikiyi %1'inden azında. Bedeli: keşifteki yanıt "evet"ten "karar verilemedi"ye döndü.
- **Koşullu permütasyon** (kutbun tabandan beklenen kısmı fırtınada kalır, beklenmeyen kısım yer değiştirir): denendi, aynı sonucu verdi, eklenmedi.
- Eski sınavların betik ve çıktıları `kanit/` altında: `mekanizma_…`, `buyume_saglamlik_…`, `kor_dunyalar_…2026-12-29`.

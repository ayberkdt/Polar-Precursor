# 19 — Araştırma soruları

29 Aralık 2026. "Kutup yoğunluğu katkı veriyor mu?" tek soru gibi duruyordu, içinde beş ayrı soru vardı; bir sayı hangisine yarıyorsa ona yanıt diye okunabiliyordu. Burada her sorunun kendi ölçüsü, kendi ölçütü ve olumsuz yanıtı var. Koşular bu tabloyu kendileri doldurur: `genis/sorular.csv`.

## Ana soru

CME fırtınalarında bir uydunun kutup geçişleri, alçak enlem termosfer yoğunluğunun 60-270 dakika sonraki değerini, sürücülerin ve alçak enlemin kendi geçmişinin ötesinde ne kadar iyi öngörtür, ve bu kazanç nereden gelir?

## Beş soru

| Soru | Ölçü | Olumlu yanıtın ölçütü | Olumsuzsa ne yazılır | Keşif: CHAMP, 24 küme |
| --- | --- | --- | --- | --- |
| **1. Değer.** Kutup geçişleri öngörü hatasını ne kadar azaltıyor? | M / B3 (H1) | Kazanç ≥ %3, aralık sıfırın üstünde, p < 0,05 | Uydunun kendi geçmişi yetiyor (H4) | +%9,3 [+7,0, +11,6]. Ölçüt sağlanıyor |
| **2. Kutba özgülük.** Taban aynı geçişlerin orta enlemini ve eğrilebilen sürücüleri de bilince ne kalıyor? | Mc / B3c (H1b) | Aynı ölçüt. Aralık yalnız %1'in üstündeyse "küçük bir pay" | Kazanç fazladan taze ölçümden ve kusurlu tabandan geliyor | +%2,9 [+1,2, +4,4]. Küçük bir pay |
| **3. Öncülük.** Kutup önden mi gidiyor, yoksa bütün enlemler aynı durumu mu paylaşıyor? | Kazancın süreyle büyümesi: 150-195 dk eksi 60-105 dk; kutuptan ekvatora eksi ekvatordan kutba (Mc / B3c, süreye ayrı model) | Aralık sıfırın üstünde | Kutbun saatlerce önde gittiği gösterilemedi. Kısa bir gecikme dışlanmış olmaz | +2,7 puan [+0,8, +4,6]. Ölçüt sağlanıyor |
| **4. Atmosfer mi, alet mi?** Kutbu başka bir uydu ölçünce kazanç kalıyor mu? | Öteki uydunun kutup geçişleri: Mo / B3c | Aralık sıfırın üstünde | Tek ivmeölçerin kayması dışlanamadı | **Bakılmadı.** GRACE-A'nın puanları ana koşuya saklanıyor |
| **5. Kaçan enerji mi?** L1'in kaçırdığı enerji kutupta daha erken göründüğü için mi kazanıyoruz? | AE, AL, PC ve modellenmiş kutup ısıtması da tabandayken 2. sorunun kazancından kalan pay: (Mg / B3g) ÷ (Mc / B3c) | Aralık yarının üstünde | Kutup, sürücülerin kaçırdığı enerjiyi erken gösteriyor; kutuptan yola çıkan bir şey gösterilemedi | %96 [%74, %138]. Ölçüt sağlanıyor |

1 ve 2 ön kayıtlı kararlar (`17`). 3, 4 ve 5 onların anlamını belirler, kararı değiştirmez. Sıra önemli: 2 olumsuzsa ötekilere bakmanın anlamı yok. Hiçbiri tek başına "kutuptan bir şey geliyor" demez; bunu 2., 3. ve 5. birlikte söyler (aşağıda, "Keşif bu dünyaların neresinde"). 3. ve 5. sorunun ölçüsü keşif görüldükten sonra kuruldu.

**Kazanç nedir.** ln(ρ / ρ_sakin) öngörüsünün RMSE'sindeki göreli azalma, modelin görmediği fırtınalarda, fırtınalar eşit ağırlıklı. %2,9 RMSE, ortalama karesel hatada %5,7 demek; yoğunluğun %2,9 değiştiği anlamına gelmez. Kutup \|QD\| > 63°, orta 40-55°, alçak < 30°.

## Hangi açıklama hangi yanıtı verir

Bu tablo önce akıl yürütmeyle yazılmıştı; şimdi ölçüldü. Her satır, yalnız adı geçen nedenin var olduğu sentetik bir dünya: iki uydu, üç yıl, 67-68 küme, soruların kodu ve kuralları aynen (`kanit/aciklamalar_2026-12-29.py`, `…_cikti_2026-12-29.txt`). 1, 2 ve 4 yüzde, 3 yüzde puanı, 5 kalan pay (%). Köşeli parantez %95 küme aralığı.

| Dünyada var olan neden | 1. Değer | 2. Özgülük | 3. Öncülük | 4. Alet | 5. Kalan |
| --- | --- | --- | --- | --- | --- |
| Kusurlu taban: yalnız sürücülere yanıt | +1,4 [+0,4, +2,3] | 0,0 [−0,3, +0,2] | −0,3 [−0,9, +0,4] | 0,0 [−0,3, +0,3] | — |
| **Kutup 130-170 dk önde, dörtte biri iniyor** | **+6,0 [+4,5, +7,5]** | **+3,9 [+2,6, +5,0]** | **+1,7 [+0,9, +2,5]** | **+2,6 [+1,7, +3,3]** | **98 [94, 103]** |
| **Aynısı, öngörü hataları gerçek fırtınalarınki kadar** | **+6,5 [+5,4, +7,6]** | **+4,8 [+3,9, +5,6]** | **+3,2 [+2,4, +4,1]** | **+2,8 [+1,8, +3,6]** | **98 [91, 103]** |
| Bütün enlemler birlikte, sürücüler göstermiyor | +0,8 [+0,2, +1,4] | +0,1 [−0,1, +0,3] | −0,3 [−0,8, +0,2] | +0,8 [+0,1, +1,4] | — |
| Aynısı iki kat güçlü, kutup sakin | +1,8 [+1,0, +2,6] | +1,1 [+0,5, +1,6] | **−1,0 [−1,7, −0,4]** | +1,1 [+0,3, +1,8] | 108 [96, 128] |
| Aletin saatler içinde değişen hatası | +1,0 [+0,2, +1,7] | +0,1 [−0,2, +0,3] | −0,1 [−0,6, +0,4] | −0,1 [−0,4, +0,1] | — |
| Aynısı iki kat güçlü, kutup sakin | +2,1 [+1,1, +3,0] | +1,2 [+0,6, +1,8] | −0,1 [−0,7, +0,4] | **−0,2 [−0,3, −0,1]** | 96 [89, 104] |
| Kutup önde **ve** bütün enlemler birlikte | +2,8 [+1,8, +3,8] | +1,5 [+0,7, +2,3] | +0,8 [+0,3, +1,3] | +0,9 [+0,2, +1,5] | 105 [97, 121] |
| Sürücüler eksik ölçülüyor | +2,3 [+1,3, +3,2] | +0,6 [+0,3, +1,0] | +0,2 [−0,5, +0,9] | +0,4 [−0,1, +0,8] | 31 [−24, 61] |
| Aynısı, öngörü hataları gerçek fırtınalarınki kadar | +4,2 [+3,3, +5,2] | +1,9 [+1,4, +2,4] | +0,8 [0,0, +1,6] | +1,0 [+0,5, +1,5] | **23 [11, 35]** |
| Aynısı, yerdeki indeksler de gürültülü | +4,2 [+3,3, +5,2] | +1,9 [+1,4, +2,4] | +0,8 [0,0, +1,6] | +1,0 [+0,5, +1,5] | **48 [38, 58]** |

"—": 2. soruda kazanç yok, payı da yok.

**Her rakibi ayrı bir soru eliyor:** ortak durumu 3., aletin hatasını 4., kaçan enerjiyi 5. Beşine birden olumlu yanıt yalnız kutuptan ekvatora gerçekten bir şey taşınan dünyalarda çıktı.

**En zorlu rakip son grup: sürücüler eksik ölçülüyor.** L1'deki uydu Dünya'ya varan alanı kaçırıyor (burada varsayım, tipik olarak 1,6 kat; ölçülmüş hali aşağıda), her enlem gerçek alana kendi hızıyla yanıt veriyor, kutup daha çabuk. Kutuptan ekvatora hiçbir şey gitmiyor, ama kutup gerçekten önde: ilk dört soru olumlu çıkabiliyor. 5. soru bunun için eklendi. Yerdeki mıknatısölçerler (AE, AL, PC) gerçek alanı hissettiği için, onlar tabana girince bu dünyada kazancın çoğu gidiyor; kutup gerçekten kaynaksa gitmiyor.

## L1 gerçekte ne kadar yanılıyor

Aynı elektrik alanını üç ayrı ölçü görüyor: L1'deki rüzgar, kutuptaki mıknatısölçer (PC) ve auroradakiler (AE). Hataları birbirinden bağımsızsa, ikişer ikişer kovaryansları gerçeği bilmeden her birinin hatasını verir (üçlü eşleme, Stoffelen 1998). Orta ve üstü fırtınalar, 2001-2005, 53 küme; ln birimi, parantez içinde tipik kat (`kanit/l1_hatasi_2026-12-29.py`, `…_cikti_2026-12-29.txt`):

| Alanın hafızası | L1 | PC | AE |
| --- | --- | --- | --- |
| 20 dakikalık ortalama | 0,47 (1,6) | 0,34 (1,4) | 0,31 (1,4) |
| 1 saat | 0,39 (1,5) | 0,26 (1,3) | 0,21 (1,2) |
| 3 saat | 0,35 (1,4) | 0,18 (1,2) | 0,17 (1,2) |

L1'in sayısı bir üst sınır, çünkü PC ile AE'nin paylaştığı her şey "gerçek" sayılıyor. Yayımlanmış bağımsız bir tahmin aynı yönde: aynı alanın bağıl hatası, dakikalık değerlerde, en az %30 (Sivadas ve ark. 2026, *Nature* 655). Yerdeki ölçüler alanı L1'den iyi biliyor; üçü birlikte onu beşte bir kadar belirsiz bırakıyor (ln'de 0,20).

## Keşif bu dünyaların neresinde

`scripts/kor_dunyalar.py`, keşfin **aynı 24 gerçek fırtınasında** (CHAMP; gerçek yörünge, boşluk, güneş rüzgarı ve indeksler) ölçülmüş yoğunluğun yerine yanıtı bilinen uydurma bir yoğunluk koyuyor ve bunu çok kez yineliyor. Dört dünyada da L1 alanı eksik ölçüyor; her kuşağın yanıtı ve yörüngeden yörüngeye oynaklığı aynı kümelerin gerçek geçişlerine göre ayarlı (`kanit/dunya_ayari_2026-12-29.py`: kutup alana hemen, orta enlem yarım saat, alçak enlem iki saat sonra yanıt veriyor; üçü de onu altı saat hatırlıyor).

- **Taşınmıyor:** L1 yukarıda ölçüldüğü kadar yanılıyor; AE, PC, Kp ve Dst alanı gerçekte bildikleri kadar biliyor.
- **Taşınmıyor, en güçlü rakip:** aynısı, ama kutup enerjiyi daha çabuk gösterip daha çabuk unutuyor; oynaklıklar yine gerçekteki kadar. Denenen ayarlar içinde 2. soruyu en çok zorlayanı bu.
- **Taşınmıyor, enerji görünmüyor:** L1'in kaçırdığını (tipik 1,6 kat) hiçbir ölçü görmüyor.
- **Taşınıyor:** ilkinin aynısı, tek farkla: kutuptaki bozulmanın onda dördü, orta enlemden geçip 130-170 dakika sonra alçak enleme varıyor.

Ortalama ± saçılım (`kanit/kor_dunyalar_cikti_2026-12-29.txt`, şekil `kanit/kor_dunyalar_2026-12-29.png`):

| | Taşınmıyor | Taşınmıyor, en güçlü rakip | Taşınmıyor, enerji görünmüyor | **Taşınıyor** | **Keşif** |
| --- | --- | --- | --- | --- | --- |
| Kaç dünya | 20 | 20 | 5 | 20 | |
| 1. Değer, % | +2,3 ± 0,7 | +5,1 ± 0,9 | +2,5 ± 1,4 | +10,3 ± 1,0 | **+9,3** |
| 2. Özgülük, % | +0,5 ± 0,5 | +2,7 ± 0,8 | +0,6 ± 0,4 | +3,2 ± 1,0 | **+2,9** |
| 3. Öncülük, puan | −0,9 ± 0,9 | +0,8 ± 0,9 | −1,0 ± 1,1 | +3,2 ± 1,0 | **+2,7** |
| 5. Kalan pay, % | 37 ± 15 | 55 ± 16 | — | 88 ± 13 | **96** |
| Olumlu yanıt, 1 / 2 / 3 / 5 | 5 / 0 / 0 / 0 | 20 / 15 / 3 / 2 | 1 / 0 / 0 / — | 20 / 18 / 18 / 18 | dördü de olumlu |
| Kontrolün payı, 60-105 / 150-195 dk, % | 3 / 4 | 5 / 5 | 2 / 2 | 15 / 12 | **13 / 13** |
| 2. sorunun kazancı süre kutularında, % | 0,2 · 0,5 · 0,4 · 0,5 · 0,3 | 2,3 · 3,6 · 3,4 · 3,2 · 2,3 | 0,4 · 0,7 · 0,5 · 0,6 · 0,7 | 1,3 · 3,9 · 5,4 · 4,3 · 2,8 | **2,5 · 3,1 · 5,5 · 4,0 · 3,5** |
| Ters yönde aynısı, % | 1,7 · 2,6 · 2,8 · 3,4 · 3,6 | 1,0 · 1,1 · 1,3 · 1,4 · 1,5 | 1,6 · 2,5 · 2,7 · 3,3 · 2,9 | 1,7 · 2,3 · 2,6 · 2,9 · 3,1 | **5,3 · 6,3 · 5,6 · 2,9 · 2,7** |

"Kontrolün payı": aynı geçişlerin orta enlemi ve eğrilebilen sürücüler tabana girince alçak enlem öngörüsünün hatası ne kadar azalıyor. "Ters yön": alçak enlem geçişleri kutup öngörüsüne ne katıyor.

- **Hiçbir şey taşınmayan 45 dünyanın hiçbiri keşfin sayılarını birlikte vermiyor.** 1. sorudaki sayıya hiçbiri, 2. sorudakine 8'i, 3. sorudakine 1'i ulaştı. Orta enlemin katkısı da ayrılıyor: keşifte %13, bu dünyalarda ortalama %2-5.
- **2. soru tek başına taşınmayı göstermiyor.** En güçlü rakipte 20 dünyanın 15'inde olumlu: kutup, L1'in kaçırdığı enerjiyi alçak enlemden önce gösteriyor. Yani kutup geçişinde gerçekten fazladan bilgi var, ama kutuptan gelen bir şey yok.
- **Gösteren, üçü birlikte.** 2., 3. ve 5. soru birden, taşınmayan 45 dünyanın hiçbirinde, taşınan 20 dünyanın 14'ünde olumlu. Keşifte üçü de olumlu.
- **Keşfe benzeyen, bozulmanın alçak enleme vardığı dünya.** Dört sayı, kazancın süreye göre biçimi ve orta enlemin katkısı birlikte tutuyor. Ama bu dünyanın ayarları (onda dört, gürültü) keşfe bakarak elle seçildi: bir resim, sınav değil. Sınav, beş sorunun görülmemiş fırtınalardaki yanıtı.
- **Açık kalan: ters yön.** Gerçek veride alçak enlem geçişleri kutup öngörüsünü ilk üç kutuda %5-6 iyileştiriyor; uydurma dünyalarda ortalama en çok %3. Gerçekte dört dünyada da olmayan bir şey var.
- **Düzeltme.** Bu belgenin önceki sürümü "L1'in hatası keşfin üç sayısını tek başına verebiliyor" diyordu. O dünyada hata varsayılmıştı ve geçişler gerçektekinden sakindi: orta enlem yörüngeden yörüngeye %7 değişiyordu, gerçekte %11. Gerçek geçişler kadar oynak dünyalarda vermiyor.

## 3. sorunun ölçüsü nasıl sınandı

Aynı deney ters kuruldu: alçak enlem geçişleriyle kutup öngörüldü. Paylaşılan bir durumun taze bilgisi iki yönde de işe yarar, en çok kısa sürede, sonra söner. Kutup saatlerce öndeyse, alçak enlemin kendi geçmişi kısa süreleri zaten biliyor; kutbun katkısı süre uzadıkça büyür, süre gecikmeyi aşınca düşer.

Yanıtı bilinen sentetik yıllarda (`kanit/mekanizma_2026-12-29.py`, `…_cikti_2026-12-29.txt`):

| Sentetik dünya | Sayı, küme | 2. soru, Mc / B3c, % | 3. soru, puan | 3. soruya "önde" diyen |
| --- | --- | --- | --- | --- |
| Kutuptan hiçbir şey taşınmıyor, bir yıl | 11 × 26-27 | −0,9 … +1,3 | −2,7 … +0,6 | **0** |
| Aynı, prova yılı | 1 × 20 | −0,5 [−1,3, +0,2] | +1,0 [−0,3, +2,6] | **0** |
| Aynı, beş yıl: ana analizin boyutu | 2 × 137 | +0,4 [+0,1, +0,7], ikisinde de | +0,1 [−0,2, +0,4] ve +0,1 [−0,2, +0,5] | **0** |
| Kutup değişkenliğinin dörtte biri 130-170 dk sonra iniyor, bir yıl | 2 × 26-27 | +2,3 ve +3,8 | +0,2 [−1,6, +2,3] ve +2,0 [+0,8, +3,3] | 1 |
| Aynı, beş yıl | 1 × 137 | +4,9 [+4,0, +5,9] | +2,3 [+1,7, +2,9] | 1 |
| Beşte ikisi iniyor, prova yılı | 1 × 20 | +8,0 [+5,1, +11,1] | +4,0 [+2,3, +5,6] | 1 |
| Beşte üçü iniyor, zincir testi | 1 × 11 | +27,2 [+21,9, +31,5] | +12,3 [+7,9, +16,4] | 1 |

Ölçü, hiçbir şey taşınmayan 14 dünyanın hiçbirinde yanılmadı; ana analiz boyutunda dörtte birlik payı rahatça buluyor. 26 kümeyle ise iki yıldan birinde kaçırdı: keşif boyutunda olumsuz yanıt bir şey kanıtlamaz.

**Geç pencere neden 150-195 dakika.** İlk yazımda 150-240'tı. Zincir testinin dünyasında gecikme 130-170 dakika, sinyal de güçlü; o pencere −1,9 puan [−5,6, +0,9] verdi, yani var olan öncülüğü kaçırdı. 150-195 aynı dünyada +12,3 [+7,9, +16,4]. Değişiklik keşifteki sayıyı büyütmedi, küçülttü: +3,2'den +2,7'ye.

**Keşifte.** Kutuptan ekvatora kazanç ilk kutudan (60-105 dk) 150-195 dakikaya %2,5'ten %5,5'e çıkıyor; ters yönde aynı arada yerinde sayıyor (%5,3 ve %5,6), sonra %2,7'ye iniyor (`direction_lead.csv`, `fig16_direction`). Sonuç tek fırtınaya dayanmıyor: her fırtına sırayla çıkarılınca +2,3 ile +3,2 arasında kalıyor. Başka dört süre bölmesinde +2,2 ile +4,7 arasında, üçünde aralık sıfırın üstünde (`kanit/buyume_saglamlik_2026-12-29.py`). Zayıf yeri: tam kontrol olmadan, M / B3 ile, +1,4 [−1,4, +4,3].

**Ölçü keşif görüldükten sonra kuruldu.** Bu yüzden +2,7 kanıt değil, görülmemiş fırtınalarda sınanacak bir öngörü.

## Ne söylenemez

- **"Kutuptan gelen dalgayı gördük."** Beş yanıt da olumlu çıksa bile. 3. soru kutbun önde olduğunu söyler; 5. soru bunun yalnız L1'in kaçırdığı enerji olmadığını söyler. Bozulmayı kutupta neyin başlattığını hiçbiri söylemez: L1'in de yerdeki ölçülerin de görmediği bir enerji darbesi olabilir. Üçü birlikte bile alanı beşte bir kadar belirsiz bırakıyor.
- **"Yayılım hızını ölçtük."** İki bandın açıklanamayan kısımları 2,2 saat arayla en çok uyuşuyor [0,8, 3,0]. Ama kutuptan hiçbir şey taşınmayan on bir sentetik yılın hepsinde de tepe 0,8-2,2 saatte, üçünde aralık sıfırın üstünde: kutup sürücülere daha çabuk yanıt veriyor ve regresyon bunun bir kısmını geride bırakıyor. Yayımlanmış hızlar 460-730 m/s (Bruinsma ve Forbes 2007).
- **"p = 0,001, demek ki kutba özgü."** Ana analiz boyutundaki iki sentetik dünyada, kutuptan hiçbir şey taşınmazken, iki permütasyon da verebileceği en küçük p'yi veriyor (199 düzenlemede 0,005); kazanç +%0,4. Küçük p, kutup dizisinde tabanın bilmediği bir şey olduğunu söyler; onun kutuptan yola çıktığını söylemez. Ayıran, kazancın büyüklüğü ve 3. soru.
- **"105 dakikadan önce kazanç yok."** Kayıtlı model bütün sürelere aynı katsayıyı veriyor, ilk kutudaki −%2,3 oradan geliyor. Süreye ayrı modelle ilk kutuda +%2,5 [+0,6, +4,1].

## Dışarıdan gelen yorumun önerileri

29 Aralık'ta gelen bir dış değerlendirme bu belgeyi başlattı. Atıfları denetlendi: Bruinsma ve Forbes 2007, Oliveira ve ark. 2017, Weimer ve ark. 2023, Cheng ve ark. 2024, Zhang ve ark. 2026 var ve özetlendikleri gibi.

| Öneri | Ne yapıldı | Sonuç |
| --- | --- | --- |
| Koşullu permütasyon | `statistics/conditional.py`: kutbun tabandan beklenen kısmı fırtınada kalır, yalnız beklenmeyen kısım yer değiştirir (Berrett ve ark. 2020) | Keşifte p yine 0,001. Kutuptan hiçbir şey taşınmayan dünyalarda eskisi gibi davranıyor: sorunu çözen bu test değil, 2. sorunun kontrolü ve %3 eşiği |
| 90 dakikalık yörünge yapay tepe üretir mi | Gecikme eğrisi tam yörünge üstünden ortalanıyor, tepeye aralık kondu | Yarım yörüngede bir değişen dişler vardı, gitti |
| Yayılım hızını ölç | Denendi, sentetik yıllarda sahte tepe verdi | Hız yazılmaz |
| Farklı enlem bantları, sürücülere koşullandırma | Orta enlem 2. sorunun kontrolünde; enerji ölçüleri B3g'de | Yukarıda |
| CHAMP'tan GRACE'e | Kod hazırdı, 4. soru oldu | Bakmadan önce ön kayda girmeli |
| Fırtına başına hatalar yayımlansın | `kanit/kesif_firtina_basina_2026-12-29.csv` ve `…_sure_…` | `kanit/kesif_yeniden_hesap_2026-12-29.py` 1, 2, 3 ve 5'in yanıtını projenin kodu olmadan yeniden hesaplıyor |

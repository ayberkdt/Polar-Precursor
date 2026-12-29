# 19 — Araştırma soruları

29 Aralık 2026. "Kutup yoğunluğu katkı veriyor mu?" tek soru gibi duruyordu, içinde dört ayrı soru vardı; bir sayı hangisine yarıyorsa ona yanıt diye okunabiliyordu. Burada her sorunun kendi ölçüsü, kendi ölçütü ve olumsuz yanıtı var. Koşular bu tabloyu kendileri doldurur: `genis/sorular.csv`.

## Ana soru

CME fırtınalarında bir uydunun kutup geçişleri, alçak enlem termosfer yoğunluğunun 60-270 dakika sonraki değerini, sürücülerin ve alçak enlemin kendi geçmişinin ötesinde ne kadar iyi öngörtür, ve bu kazanç nereden gelir?

## Dört soru

| Soru | Ölçü | Olumlu yanıtın ölçütü | Olumsuzsa ne yazılır | Keşif: CHAMP, 24 küme |
| --- | --- | --- | --- | --- |
| **1. Değer.** Kutup geçişleri öngörü hatasını ne kadar azaltıyor? | M / B3 (H1) | Kazanç ≥ %3, aralık sıfırın üstünde, p < 0,05 | Uydunun kendi geçmişi yetiyor (H4) | +%9,3 [+7,0, +11,6]. Ölçüt sağlanıyor |
| **2. Kutba özgülük.** Taban aynı geçişlerin orta enlemini ve eğrilebilen sürücüleri de bilince ne kalıyor? | Mc / B3c (H1b) | Aynı ölçüt. Aralık yalnız %1'in üstündeyse "küçük bir pay" | Kazanç fazladan taze ölçümden ve kusurlu tabandan geliyor | +%2,9 [+1,2, +4,4]. Küçük bir pay |
| **3. Öncülük.** Kutup önden mi gidiyor, yoksa bütün enlemler aynı durumu mu paylaşıyor? | Kazancın süreyle büyümesi: 150-195 dk eksi 60-105 dk; kutuptan ekvatora eksi ekvatordan kutba (Mc / B3c, süreye ayrı model) | Aralık sıfırın üstünde | Kutbun saatlerce önde gittiği gösterilemedi. Kısa bir gecikme dışlanmış olmaz | +2,7 puan [+0,8, +4,6]. Ölçüt sağlanıyor |
| **4. Atmosfer mi, alet mi?** Kutbu başka bir uydu ölçünce kazanç kalıyor mu? | Öteki uydunun kutup geçişleri: Mo / B3c | Aralık sıfırın üstünde | Tek ivmeölçerin kayması dışlanamadı | **Bakılmadı.** GRACE-A'nın puanları ana koşuya saklanıyor |

1 ve 2 ön kayıtlı kararlar (`17`). 3 ve 4 onların anlamını belirler, kararı değiştirmez. Sıra önemli: 2 olumsuzsa 3 ve 4'e bakmanın anlamı yok.

**Kazanç nedir.** ln(ρ / ρ_sakin) öngörüsünün RMSE'sindeki göreli azalma, modelin görmediği fırtınalarda, fırtınalar eşit ağırlıklı. %2,9 RMSE, ortalama karesel hatada %5,7 demek; yoğunluğun %2,9 değiştiği anlamına gelmez. Kutup \|QD\| > 63°, orta 40-55°, alçak < 30°.

## Hangi açıklama hangi yanıtı verir

Bu tablo önce akıl yürütmeyle yazılmıştı; şimdi ölçüldü. Her satır, yalnız bir nedenin var olduğu sentetik bir dünya: iki uydu, üç yıl, 67 küme, dört sorunun kodu ve kuralları aynen (`kanit/aciklamalar_2026-12-29.py`, `…_cikti_2026-12-29.txt`). Yüzde, 3. soruda yüzde puanı.

| Var olan tek neden | 1. Değer | 2. Özgülük | 3. Öncülük | 4. Alet |
| --- | --- | --- | --- | --- |
| Kusurlu taban: yalnız sürücülere yanıt | +1,4 [+0,4, +2,3] | 0,0 [−0,3, +0,2] | −0,3 [−0,9, +0,4] | 0,0 [−0,3, +0,3] |
| **Kutup 130-170 dk önde, dörtte biri iniyor** | **+6,0 [+4,5, +7,5]** | **+3,9 [+2,6, +5,0]** | **+1,7 [+0,9, +2,5]** | **+2,6 [+1,7, +3,3]** |
| Bütün enlemler birlikte, sürücüler göstermiyor | +0,8 [+0,2, +1,4] | +0,1 [−0,1, +0,3] | −0,3 [−0,8, +0,2] | +0,8 [+0,1, +1,4] |
| Aynısı iki kat güçlü, kutup sakin | +1,8 [+1,0, +2,6] | +1,1 [+0,5, +1,6] | **−1,0 [−1,7, −0,4]** | +1,1 [+0,3, +1,8] |
| Aletin saatler içinde değişen hatası | +1,0 [+0,2, +1,7] | +0,1 [−0,2, +0,3] | −0,1 [−0,6, +0,4] | −0,1 [−0,4, +0,1] |
| Aynısı iki kat güçlü, kutup sakin | +2,1 [+1,1, +3,0] | +1,2 [+0,6, +1,8] | −0,1 [−0,7, +0,4] | **−0,2 [−0,3, −0,1]** |
@@SATIR5@@

Dört soruya da olumlu yanıt veren tek neden kutbun önde olması. Ötekiler 1. ve 2. soruda %3'e ulaşmıyor, ama güçlü olduklarında 2. soruda +%1'i geçiyorlar: "küçük bir pay" yanıtı onları tek başına dışlamaz. Ortak durumu 3. soru, aletin hatasını 4. soru ayırıyor. Tablo yalnız denenen güçler ve 5,5 saatlik bir hafıza için geçerli.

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

- **"Kutuptan gelen dalgayı gördük."** 3. sorunun olumlu yanıtı kutbun önde olduğunu söyler. Kutba giren ve sürücülerin görmediği enerjinin alçak enlemi saatler sonra ısıtması da aynı izi bırakır. AE, AL, PC ve modellenmiş ısıtma tabana girince kazanç neredeyse aynı kalıyor (B3g → Mg +%2,7 [+1,3, +4,1]), yani eldeki enerji ölçüleri bunu açıklamıyor.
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
| Fırtına başına hatalar yayımlansın | `kanit/kesif_firtina_basina_2026-12-29.csv` ve `…_sure_…` | `kanit/kesif_yeniden_hesap_2026-12-29.py` ilk üç yanıtı projenin kodu olmadan yeniden hesaplıyor |

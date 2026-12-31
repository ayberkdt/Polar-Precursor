# 19 — Araştırma soruları

31 Aralık 2026. Sorular, ölçütler ve sayılar 30 Aralık akşamınkiyle aynı (`23`'ün 2. maddesi onaylanırsa 1. sorunun sayısı +%9,5 olur, öteki yanıtlar kalır); "Nasıl sınandı" iki madde kazandı: kazanç geçmişten geleceğe tutuyor, ama fırtınaların iki yarısında aynı değil. Kuralların ve sayıların sınavları ayrı belgede (`21`), yeni güneş çevriminin fırtınalarıyla sınama önerisi `22`'de.

## Ana soru

CME fırtınalarında bir uydunun kutup geçişleri, alçak enlem termosfer yoğunluğunun 60-270 dakika sonraki değerini, sürücülerin ve uydunun öteki enlemlerde ölçtüklerinin ötesinde ne kadar iyi öngörtür, ve bu kazanç nereden gelir?

## Beş soru

| Soru | Ölçü | "Evet" ne zaman | Keşif: CHAMP, 24 küme |
| --- | --- | --- | --- |
| **1. Değer.** Kutup geçişleri öngörü hatasını ne kadar azaltıyor? | M / B3 (H1) | Kazanç ≥ %3, aralık sıfırın üstünde, p < 0,05 | **+%10,7** [+7,5, +14,4]: evet |
| **2. Kutba özgülük.** Taban, aynı altı saatte alçak ve orta enlemde ölçülen bütün geçişleri ve eğrilebilen sürücüleri de bilince ne kalıyor? | Mc / B3c (H1b) | Aynı ölçüt. Aralık yalnız %1'in üstündeyse "küçük bir pay" | **+%1,9** [+0,8, +2,8]: hayır, %3'ten az |
| **3. Öncülük.** Kutup önden mi gidiyor, yoksa bütün enlemler aynı durumu mu paylaşıyor? | Kazancın süreyle büyümesi, 150-195 dk eksi 60-105 dk; kutuptan ekvatora eksi ekvatordan kutba (Mc / B3c, süreye ayrı model) | Aralık sıfırın üstünde | **+4,0 puan** [+2,3, +5,5]: evet |
| **4. Atmosfer mi, alet mi?** Kutbu başka bir uydu ölçünce kazanç kalıyor mu? | Öteki uydunun kutup geçişleri, Mo / B3c | Aralık sıfırın üstünde | **Bakılmadı.** GRACE-A'nın puanları ana koşuya saklanıyor |
| **5. Kaçan enerji mi?** L1'in kaçırdığı enerji kutupta erken göründüğü için mi kazanıyoruz? | AE, AL, PC ve modellenmiş kutup ısıtması da tabandayken 2. sorunun kazancından kalan pay, (Mg / B3g) ÷ (Mc / B3c) | Aralık üçte ikinin üstünde | **%68** [35, 99]: karar verilemedi |

Koşular bu tabloyu kendileri doldurur (`genis/sorular.csv`); bütün hipotezlerin listesini, tutmayanlar dahil, ve yanıtların yazdırdığı cümleyi de (`genis/hipotezler.csv`, `rapor.md`). 1 ve 2 ön kayıtlı kararlar (`17`); 3, 4 ve 5 onların anlamını belirler, kararı değiştirmez.

**Kazanç:** ln(ρ / ρ_sakin) öngörüsünün RMSE'sindeki göreli azalma, modelin görmediği fırtınalarda, fırtınalar eşit ağırlıklı. %2 RMSE, ortalama karesel hatada %4 demek; yoğunluğun %2 değiştiği anlamına gelmez. Kutup \|QD\| > 63°, orta 40-55°, alçak < 30°.

## Hangi yanıt hangi cümleyi yazdırır

| Yanıt | Yazılabilen cümle |
| --- | --- |
| 1 ya da 2 kararsız | O soru için "karar verilemedi"; kararsızlık "hayır" sayılmaz |
| 1 hayır | Uydunun kendi geçmişi yetiyor (H4) |
| 1 evet, 2 hayır | Kazancın çoğu ya da hepsi fazladan ölçümden ve kusurlu tabandan geliyor |
| 2 evet, 3 ya da 5 hayır | Kutup geçişinde, sürücülerde ve 55°'nin altında olmayan bilgi var; nereden geldiği gösterilemedi |
| **2, 3 ve 5 birlikte evet** (2'de küçük bir pay da yeter) | **Kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor** |
| 4 hayır | Yukarıdakilerin hepsinin yanına: tek ivmeölçerin kayması dışlanamadı |

"Kutuptan yola çıkıyor" beşi de evet çıksa yazılmaz: bozulmayı orada neyin başlattığını hiçbiri söylemez.

## Hangi enlem, ne kadar önceden

Beş sorunun arkasındaki düz soru: öngörüye sekiz geçiş daha eklenebilseydi, hangi enlemden olmalıydı? Taban hep aynı: sürücüler ve hedef bandın kendi altı saati. Eklenen hep aynı turlardan sekiz parça; her öngörü süresine ayrı model (`experiment/latitudes.py`). Hata azalması, %, keşif; koyu, o sürenin en iyisi:

![Keşif: öngörüye tek bir enlemden sekiz geçiş eklenince hata ne kadar azalıyor](kanit/kesif_enlem_2026-12-30.png)

| Eklenen enlem | 1,4 saat sonrası | 2,1 | 2,9 | 3,6 | 4,3 |
| --- | --- | --- | --- | --- | --- |
| 30-40° | 6,2 | 7,1 | 5,8 | 4,2 | 2,7 |
| 40-55° | **10,1** | 11,7 | 11,9 | 9,4 | 6,8 |
| 55-63° | 9,4 | **12,5** | 13,2 | 11,3 | 9,0 |
| > 63° (kutup) | 8,1 | 12,0 | **13,5** | **12,6** | **10,0** |

- **Ne kadar uzağa bakılırsa, haber o kadar kutba yakın.** Bir buçuk saat sonrası için en iyisi 40-55°, kutup ondan 2 puan geride [0,2, 4,1]. Üç buçuk saatten sonra kutup 3 puan önde [1, 5]. Aradaki değişim +3,7 puan [+2,1, +5,1].
- **Tersi yönde kazanç küçük ve süreyle sönüyor.** Kutbun kendi geleceğini öngörürken aşağıdaki kuşaklar en çok %2,5, alçak enlem en çok %4,6 katıyor.
- **Haberin yeri kutup başlığı değil, 55°'nin kutup tarafı.** 55-63° kuşağı neredeyse kutup kadar biliyor. "Kutba özgü" burada bu demek: 55°'nin altında olmayan bilgi. O kuşak da kontrole konursa 2. sorunun payı +%0,5'e iniyor [−0,1, +1,1]; ana koşu da bu satırı yazacak (`latitudes_control.csv`). Yine de kayıtlı kontrole konmuyor. Orası kaynak bölgenin parçası: altı fırtınada aurora akımlarının gece yarısı sınırı 45-66° arasında oynuyor (Weygand ve ark. 2023, *JGR Space Physics* 128). Üstelik bu düşüş taşınmaya karşı kanıt değil: bozulmanın gerçekten kutuptan indiği uydurma dünyalarda da aynı ekleme payın çoğunu götürüyor, keşfin fırtınalarında %3,0'dan %0,8'e, ana koşunun 102 kümesinde %4,2'den %0,5'e. Uydu o kuşaktan kutuptan yalnız dakikalar önce ya da sonra geçiyor ve aynı bozulmayı görüyor.
- **Haber en yeni geçişte.** Tam kontrolün üstüne yalnız son biten kutup geçişi konunca bir buçuk saat sonrası için hiçbir şey kazanılmıyor (+%0,1), üç-dört saat sonrası için %3-3,5. Daha eski geçişler hiçbir sürede %1'e varmıyor (`21`).
- **Fazladan ölçüm tek başına yetmiyor.** Tam kontrolün üstüne aynı sayıda geçiş 30-40°'den eklenince hiçbir şey kazanılmıyor (−%0,3 [−0,7, +0,2]), 55-63°'den +%1,3 [+0,6, +1,9], kutuptan +%1,9.
- **Yanıtı bilinen dünyalarda aynı ölçü** (`kanit/enlem_dunyalar_2026-12-30.py`): bozulmanın gerçekten indiği dünyada en iyi enlem burada olduğu gibi süreyle kutba kayıyor ve kazanç %5-19. Hiçbir şeyin taşınmadığı iki dünyada kaymıyor, kazanç da %7'yi geçmiyor.

Bu bölüm betimleyici: hiçbir karara girmez. Ana koşuda da aynen çıkar (`fig17`); beklenen, kutbun 40-55°'den fazlasının görülmemiş fırtınalarda da süreyle büyümesi (`17`). Zamandaki sırayı gösterir, taşınmayı değil.

## Kontrol neden değişti

Eklenen kutup bloğu altı saatlik. Sabahki kontrol o altı saatin yalnız son üçünde alçak enlemi, orta enlemin de yalnız kutba giderken geçilen yarısını biliyordu. Kutup geçişleri böylece, kutupla ilgisi olmayan bir nedenle de kazanıyordu: daha eskiyi görmekle. Şimdi kontrol iki kuşağın altı saatteki bütün geçişlerini biliyor (`kanit/kontrol_gecmisi_2026-12-30.py`):

| Kontrolün bildiği | 2. soru, % | 3. soru, puan | 5. soru, % |
| --- | --- | --- | --- |
| Alçak enlem 3 saat, orta enlemin yarısı (sabahki) | +3,5 [+2,1, +4,7] | +4,3 [+1,6, +6,6] | 87 [62, 110] |
| **İki kuşağın 6 saati (şimdiki)** | +1,9 [+0,8, +2,8] | +4,0 [+2,3, +5,5] | 68 [35, 99] |
| İki kuşağın 12 saati | +1,9 [+0,8, +2,9] | +3,1 [+1,2, +4,7] | 65 [25, 91] |
| İki kuşağın 18 saati | +1,6 [+0,4, +2,8] | +3,3 [+1,6, +4,8] | 75 [34, 108] |
| Şimdiki + 30-40° | +1,7 [+0,6, +2,7] | +2,5 [+1,1, +3,7] | 65 [26, 93] |
| Şimdiki + 55-63° | +0,5 [−0,1, +1,1] | +1,8 [+0,4, +3,3] | — |

- **Eksilen kısım taşınan bir bozulmaya benzemiyor.** Bozulmanın gerçekten indiği uydurma dünyada iki kontrol aynı payı veriyor (%3,1 ve %3,0); gerçek veride pay yarıya yakın iniyor. Uydunun kendi eski geçişlerinin de bildiği, saatlerce süren bir düzey gibi.
- **Sabah açık kalan ters yön de bununla kapandı.** Alçak enlem geçişlerinin kutup öngörüsüne katkısı ilk kutuda %4,9'dan %2,3'e indi ve şimdi süreyle sönüyor: 2,3 · 1,2 · 1,1 · 0,5 · 0,1. Kutuptan ekvatora ise 0,3 · 1,9 · 3,2 · 3,4 · 2,9.
- Değişiklik keşif görüldükten sonra yapıldı ve sonucu küçülttü.

## Nasıl sınandı

Ayrıntı ve tablolar `21`'de. Kısaca:

- **Okuma kuralı yanlış "evet" demiyor.** Hiçbir şeyin taşınmadığı 1100 uydurma denemenin hiçbirinde üç soru birlikte evet demedi. Keşifteki kadar küçük bir payı 24 kümeyle beşte bir, 103 kümeyle onda dokuz buluyor; keşifteki "karar verilemedi" beklenen yanıt.
- **Hesap iki elden tutuyor.** Ham dosyalardan, projenin kodu olmadan yazılan ikinci hesap 2. soruda aynı sayıyı, +%1,9'u, 3. soruda +4,2'yi veriyor. 1. soruda +%9,3 diyor; farkın çoğu, birinin alıp ötekinin attığı tek bir öngörü anından (`18`).
- **Geçmişten geleceğe de tutuyor.** Yalnız ilk 10-18 kümeden öğrenip sonrakileri öngören modellerde 1. sorunun kazancı hep +%9-11. Tersine, sonrakilerden öncekilere, kesin değil; iki bölmede taban çöküyor (`22`, "Ön deneme").
- **Kazanç her fırtınada aynı değil.** Güneş maksimumunun 12 kümesinde (401-450 km) +%5,8, sonraki 12'de (358-406 km) +%12,7; 2. ve 3. soru yalnız ikincilerde sıfırdan ayrılıyor. Enlem örüntüsü ikisinde de aynı, ilkinde yarı boyda. Yükseklikten mi, güneş çevriminden mi, ana koşu ayırabilir (`21`, "Kazanç iki yarıda aynı değil").
- **L1'in zaten bildiği bir şey değil.** L1 rüzgarı varmadan yarım saat ile bir saat önce ölçüyor; taban yalnız varmışı biliyordu. Bütün modeller L1'in ölçtüğünü bilince de yanıtlar yerinde (`18`).
- **Tek fırtınaya bağlı değil.** 1. sorunun üçte birini Ekim 2003 taşıyor; 3. sorunun yanıtı ve enlem örüntüsü hangi fırtına çıkarsa çıksın kalıyor.
- **3. sorunun büyüklüğü oynak.** Fırtınalar katlara başka türlü dağıtılınca ortancası +3,0; kayıtlı +4,0 üst uçta.

**3. ve 5. sorunun ölçüsü, 2. sorunun kontrolü ve enlem taraması keşif görüldükten sonra kuruldu.** Bu yüzden keşifteki yanıtları kanıt değil, görülmemiş fırtınalarda sınanacak birer öngörü.

## Ne söylenemez

- **"Kutuptan gelen dalgayı gördük"** ya da **"yayılım hızını ölçtük."** İki bandın açıklanamayan kısımları 3 saat arayla en çok uyuşuyor, ama kutuptan hiçbir şey taşınmayan sentetik yıllarda da böyle bir tepe çıkıyor: kutup sürücülere daha çabuk yanıt veriyor. Enlem taraması da hız vermez.
- **"Bilgi kutup başlığında."** 55-63° kuşağı da biliyor (yukarıda).
- **"Kutupta yoğunluk arttı."** İvmeölçer iz boyunca esen rüzgarı yoğunluktan ayıramaz; 500 m/s, %13 yoğunluk gibi görünür. Söylenebilen: "kutup geçişinde ölçülen".
- **"p = 0,001, demek ki kutba özgü."** Hiçbir şey taşınmayan, ana analiz boyutundaki sentetik dünyalarda da p en küçük değerini alıyor, kazanç +%0,4 iken. Ayıran, kazancın büyüklüğü ve 3. ile 5. soru.

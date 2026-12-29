# 17 — Ön kayıt sürüm 2 önerisi (danışmana)

**Karar istenenler:** üç değişiklik, üç yeni soru, bir okuma kuralı, bir ara sonucun adı, üç tanım. Araştırma soruları ve gerekçeleri `19`'da.

Öneri: 29 Aralık 2026 sürümü; 28 Aralık'takileri kullanma. **Yürürlükte değil**; sürüm 1 (`15`) 30 Kasım 2026 metniyle duruyor. Ana analiz koşulmadı, 2006-2015 ve GRACE-A puanlarına bakılmadı. Pilotun 30 kümesine (CHAMP 2001-2005) bakılmıştı; aşağıdaki üç değişiklik yazıldıktan sonra yeni kurallar o kümelerde denendi ("Keşif ne dedi"). Her sayının betiği ve çıktısı `kanit/` altında.

## Değişmesi önerilen üç karar

| Madde | Sürüm 1 | Sorun | Sürüm 2 önerisi |
| --- | --- | --- | --- |
| **15** H1b: kazanç kutba özgü mü | M, B3t ve B3t2 kontrollerini geçmeli; ikisi de tek bir orta enlem değeri ekliyor | (a) M sekiz kutup değeri alıyor, kontroller bir. Orta enlem **aynı** bilgiyi taşısa bile M sentetik denemelerin 40'ta 40'ında ikisini de geçiyor (+%5,1 ve +%4,9) ve kural yanlışlıkla "kutba özgü" diyor. (b) M, kutuptan hiçbir şey gelmediğinde de B3'ü geçiyor: ana analiz boyutundaki iki sentetik dünyada +%2,3 ve +%2,1, aralıkları sıfırın üstünde; L1'in ölçüldüğü kadar yanıldığı ve hiçbir şeyin taşınmadığı 45 kör dünyanın 26'sında H1 "geçti" diyor (`19`). B3'ün kusurlu modellediği yanıt kutupta ölçülmüş oluyor (`18`). (c) Keşifte sürüm 1'in kuralı H1b'yi kabul ederdi (+%4,5 [+2,8, +6,2] ve +%6,8 [+4,6, +8,5]); tam kontrol etmiyor | Tek ve tam kontrol. **B3c** = B3 + M'nin sekiz kutup geçişinin hemen önündeki sekiz orta enlem parçası + dört sürücünün eğrilebilen terimleri (16 sütun, sabitleri belli; `design/expansion.py`). **H1b kabul: B3c'ye kutup bloğu eklemek (Mc) ≥ %3 kazandırır, %95 alt sınır > 0, permütasyon p < 0,05.** (a) denemesinde yanlış kabul 40'ta 0, işaret gerçekten kutba özgüyken kabul 40'ta 40; (b) türü 13 dünyada kontrole karşı kazanç en çok +%1,3, yanlış kabul 0; kutbun kendi değişkenliğinin dörtte biri alçak enleme inen, ana analiz boyutundaki dünyada +%4,9 [+4,0, +5,9], kabul |
| **8** Permütasyon | Metin: kutup bloğu "fırtınalar arasında" karışır. Kod: tek tek satırları karıştırıyor | Bir fırtınanın yüzlerce satırı bağımsız değil: sıfır dağılımı yaklaşık on kat dar, %5'lik test kutup hiçbir şey taşımıyorken %9,5 (± 2,1) "etki var" diyor. H1 kararını tek başına değiştirmez (≥ %3 ve aralık şartı var), ama yazılan p yanlış olur | Bir kümenin kutup dizisi **bütün olarak** aynı sınıftan, aynı uydunun gördüğü başka bir kümeninkiyle yer değiştirir; iki uydulu kümede ikisi birlikte. Yanlış pozitif %6,5 (± 1,7) |
| **14** "L1 var" ölçütü | `solar_wind_available` bayrağı | Bayrak OMNI'nin her satırında 1; doldurulmuş saatleri ayırmıyor | Son 6 saatin en az yarısında ölçülmüş Em (`drv_em_valid_6h ≥ 0,5`) |

H1 (M, B3'e karşı) değişmiyor ama tek başına yalnız "kutup geçişi doğrusal modelin hatasını azaltır" der. H1b "kutup geçişinde, sürücülerde ve orta enlemde olmayan bilgi var" der, "kutuptan bir şey geliyor" demez: kutup, L1'in kaçırdığı enerjiyi alçak enlemden önce gösterdiği için aynı 45 dünyanın 7'sinde H1b de geçiyor, 8'inde aşağıdaki "küçük bir pay" çıkıyor. Kutbun sürücülerle bağını koruyan koşullu permütasyon da denendi, madde 8'e eklenmedi: aynı sonucu veriyor. Ana analiz boyutunda, kutuptan hiçbir şey taşınmazken ikisi de en küçük p'yi veriyor, kazanç +%0,4 iken (`19`). H1b'yi taşıyan p değil, kontrol ve %3 eşiği.

## Eklenmesi önerilen üç soru

H1 ve H1b "ne kadar" diye soruyor; kazancın nereden geldiğini söylemiyorlar. Aynı p değeri, kutup önden gittiği için de bütün enlemler aynı durumu paylaştığı için de çıkabilir (`19`). Üç soru eklensin; H1 ve H1b kararını değiştirmezler, hangi cümlenin yazılabileceğini belirlerler.

**Okuma kuralı:** "kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor" cümlesi ancak H1b, 3. ve 5. soru birlikte olumluysa yazılır (H1b'de "küçük bir pay" da yeter). Gerçek fırtınalarla kurulan uydurma dünyalarda üçü birlikte, hiçbir şey taşınmazken 45 dünyanın hiçbirinde, taşınırken 20 dünyanın 14'ünde olumlu (`19`). "Kutuptan yola çıkıyor" ise beşi de olumlu çıksa yazılmaz: bozulmayı orada neyin başlattığını hiçbiri söylemez.

| Soru | Ölçü (Mc ya da Mo, B3c'ye karşı) | Olumlu yanıt | Bugüne kadar görülen |
| --- | --- | --- | --- |
| **3.** Kutup önden mi gidiyor? (H2'nin ölçülebilir hali) | Kazancın süreyle büyümesi: 150-195 dk eksi 60-105 dk, süreye ayrı model; kutuptan ekvatora eksi ekvatordan kutba | %95 aralık sıfırın üstünde | Keşifte +2,7 puan [+0,8, +4,6]. Ölçü keşiften sonra kuruldu. Kutuptan hiçbir şey taşınmayan 14 sentetik dünyanın hiçbirinde, gerçek fırtınalarla kurulan 45 kör dünyanın 3'ünde pozitif; ana analiz boyutunda, dörtte birlik pay inerken +2,3 [+1,7, +2,9] |
| **4.** Atmosfer mi, alet mi? | Tabana öteki uydunun kutup geçişleri eklenir (Mo); iki uydunun da gördüğü kümeler | %95 aralık sıfırın üstünde | Gerçek veride bakılmadı. Sentetik dünyalarda alet hatası olumsuz (−0,1 ve −0,2), kutbun önde olması olumlu yanıt veriyor (+2,6 [+1,7, +3,3]) (`19`) |
| **5.** Kutup, L1'in kaçırdığı enerjiyi mi erken gösteriyor? | AE, AL, PC ve modellenmiş kutup ısıtması da tabandayken H1b'nin kazancından kalan pay: (Mg / B3g) ÷ (Mc / B3c) | %95 aralık yarının üstünde | Keşifte %96 [%74, %138]. Ölçü ve yarı sınırı keşiften sonra kuruldu. Neden gerekli: L1 alanı bir saatlik ortalamada tipik 1,5 kat kaçırıyor (ölçüldü, `19`). Hiçbir şey taşınmazken bu yüzden doğan kazançtan en güçlü rakipte kalan pay %55 ± 16, taşınırken %88 ± 13 |

## Keşif ne dedi, hangi soruyu açtı

CHAMP, pilotun orta ve üstü 24 kümesi, 17 081 örnek (`18`): M / B3 **+%9,3 [+7,0, +11,6]**, Mc / B3c **+%2,9 [+1,2, +4,4]**, ikisinde p = 0,001. H1 geçiyor; H1b sıfırın üstünde ama %3'ün hemen altında, yani karar verilemiyor. Ne kadar kıl payı olduğu: aynı gecenin ilk koşusunda, bir hata yüzünden örneklerin %2'si eksikken, H1b +%3,1 çıkmış ve "desteklendi" demişti.

**Soru: bu ara sonuca ne ad verilecek?** Gerçek pay %3 dolayındaysa kural 24, 60 ya da 103 kümeyle %45-47 olasılıkla "desteklendi" der; ana analiz yazı turaya döner. Öneri: eşik %3 kalsın, çünkü keşfi gördükten sonra düşürmek ön kaydı zayıflatır. Ama şu durum önceden adlandırılsın: nokta tahmini %3'ün altında, alt sınır %1'in üstünde ve p < 0,05 ise "kutba özgü, küçük bir pay var" yazılır. %1, kutuptan hiçbir şey gelmeyen, ana analiz boyutundaki iki dünyanın üst ucundan (+%0,7) büyük. Keşif bu tanıma uyuyor ve tanım keşiften sonra yazıldı; o yüzden ana koşuda pilotun görmediği kümelerin sonucu da yanında verilir (`subsets.csv`). Karar kuralının kodu değişmez; `sorular.csv` bu adı kendisi yazar.

## Sürüm 1'de tanımsız kalan üç şey

- **Fırtına penceresi:** rahatsızlıktan, min(ICME sonu + 24 sa, sonraki rahatsızlık) anına (kodun kullandığı). Her öngörü anı, penceresi onu içeren tek fırtınanındır.
- **En az satır:** uydu × küme başına 100. Kümeler eşit ağırlıklı; birkaç satırlık küme yüzlerce satırlıkla aynı oyu almamalı. Kaç küme düşeceği puanlara bakılmadan sayılır (`ana_analiz.py havuz`).
- **H4'ün rakibi:** D fırtına öncesi seviyeyi bilmiyor, B3 biliyor. Db = D + fırtına öncesi alçak enlem ortalaması; H4 Db'ye karşı okunur. Keşifte kazanç adil rakibe karşı da büyük: +%50 [+42, +56]. Pilotun D'ye karşı +%56'sı yine alıntılanmaz.

## Metin doğruydu, kod uymuyordu (düzeltildi)

- **Madde 5** yalnız t0'da bilinenleri ve SYM-H'siz katmanı istiyor; "pilot bu katmanla koştu" cümlesi yanlış. Pilotun B3 ve M'sinde altı SYM-H sütunu ve t0'dan sonrasını gören üç sütun vardı (içinde bulunulan 3 saatin Kp'si, o günün Ap'si, ortalanmış 81 günlük F10.7). İkisinde de olduğu için M-B3 farkını tek başına yaratmaz; mutlak beceriyi ve "öngörü" sözünü etkiler.
- **Yinelenen örnekler.** Bir kümede ICME'ler art arda gelince, sonraki fırtınadan önceki son saatlerin örnekleri iki kez kuruluyordu, biri eksik geçmişle: pilotta 20 525 satırın 501'i. Düzeltildi. Pilot betiği bugünkü kodla +%8,4 [+6,6, +10,2] veriyor; ekimdeki +%6,0'dan farkı madde 6'nın F10.7 taraması (`14`, son bölüm).
- **Kyoto Dst** yalnız 2001-2005 için inmişti; kod sonraki fırtınalara dosyanın son değerini verecekti. 2006-2015 indirilmeli.

## Rapora eklenenler ve değişmeyenler

Eklenen: H1 ve H1b, pilotun görmediği kümelerde de (havuzda pilotun gördüğü 24 küme var), her fırtına tek tek çıkarılınca kazancın aralığı, uydu başına sonuç; kontrolün iki parçası ayrı ayrı (B3m → Mm, B3n → Mn), kazancı hangisinin götürdüğünü söylemek için; H1'in ikinci bir çapraz doğrulama koduyla tekrarı. Karar kuralına girmeyen bütün karşılaştırmalar `18`'de, "ikincil" etiketiyle.

Değişmeyen: havuz kuralları, eşit ağırlık, 60-270 dk, ridge, 10 × 5 kat, 57 sa, tohumlar, ≥ %3, H1 kuralı, yüzdelik bootstrap. Aralık sınandı: pilotunki kadar yayılan sentetik fırtınalarda %95 aralık gerçeği 103 kümede %94,3, 30 kümede %90,8 içeriyor.

## Onay

- [ ] Ayberk: üç değişiklik, üç yeni soru, okuma kuralı, ara sonucun adı, üç tanım.
- [ ] Danışman. Sürüm 1'de kalınırsa `configs/main.toml` içinde `s2` yazan satırlar geri alınır; madde 15 ve 8'in zayıflığı metinde söylenir.
- [ ] Sonra, indirme kaydı dahil her şey commit edilmişken, `git tag on-kayit-v2`, `ana_analiz.py onkontrol` ve tek koşu: `ana_analiz.py kos`. Bitmiş bir ana koşu varsa `kos` ikinci kez başlamaz.

Onaydan önce koşulabilen tek ana analiz **kör prova**dır (`20`): gerçek fırtınalar ve yörüngeler, uydurma yoğunluk. Ölçülmüş yoğunluğa bakmaz, bu yüzden ön kaydı etkilemez.

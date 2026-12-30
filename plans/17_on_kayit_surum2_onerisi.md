# 17 — Ön kayıt sürüm 2 önerisi (danışmana)

30 Aralık 2026 sürümü; öncekileri kullanma. **Yürürlükte değil:** sürüm 1 (`15`, 30 Kasım) geçerli.

Tez, CME fırtınalarında bir uydunun kutup geçişlerinde ölçtüğü yoğunluğun, alçak enlem yoğunluğunu 60-270 dakika önceden öngörmeye ne kattığını soruyor (CHAMP ve GRACE-A, 2001-2015, 103 fırtına kümesi). Ana analiz bir kez koşulacak ve **henüz koşulmadı**: 2006-2015'in ve GRACE-A'nın hiçbir puanına bakılmadı. Kurallar o koşudan önce sabitlenmeli. Pilotun zaten gördüğü 24 CHAMP kümesinde yapılan denemeye aşağıda "keşif" deniyor. "Uydurma dünya": aynı gerçek fırtınalar, yörüngeler ve güneş rüzgarı, ama yoğunluk yanıtı bilinen bir yasadan. Her sayının betiği ve çıktısı `kanit/` altında.

**Karar istenenler:** üç kural değişikliği, üç yeni soru, bir okuma kuralı, bir ara sonucun adı, dört tanım.

| Kısaltma | Model (hepsi ridge, fırtınalar bölünmeden çapraz doğrulama) |
| --- | --- |
| B3 | Taban: alçak enlemin son dört geçişi, L1 güneş rüzgarı, indeksler, geometri |
| M | B3 + son dört kuzey ve son dört güney kutup geçişi |
| B3c, Mc | İkisine de, o sekiz kutup geçişinin hemen önündeki orta enlem parçaları (40-55°) ve dört sürücünün eğrilebilen terimleri eklenmiş hali |
| B3g, Mg | Üstüne AE, AL, PC ve modellenmiş kutup ısıtması |

Kazanç = öngörü hatasındaki (RMSE, ln yoğunluk) göreli azalma. **H1:** M, B3'ü geçiyor mu. **H1b:** kazanç kutba özgü mü.

## Üç kural değişikliği

**1. H1b'nin kontrolü (madde 15).** *Sürüm 1:* M, tek bir orta enlem değeri eklenmiş iki tabanı da geçmeli. *Sorun:* M sekiz kutup değeri alıyor, kontroller bir. Orta enlem aynı bilgiyi taşısa bile M, sentetik denemelerin 40'ta 40'ında ikisini de geçiyor; kural yanlışlıkla "kutba özgü" diyor. *Öneri:* tek ve tam kontrol. H1b kabul: Mc, B3c'yi ≥ %3 geçer, %95 alt sınır > 0, permütasyon p < 0,05. Aynı denemede yanlış kabul 40'ta 0, işaret gerçekten kutba özgüyken kabul 40'ta 40.

**2. Permütasyon (madde 8).** *Sürüm 1:* metin kutup bloğunun fırtınalar arasında karışacağını söylüyor, kod tek tek satırları karıştırıyor. *Sorun:* bir fırtınanın yüzlerce satırı bağımsız değil; sıfır dağılımı yaklaşık on kat dar, %5'lik test %9,5 yanılıyor. *Öneri:* bir kümenin kutup dizisi bütün olarak, aynı sınıftan başka bir kümeninkiyle yer değiştirir. Yanlış pozitif %6,5 (± 1,7).

**3. "L1 verisi var" ölçütü (madde 14).** *Sürüm 1:* `solar_wind_available` bayrağı. *Sorun:* bayrak her satırda 1. *Öneri:* son 6 saatin en az yarısında ölçülmüş birleşme alanı (`drv_em_valid_6h ≥ 0,5`).

## Üç yeni soru ve okuma kuralı

H1 ve H1b "ne kadar" diye soruyor; kazancın nereden geldiğini söylemiyorlar. Hiçbir şeyin taşınmadığı uydurma dünyalarda da ikisi geçebiliyor: kutup, L1'in kaçırdığı enerjiyi alçak enlemden önce gösteriyor. Eklenecek üç soru H1 ve H1b kararını değiştirmez, hangi cümlenin yazılabileceğini belirler.

| Soru | Ölçü | "Evet" | Keşif |
| --- | --- | --- | --- |
| **3.** Kutup önden mi gidiyor? | Mc / B3c kazancının süreyle büyümesi: 150-195 dk eksi 60-105 dk; kutuptan ekvatora eksi ekvatordan kutba | %95 aralık sıfırın üstünde | +4,3 puan [+1,6, +6,6]: evet |
| **4.** Atmosfer mi, alet mi? | Öteki uydunun kutup geçişleriyle kazanç (Mo / B3c) | %95 aralık sıfırın üstünde | Bakılmadı |
| **5.** Kutup yalnız L1'in kaçırdığı enerjiyi mi erken gösteriyor? | Enerji ölçüleri tabandayken H1b kazancından kalan pay: (Mg / B3g) ÷ (Mc / B3c) | %95 aralık üçte ikinin üstünde | %87 [62, 110]: sınırda, karar verilemedi |

**Okuma kuralı.** "Kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor" cümlesi ancak H1b, 3. ve 5. soru birlikte "evet" ise yazılır (H1b'de "küçük bir pay" da yeter). "Kutuptan yola çıkıyor" hiçbir durumda yazılmaz.

**Kural sınandı** (`19`):

| Uydurma dünya | Üçü birlikte "evet", 24 küme | 103 küme |
| --- | --- | --- |
| Hiçbir şey taşınmıyor; L1 ölçüldüğü kadar yanılıyor | %0 | %0 |
| Aynısının en güçlüsü: kutup enerjiyi erken gösteriyor | %0 | %0 |
| Bozulmanın onda dördü 130-170 dk sonra alçak enlemde | %58 | %98 |

En güçlü rakipte H1b tek başına, küçük pay da sayılınca, 24 kümede %48, 103 kümede %98 "evet" diyor; kural bu yüzden üçünü birden istiyor. Ayarları elle seçilmemiş, rastgele 478 dünyada kural 58 kez "evet" dedi; 56'sında kutup gerçekten en az bir buçuk saat öndeydi.

## Keşif ne dedi

CHAMP, 24 küme, 17 081 örnek (`18`): H1 **+%10,7 [+7,5, +14,4]**, H1b **+%3,5 [+2,1, +4,7]**, ikisinde p = 0,001. İkisi de ölçütü sağlıyor; H1b kıl payı. H1'in üçte birini tek fırtına taşıyor (Ekim 2003; onsuz +%7,2). 29 Aralık'ta H1b +%2,9'du: sürücülerdeki üç kod-plan uyuşmazlığı düzelince değişti (aşağıda).

**Ara sonucun adı.** Gerçek pay %3 dolayındaysa kural 103 kümeyle de %50 olasılıkla "desteklendi" der; yazı tura. Öneri: %3 eşiği kalsın, ama nokta tahmini %3'ün altında, alt sınır %1'in üstünde ve p < 0,05 ise "kutba özgü, küçük bir pay var" yazılsın. %1 sınırı: hiçbir şeyin taşınmadığı, L1'in ölçüldüğü kadar yanıldığı dünyada alt uç, ana analiz boyutundaki 300 denemenin hiçbirinde %0,6'yı geçmedi. Bu tanım keşiften sonra yazıldı; o yüzden ana koşuda pilotun görmediği kümelerin sonucu ayrıca verilir.

## Sürüm 1'de tanımsız kalan dört şey

- **Fırtına penceresi:** rahatsızlıktan, min(ICME sonu + 24 sa, sonraki rahatsızlık) anına. Her öngörü anı, penceresi onu içeren tek fırtınanındır; kümenin son fırtınasında çalışma pencereyle biter.
- **En az satır:** uydu × küme başına 100. Kümeler eşit ağırlıklı; birkaç satırlık küme yüzlerce satırlıkla aynı oyu almamalı.
- **H4'ün rakibi:** sürücü modeli D fırtına öncesi seviyeyi bilmiyor, B3 biliyor. Db = D + fırtına öncesi alçak enlem ortalaması; H4 Db'ye karşı okunur (keşifte +%51 [+44, +57]).
- **Sürücülerdeki boşluk:** anlık değer son 30 dakikanın ortalaması; hafıza sütunları var olan dakikalardan; son şoktan beri geçen süre 48 saatte durur. Kural kutupsuz modellerin hatasıyla seçildi, kazanca bakılarak değil (`kanit/bosluk_kurali_2026-12-30.py`).

## Metin doğruydu, kod uymuyordu (düzeltildi)

- **Madde 5** yalnız t0'da bilinenleri ve SYM-H'siz katmanı istiyor. Pilotta altı SYM-H sütunu ve t0'dan sonrasını gören üç sütun vardı.
- **Şok saati** 48 saatte durmuyordu; **anlık güneş rüzgarı** tek dakikaydı ve boşsa satır eğitim ortalamasıyla dolduruluyordu; ters yöndeki deney sürücüleri 25 dakikaya kadar bayat alıyordu. 30 Aralık'ta, bütün hesabın ham dosyalardan ikinci bir elden yazılmasıyla bulundu; iki hesap şimdi tutuyor (`18`).
- **Yinelenen örnekler:** pilotta 20 525 satırın 501'i iki kez kurulmuştu. Ekimdeki +%6,0 bu yüzden alıntılanmaz.
- **Kyoto Dst** yalnız 2001-2005 için inmişti; 2006-2015 indirilmeli.

## Değişmeyenler

Havuz kuralları, eşit ağırlık, 60-270 dk, ridge, 10 × 5 kat, 57 saat, tohumlar, ≥ %3, H1 kuralı, yüzdelik bootstrap. 103 kümeyle %95'lik aralık gerçeği %92-97 içeriyor; kararı veren alt uç H1 ve H1b'de en çok %3 yanılıyor (olması gereken %2,5).

## Onay

- [ ] Ayberk: üç değişiklik, üç yeni soru, okuma kuralı, ara sonucun adı, dört tanım.
- [ ] Danışman. Sürüm 1'de kalınırsa `configs/main.toml` içinde `s2` yazan satırlar geri alınır; madde 15 ve 8'in zayıflığı metinde söylenir.
- [ ] Sonra `git tag on-kayit-v2`, `ana_analiz.py onkontrol` ve tek koşu: `ana_analiz.py kos`. Bitmiş bir ana koşu varsa `kos` ikinci kez başlamaz.

Onaydan önce koşulabilen tek ana analiz **kör prova**dır (`20`): gerçek fırtınalar ve yörüngeler, uydurma yoğunluk. Ölçülmüş yoğunluğa bakmaz, ön kaydı etkilemez.

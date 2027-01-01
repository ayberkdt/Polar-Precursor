# Eldeki sayılar: ölçümün erimi

**Keşif.** Gerçek veri: CHAMP, 2001-2005 pilotunun gördüğü 30 fırtına, her biri 60 saat, toplam 13.439 yay. Kovaryansın biçimi aynı fırtınalarda seçildi; bu sayılar bir hipotezi doğrulamaz. Çıktılar: [NRLMSIS 2.1](kanit/erim_kesif_msis_2027-01-01.md), [JB2008](kanit/erim_kesif_jb2008_2027-01-01.md), [60 derecenin altı](kanit/erim_kesif_msis_60_2027-01-01.md), [yere bağlı çerçeve](kanit/erim_kesif_msis_yer_2027-01-01.md).

| Beklenen yoğunluk | Bütün kürede aynı olan pay | Onun ömrü (saat) | Bölgesel payın ömrü (saat) | Genişliği (derece) |
| --- | --- | --- | --- | --- |
| NRLMSIS 2.1 | %70 | 98 [50, 192] | 2,3 [1,8, 3,1] | 36 [28, 45] |
| JB2008 | %67 | 15 [8, 30] | 1,9 [1,4, 2,5] | 40 [29, 56] |
| NRLMSIS 2.1, kutup yayları olmadan | %80 | 92 [50, 172] | 3,0 [1,9, 4,9] | 35 [24, 51] |

Köşeli ayraçlar %95 aralık. Üç satır aynı fırtınalardan gelir, birbirini doğrulamaz. Olay 60 saat olduğu için 60 saatten uzun ömürler "günler" diye okunmalıdır.

**Ne görünüyor**

1. Modelin fırtınadaki hatasının yaklaşık üçte ikisi bütün kürede aynıdır. Onu tek bir uydu da görür. Ne kadar sürdüğü modele bağlıdır: NRLMSIS'te günler, JB2008'de yarım günden biraz uzun.
2. Kalan bölgesel hata iki üç saatte ve 35-40 derecede söner. Alçak enlemde 36 derece, 2,4 saat yerel saat eder. Bu iki sayı denenen iki modelde hemen hemen aynıdır.
3. Bölgesel hata yerel saati izler, coğrafi boylamı değil. Aynı ölçümler yere bağlı uzaklıkla uydurulunca log olabilirlik 12.637'den 12.099'a düşüyor ([çıktı](kanit/kovaryans_bicimleri_cikti_2027-01-01.txt)). Takımyıldızı yerel saat düzlemlerine bölerek düşünmek bu yüzden doğru çerçevedir.
4. Yörüngenin bir yarısı ötekinden tahmin edildiğinde hata, taze veriyle %38 [29, 47], üç saatlik veriyle %33 [22, 42] azalıyor (NRLMSIS 2.1). JB2008'de %32 [21, 42] ve %15 [2, 26].

**Bunun anlamı, kovaryans doğruysa** (yoğunluk hatası, yüzde; NRLMSIS 2.1):

| Ölçen düzlem | Taze veri | 1,5 saatlik | 3 saatlik | 12 saatlik |
| --- | --- | --- | --- | --- |
| hiç | 20,9 | 20,9 | 20,9 | 20,9 |
| 1 | 10,6 | 11,7 | 12,3 | 14,2 |
| 2 | 9,5 | 11,0 | 11,8 | 13,9 |
| 6 | 8,0 | 10,4 | 11,3 | 13,6 |
| her yer bilinse | 0 | 8,7 | 10,2 | 12,6 |

Altı düzlemin verisi 1,9 saat gecikirse (JB2008'de 1,0 saat), taze veri indiren tek düzlemden iyi değildir.

**Ne gösterilmedi**

- Çizelge sınanmadı. Saklanan yarının hatası söz verilenin 1,03 ile 1,11 katı; aralıklar 0,9-1,1 bandına sığmıyor, yanıt **karar yok**.
- Tek uydu var. Aletin ve rüzgârın yörünge boyunca değişen hatası bölgesel paydan ayrılamaz. Kutup yayları çıkınca bölgesel varyansın %41 azalması bunun bir payı olabileceğini söylüyor.
- Güçlü ve zayıf fırtınalar arasında fark için **karar yok**: 14 ve 16 fırtına yetmiyor.
- "Hatanın çoğu küreseldir" yeni değildir; HASDM yirmi yıldır bununla çalışır ([önceki işler](PRIOR_ART.md)). Yeni olabilecek olan, ömür ve genişliğin sayısı ile düzlem-gecikme terazisidir.

# Protokol taslağı: ölçümün erimi

Durum: **taslak**. Kayıt etiketi `erim-v1` atılana kadar yalnız [açık fırtınalara](acik_firtinalar.csv) ve yalnız CHAMP'e bakılır. GRACE-A, GRACE-FO ve 2006'dan sonraki CHAMP, kutup hattının ana koşusunun kapalı verisidir; o koşu bitmeden burada da açılmaz. Swarm'ın bütün yoğunlukları da kapalıdır: bu hattın sınaması onlardır.

## Tanımlar

- **Sapma**: `ln(ölçülen / beklenen)`. Beklenen yoğunluk NRLMSIS 2.1 (fırtına kipi) ya da JB2008'den gelir; ikisi de sonradan kesinleşmiş indekslerle sürülür. Geriye kalan, hiçbir indeksin söylemediği ve yalnız ölçümün söyleyebileceği şeydir.
- **Yay**: 30 derecelik enlem kuşağının ortalaması, kuzeye ve güneye gidişte ayrı; yörüngenin on ikide biri.
- **Uzaklık**: Güneş'le dönen çerçevede büyük daire açısı. Aynı enlem ve aynı yerel saat, aynı yerdir. Yere bağlı çerçeve açık fırtınalarda denendi ve çok daha kötü uydu (log olabilirlik 12.099'a karşı 12.637).
- **Olay**: kümenin ilk bozulmasından başlayarak 60 saat. Olaylar birbirinden bağımsız sayılır.
- Bütün olayların ortak ortalaması çıkarılır.

## Kovaryans

```text
küre · e^(−Δt/T_küre) + (bölge · e^(−Δt/T) + desen) · e^(−açı/L) + uydunun kendisi + gürültü
```

Hangi parçaların gerektiği açık fırtınalarda, 1 Ocak 2027'de seçildi ve burada sabittir. Karşılaştırılan biçimler ve log olabilirlikleri: olay boyunca sabit küre ve sönen bölge 12355; aynısı ve desen 12441; sönen küre, sönen bölge ve desen 12637 ([çıktı](kanit/kovaryans_bicimleri_cikti_2027-01-01.txt), [betik](kanit/kovaryans_bicimleri_2027-01-01.py)). Bu bir keşif kararıdır; sınaması aşağıdaki üçüncü sorudur.

## Sorular ve yanıt kuralı

1. Sapmanın ne kadarı bütün kürede aynıdır ve ne kadar sürer? Kalanı kaç saatte ve kaç derecede söner? Yanıt sayıdır, aralığıyla verilir.
2. Güçlü fırtınalarda ömür ve genişlik farklı mı? Oranın aralığı 0,8-1,25 dışındaysa farklı, içindeyse aynı, kalanı "karar yok".
3. Saklanan uydunun hatası, kovaryansın söz verdiği hataya uyuyor mu? Oranın aralığı 0,9-1,1 içindeyse **çizelge kullanılabilir**, dışındaysa kullanılamaz, kalanı "karar yok".

Düzlem ve gecikme çizelgesi ancak üçüncü soru "kullanılabilir" derse sonuç olarak yazılır.

Keşifte tek uydu olduğu için iki uydunun yerini CHAMP'in yörüngesinin iki yarısı tutar: aralarında 12 saat yerel saat vardır. Aletin iki yarıda ortak olan hatası bu düzende bölgesel paya yazılır.

## Kayıtlı sınama (kayıttan sonra)

| Adım | Veri | Ne sınanır |
| --- | --- | --- |
| A | CHAMP ve GRACE-A, aynı fırtınalar, 2002-2010; kutup hattının ana koşusu bittikten sonra | CHAMP'te bulunan sayılarla, yeniden uydurmadan, birinden ötekine tahmin |
| B | Swarm A, B ve C, 2014 ve sonrası | Aynısı; A/C ile B'nin düzlemleri yıllar içinde birbirinden uzaklaşır, bu uzaklık sorunun kendisidir |

Önceden yazılan beklenti: bölgesel payın ömrü 1,4-4,9 saat, genişliği 24-56 derece (üç keşfin aralıklarının birleşimi).

## Düzenin gücü

[Uydurma dünyalar](kanit/erim_dunyalar_cikti_2027-01-01.txt), her biri 30 olay, 24 saat, iki uydu:

- Yasanın doğru olduğu 40 dünyada sekiz sayının ortancası konan değere %8'den yakın; %95 aralıklar gerçek değeri dünyaların %90 ile %100'ünde kapsıyor. Üçüncü soru 40 dünyanın 40'ında "kullanılabilir" diyor.
- Kovaryansın bilmediği bir şeyin olduğu 40 dünyada (olayın ikinci yarısında sapmalar iki katı) üçüncü soru 35'inde "söz verilenden büyük", 5'inde "karar yok" diyor; hiçbirinde "kullanılabilir" demiyor. Ömür ve genişlik bu dünyalarda da doğru yere yakın çıkıyor (2,7 saat ve 35 derece; konan 2,5 ve 35).

## Kayıttan önce yapılacaklar

1. Matsuo 2012 ve Swarm DISC 2023 okunacak.
2. Swarm dosyasının biçimi bir örnekle görülecek.
3. Danışmanla bu belge okunup etiket atılacak.

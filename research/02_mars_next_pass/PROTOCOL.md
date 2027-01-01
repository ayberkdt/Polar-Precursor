# Protokol taslağı: Mars'ta bir sonraki geçiş

Durum: **taslak**. Kayıt etiketi `mars-gecis-v1` atılana kadar açık dönem dışındaki hiçbir yoğunluğa bakılmaz; betikte onu okuyan komut yoktur.

## Veri

- MAVEN yerinde ölçüm kayıtları, `MVN_INSITU_KP-4SEC`, NASA CDAWeb (HAPI). NGIMS: CO2, O, N2, CO, Ar. Kütle yoğunluğu bu beşinin toplamıdır; biri eksikse o satır eksiktir.
- Üst sınır olan (hassasiyet −1), güvenilmez ya da dışarı çıkarken ölçülen (kalite `UR`, `OV`, `OU`, `NOV`, `NOU`) ve sıfırdan büyük olmayan değerler eksik sayılır.
- Yalnız geçişin **iniş kolu**. Çıkışta cihazın duvarına yapışan gaz ölçüme karışır.
- Geçişin yoğunluğu tek yükseklikte okunur: 50 km'lik pencerede ln yoğunluğa parabol, en az 6 nokta, pencerenin ortasında değer. Dışına uzatma yapılmaz; araç o yüksekliğe inmediyse geçiş eksiktir.
- Yükseklik: 220 km **önerilir**. 2020'de aracın en alçak noktası yükseltildi. Kesin sayı yalnız geçişlerin geometrisine bakılarak seçilir (`mars_gecis.py geometri`).

## Açık ve kapalı dönem

- Açık: kaydın başından 31 Aralık 2016'ya kadar. Keşif burada yapılır, yükseklik burada seçilir.
- Kapalı: 2017'den kaydın sonuna kadar. 2018 toz fırtınası kapalı dönemdedir.
- Dış sınama: MGS, Odyssey ve MRO'nun frenleme geçişleri. Modeller orada yeniden öğrenilmez.

## Tahmin

- Tahmin, bir geçiş bittiğinde verilir; hedef bir sonraki geçiş ya da en az 1, 3, 10, 30 sol sonraki ilk geçiştir.
- Bloklar 60 sol, aralarında 10 sol boşluk. Bir blok yalnız öteki bloklarda öğrenen modelle tahmin edilir (10 dış, 5 iç kat, ridge).
- Hafıza: son 6 geçiş tek tek, son 2 ve 8 solun ortalaması. Dalgalar: son 24 geçişten bir, iki ve üç tepeli dalgaların kestirimi, hedefin boylamında.
- Hiçbir sütun tahmin anından sonra ölçülmüş bir şey içermez; testler t0'dan sonraki her şeyi bozarak bunu sınar.

## Yanıt kuralı

Ölçü: ln yoğunluk hatasının (RMSE, bloklar eşit ağırlıkta) göreli azalması. Aralık blokları yeniden örnekler (10.000 kez).

| Yanıt | Koşul |
| --- | --- |
| evet | kazanç en az %3, aralığın tamamı sıfırın üstünde, p < 0,05 |
| hayır | aralık %3'ün altında biter |
| karar yok | kalanlar |

Soru 1, 3: bütün ufuklar birlikte. Soru 2: ilk üç ufuk. Soru 4: yalnız 3 ve 10 sol; toz ancak o ufuklarda haber olabilir (bir sonraki geçişi son geçişler zaten bilir, 30 sol sonrası için bugünün tozu eskir). Soru 5: bir sonraki geçiş. Beş sorunun p değerleri Holm ile ayrıca düzeltilir.

## Bu düzenin gücü

Uydurma dünyalarda, dünya başına 1300 sol, 60 tekrar ([çıktı](kanit/mars_dunyalar_cikti_2027-01-01.txt)):

- Hiçbir şeyin olmadığı dünyada 1-4. sorular 240 yanıtın hiçbirinde "evet" çıkmadı.
- %4,8'lik bir dalga etkisi 60 dünyanın %93'ünde bulundu.
- **4. soru zayıf.** Tozun 10 sol önden gittiği güçlü bir dünyada bile yanıt yalnız %42 oranında "evet" oldu. Yanıtı birkaç toz fırtınası belirler; tek başına makale taşımaz.

## Düşürecek sonuç

Keşifte birinci sorunun kazancı bir sonraki geçişte bile %3'ün altında kalırsa hat kapanır.

## Kayıttan önce yapılacaklar

1. Gerçek bir dosyayı okuyucudan geçirmek ve sütun adlarını doğrulamak.
2. Yüksekliği geometriye bakarak sabitlemek.
3. Toz dizisinin dosyasını görmek. Biçimi görülmeden okuyucusu yazılmaz; o güne kadar 4. soru sorulmaz.
4. Tolson ve Prince 2011 ile Dasyam 2026'yı okumak.
5. Danışmanla bu belgeyi okuyup etiketi atmak.

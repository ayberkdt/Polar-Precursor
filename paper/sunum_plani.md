# EGU sunumu: poster ya da PICO

Özet kabul edilince kullanılacak. Pano ölçüsü ve PICO kuralları kabul e-postasında gelir; o gelmeden sayfa boyutu seçme.

## Tek cümle

Panonun üstünde tek bir cevap cümlesi olur. Hangisi olacağını ana koşu belirler; cümleyi sen yazarsın.

| `kos` sonucu | Cümlenin konusu |
| --- | --- |
| H1 ve H1b (Mc–B3c) geçti | Kutup geçişleri alçak enlem öngörüsüne sürücülerde ve öteki enlemlerde olmayan bir bilgi katıyor |
| H1 geçti, H1b geçmedi (keşif burada) | Kazanç hangi enlemden geliyor ve ne kadar önceden (`fig17`); çoğu fazladan ölçümden (`added.csv`), öncül arayan çalışmalar için uyarı |
| H1 geçmedi | Uydunun kendi geçmişi yeterli; kaç dakikaya kadar |

Üç sonucun üçü de sunulabilir. Panoyu sonuca göre değil, soruya göre kur.

## Sıra

| # | Soru | Şekil |
| --- | --- | --- |
| 1 | Fırtınada önce neresi yanıt veriyor? | `fig01_mean_storm` |
| 2 | Kutup geçişi öngörüyü iyileştiriyor mu? | `fig02_one_storm`, `fig05_lead_time` |
| 3 | Kutba özgü mü, yoksa modelin eksiği mi? | `fig04_added_value` |
| 4 | Hangi enlem, ne kadar önceden haber veriyor? | `fig17_latitudes` (posterin merkezi), yanında `fig16_direction` |
| 5 | Yayımlanmış modellere göre neredeyiz, tepede ve bütün geçişlerde? | `fig19_beside_published` |
| 6 | Veri geç gelirse ne kalıyor, kaç metre eder? | `fig06_latency`, `fig11_along_track` |
| 7 | Başka türlü yapsaydık sonuç değişir miydi? | `fig09_choices` (küçük) |

Dış sınama koşulduysa (`plans/22`) 7'nin yerine `fig18_new_cycle`: eski fırtınalardan öğrenen modeller 2021-2026 fırtınalarında, Mayıs 2024 dahil.

Yedekte: `fig03_models`, `fig08_conditions`, `fig15_satellites`, `fig07_travel_time`, `fig10_null`, `fig12`–`fig14`.

PICO ise 1-4 ve 6 kalır; her ekranda bir şekil. 1-4 arasındaki sorular `plans/19`'dakilerle aynı sırada.

## Sorulacak sorular

| Soru | Dayanak |
| --- | --- |
| Kutup zaten aynı sürücüye yanıt veriyor, yeni bilgi nerede? | B3c→Mc ve B3x→Mx satırları, `added.csv` |
| Neden 63°? Aurora fırtınada daha aşağıda | 55-63° kuşağı aynı haberi taşıyor; "kutba özgü" burada 55°'nin altında olmayan demek (`plans/19`, `latitudes.csv`) |
| Her ek ölçüm öngörüyü iyileştirmez mi? | Hayır: tam kontrolün üstüne aynı sayıda geçiş 30-40°'den eklenince kazanç yok (`kanit/kontrol_gecmisi_2026-12-30.py`) |
| L1 hatası olabilir mi: kutup, sizin sürücülerinizin kaçırdığını mı gösteriyor? | En ciddi rakip; ölçerek sınandı. L1'in hatası bir saatlik ortalamada tipik 1,5 kat. O hatayla, ana analiz boyutunda, okuma kuralı hiçbir şey taşınmayan iki dünyada 600 denemenin hiçbirinde yanılmadı, bozulma taşınırken %91-97 buldu (`plans/21`). Ana koşuda 5. soru: enerji ölçüleri tabandayken kalan pay, `remaining.csv` |
| L1 bunu yarım saat ile bir saat önceden zaten bilmiyor muydu? | Bütün modeller L1'in ölçtüğü ama henüz varmamış rüzgarı da bilince yanıtlar kalıyor mu: `l1_lead.csv`. Keşifte kalıyor (`plans/18`) |
| Fırtınanın tepesini de daha iyi mi öngörüyorsunuz? | Keşifte hayır: en yüksek geçişte Liu ve ark. 2010'un ayarlanmış formülü bizim kadar iyi, `engineering.csv` |
| Kutupta gördüğünüz yoğunluk mu, rüzgar mı? | Ayıramıyoruz: ivmeölçer iz boyunca 500 m/s'yi %13 yoğunluk gibi görür. Öngörünün değerini etkilemez, yorumu etkiler (`plans/18`, "Sınırlar") |
| Öngörüye gelecekten bilgi sızmış olabilir mi? | 102 kümede öngörü anından sonraki bütün ölçümler bozuldu, hiçbir girdi değişmedi (`plans/20`) |
| Dalgayı gördünüz mü, hızı ne? | Hayır. `fig16` kutbun önde olduğunu söyler, neyin yayıldığını söylemez; gecikme eğrisi hız ölçümü değil (`plans/19`) |
| Bu ivmeölçerin kayması olabilir mi? | Öteki uydunun kutup geçişleri, `cross_satellite.csv` |
| Neden NRLMSIS referans? Wang ve ark. 2026 DTM2020 ve JB2008'i öneriyor | Referans yalnız irtifa ve yerel zamanı kaldırıyor (`plans/03`); JB2008 ayrıca karşılaştırıldı, `models.csv` |
| Gerçek zamanda yapılabilir mi? | Hayır, geriye dönük; gecikme eğrisi `latency.csv` |
| Fırtına sayısı yeterli mi? | `power.csv` |
| Mayıs 2024'te ne yapıyor? | Dış sınama koşulduysa `storms.csv`: o fırtınayı hiç görmemiş modellerin kazancı. Koşulmadıysa: bakılmadı, kuralları yazıldı (`plans/22`) |
| Analizi sonucu görünce mi seçtiniz? | Ön kayıt etiketi, `choices_summary.csv`, `plans/17` |
| Kodda hata olmadığını nereden biliyorsunuz? | Bütün hesap ham dosyalardan ikinci kez, projenin kodu olmadan yapıldı; satırlar ve yanıtlar tutuyor (`plans/18`, "30 Aralık düzeltmesi") |

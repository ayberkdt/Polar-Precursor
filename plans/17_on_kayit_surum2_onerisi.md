# 17 — Ön kayıt sürüm 2 önerisi (danışmana, tek sayfa)

Öneri: 28 Aralık 2026, akşam sürümü: madde 15'in kontrolü genişledi (B3m yerine B3c), öğleden sonraki sürümü kullanma. **Yürürlükte değil**; sürüm 1 (`15`) 30 Kasım 2026 metniyle duruyor. Ana analiz koşulmadı: 2006-2015 ve GRACE-A puanlarına bakılmadan öneriliyor. Pilotun 30 kümesine (CHAMP 2001-2005) bakılmıştı. Her sayının betiği ve çıktısı `kanit/` altında.

## Değişmesi önerilen üç karar

| Madde | Sürüm 1 | Sorun | Sürüm 2 önerisi |
| --- | --- | --- | --- |
| **15** H1b: kazanç kutba özgü mü | M, B3t ve B3t2 kontrollerini geçmeli; ikisi de tek bir orta enlem değeri ekliyor | (a) M sekiz kutup değeri alıyor, kontroller bir. Orta enlem **aynı** bilgiyi taşısa bile M sentetik denemelerin 40'ta 40'ında ikisini de geçiyor (+%5,1 ve +%4,9) ve kural yanlışlıkla "kutba özgü" diyor. (b) M, kutuptan hiçbir şey gelmediğinde de B3'ü geçiyor: ana analiz boyutundaki iki sentetik dünyada +%2,3 ve +%2,1, aralıkları sıfırın üstünde. B3'ün kusurlu modellediği yanıt kutupta ölçülmüş oluyor (`18`) | Tek ve tam kontrol. **B3c** = B3 + M'nin sekiz kutup geçişinin hemen önündeki sekiz orta enlem parçası + dört sürücünün eğrilebilen terimleri (16 sütun, sabitleri belli; `design/expansion.py`). **H1b kabul: B3c'ye kutup bloğu eklemek (Mc) ≥ %3 kazandırır, %95 alt sınır > 0, permütasyon p < 0,05.** (a) denemesinde yanlış kabul 40'ta 0, işaret gerçekten kutba özgüyken kabul 40'ta 40; (b) türü 13 dünyada kontrole karşı kazanç en çok +%1,3, yanlış kabul 0; kutbun kendi değişkenliğinin dörtte biri alçak enleme inen, ana analiz boyutundaki dünyada +%4,9 [+4,0, +5,9], kabul |
| **8** Permütasyon | Metin: kutup bloğu "fırtınalar arasında" karışır. Kod: tek tek satırları karıştırıyor | Bir fırtınanın yüzlerce satırı bağımsız değil: sıfır dağılımı yaklaşık on kat dar, %5'lik test kutup hiçbir şey taşımıyorken %9,5 (± 2,1) "etki var" diyor. H1 kararını tek başına değiştirmez (≥ %3 ve aralık şartı var), ama yazılan p yanlış olur | Bir kümenin kutup dizisi **bütün olarak** aynı sınıftan, aynı uydunun gördüğü başka bir kümeninkiyle yer değiştirir; iki uydulu kümede ikisi birlikte. Yanlış pozitif %6,5 (± 1,7) |
| **14** "L1 var" ölçütü | `solar_wind_available` bayrağı | Bayrak OMNI'nin her satırında 1; doldurulmuş saatleri ayırmıyor | Son 6 saatin en az yarısında ölçülmüş Em (`drv_em_valid_6h ≥ 0,5`) |

H1 (M, B3'e karşı) değişmiyor ama tek başına yalnız "kutup geçişi doğrusal modelin hatasını azaltır" der. "Kutuptan bilgi geliyor" cümlesi H1b'ye bağlı.

## Sürüm 1'de tanımsız kalan üç şey

- **Fırtına penceresi:** rahatsızlıktan, min(ICME sonu + 24 sa, sonraki rahatsızlık) anına (kodun kullandığı).
- **En az satır:** uydu × küme başına 100. Kümeler eşit ağırlıklı; birkaç satırlık küme yüzlerce satırlıkla aynı oyu almamalı. Kaç küme düşeceği puanlara bakılmadan sayılır (`ana_analiz.py havuz`).
- **H4'ün rakibi:** D fırtına öncesi seviyeyi bilmiyor, B3 biliyor. Db = D + fırtına öncesi alçak enlem ortalaması; H4 Db'ye karşı okunur. Sentetik provada D'ye karşı +%40,2 olan kazanç Db'ye karşı +%8,7. Pilotun +%56'sı o yüzden alıntılanmaz.

## Metin doğruydu, kod uymuyordu (düzeltildi)

- **Madde 5** yalnız t0'da bilinenleri ve SYM-H'siz katmanı istiyor; "pilot bu katmanla koştu" cümlesi yanlış. Pilotun B3 ve M'sinde altı SYM-H sütunu ve t0'dan sonrasını gören üç sütun vardı (içinde bulunulan 3 saatin Kp'si, o günün Ap'si, ortalanmış 81 günlük F10.7). İkisinde de olduğu için M-B3 farkını tek başına yaratmaz; mutlak beceriyi ve "öngörü" sözünü etkiler.
- **Kyoto Dst** yalnız 2001-2005 için inmişti; kod sonraki fırtınalara dosyanın son değerini verecekti. 2006-2015 indirilmeli.

## Rapora eklenenler ve değişmeyenler

Eklenen: pilotun görmediği kümelerde aynı karşılaştırma (havuzda pilotun gördüğü 24 küme var), her fırtına tek tek çıkarılınca kazancın aralığı, uydu başına sonuç; kontrolün iki parçası ayrı ayrı (B3m → Mm, B3n → Mn), kazancı hangisinin götürdüğünü söylemek için; H1'in ikinci bir çapraz doğrulama koduyla tekrarı. Karar kuralına girmeyen bütün karşılaştırmalar `18`'de, "ikincil" etiketiyle.

Değişmeyen: havuz kuralları, eşit ağırlık, 60-270 dk, ridge, 10 × 5 kat, 57 sa, tohumlar, ≥ %3, H1 kuralı, yüzdelik bootstrap. Aralık sınandı: pilotunki kadar yayılan sentetik fırtınalarda %95 aralık gerçeği 103 kümede %94,3, 30 kümede %90,8 içeriyor.

## Onay

- [ ] Ayberk: üç değişiklik, üç tanım.
- [ ] Danışman. Sürüm 1'de kalınırsa `configs/main.toml` içinde `s2` yazan satırlar geri alınır; madde 15 ve 8'in zayıflığı metinde söylenir.
- [ ] Sonra, indirme kaydı dahil her şey commit edilmişken, `git tag on-kayit-v2` ve tek koşu: `scripts/ana_analiz.py kos`.

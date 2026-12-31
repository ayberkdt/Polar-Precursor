# 22 — Dış sınama: eski fırtınalardan öğren, yeni güneş çevriminde dene

31 Aralık 2026. **Öneri, danışman onayı bekliyor.** Ana analizden (`15`, `17`) sonra koşulur; ondan hiçbir şey değiştirmez, ona hiçbir şey katmaz. Bu belge yazılırken GRACE-FO'nun hiçbir dosyası açılmadı; bakılan yalnız ESA sunucusundaki adlar ve boylar. Danışmana üç soru var, en sonda.

## Neden

Ana analiz her fırtınayı, onu görmemiş bir modelle öngörüyor. İki şeyi yine de sınayamıyor:

- **Kuralları.** Sorular, ölçüler ve kontroller pilotun fırtınalarına bakılırken biçim aldı; o fırtınalar ana havuzun içinde.
- **Zamanı ve aleti.** Öğrenilen ve öngörülen fırtınalar aynı on beş yıldan ve aynı iki uydudan.

2001-2015'te kurulan ilişki gerçekse, 2021'den sonraki fırtınalarda ve 2018'de fırlatılmış bir uyduda da tutmalı. GRACE-FO buna uygun: GRACE-A'nınkine yakın yörünge, aynı tür ivmeölçer, aynı ekibin yoğunluk ürünü. Önünde de Mayıs 2024 dahil yeni çevrimin bütün fırtınaları var.

## Ne sınanıyor

| Ne | Nasıl |
| --- | --- |
| Fırtınalar | Richardson-Cane listesi, 1 Ocak 2021 - 30 Nisan 2026 (sunucudaki son gün), küme sınıfı orta ve üstü, ana analizin havuz kuralları. Listede Dst'si −50 nT ve altında 43 küme var, altısı −200'ün altında: 10 May 2024 (−406), 6 Eki 2024 (−333), 19 Oca 2026 (−236), 7 Kas 2025 (−217), Nisan 2023 (−213), 31 Ara 2024 (−212). Havuzda 40 dolayında küme beklenir (`kanit/dis_sinama_firtinalari_2026-12-31.py`) |
| Dışarıda kalan | 2018-2020: güneş minimumunda 500 km'deki yoğunluk aletin gürültüsü içinde. GRACE-A'nın 2007-2009'u da bu yüzden dışarıda |
| Modeller | Uydu başına bir kez, **yalnız ana koşunun fırtınalarıyla** uydurulur. Cezalar, ortalamalar ve ölçekler de oradan gelir. Yeni fırtınalardan hiçbir şey öğrenilmez |
| Karar veren | GRACE-A'dan öğrenen modeller (ana havuzda 89 küme, benzer yörünge), düzeyden bağımsız halleriyle; aşağıda |
| Yanında | CHAMP'ten öğrenenler (80-180 km alçakta uçtu); ana koşunun modelleri olduğu gibi; kayıtlı analizin aynısı yalnız yeni fırtınalarla. Sonuncusu, sabit modeller tutmazsa suçun ilişkide mi modellerde mi olduğunu ayırır |

## Düzey taşınmaz, o yüzden modele gösterilmez

Başka bir uydunun ölçeği birkaç yüzde kayıktır. Bir fırtına boyunca neredeyse değişmeyen girdiler de (yükseklik, F10.7) az fırtınayla öğrenilince o fırtınaların düzeyini ezberler. İkisinde de bütün öngörüler sabit bir miktar kayar. Daha çok yoğunluk girdisi olan model kaymanın çoğunu onarır, yani kutup geçişleri "işe yarar" görünür. Bu iki yerde görüldü:

- **Pilotun fırtınalarında.** 2003-2005'ten öğrenen modeller 2001-2002'de son geçişin kendisine yeniliyor, kutup geçişleri ise %27 "kazandırıyor". Düzey gizlenince taban ayakta, kazanç +%5.
- **Sentetik provada** (51 küme öğretiyor, 49 yeni küme sınıyor; `kanit/dis_sinama_provasi_cikti_2026-12-31.txt`): ana koşunun modelleri olduğu gibi kullanılınca kazanç +%16,3 görünüyor, oysa tabanları son geçişin kendisini ancak +%4,1 [−2,1, +9,4] geçiyor. Aynı fırtınalarda düzeysiz modeller +%7,2 [+5,4, +9,0] veriyor, tabanları +%21,5. Ana koşunun kendi kazancı +%7,8, yeni fırtınaların kendi başına verdiği +%6,2: doğrusu düzeysizinki.

Bu yüzden yanıtı veren modeller her yoğunluğu son geçişe göre görür, yüksekliği ve F10.7'yi hiç görmez (`external.level_free`). Sabit bir kayma tam olarak düşer; testi var. Hedef de son geçişe göre olduğundan hata aynı hata. Bedeli yok: keşfin çapraz doğrulamasında aynı iyilikteler (B3'ün hatası 0,0935, kayıtlısınınki 0,0938) ve benzer kazancı veriyorlar: M / B3 +%9,9 [+7,4, +12,2], Mc / B3c +%2,7 [+1,3, +3,9]. Ana koşunun modellerinin sayıları da yazılır, ama karar vermez.

## Dört soru, aynı ölçütler

| Soru | Ölçü | "Evet" ne zaman |
| --- | --- | --- |
| 1. Değer | M / B3 | En az %3, aralık sıfırın üstünde, p < 0,05 (küme bootstrap'ı) |
| 2. Kutba özgülük | Mc / B3c | Aynı; aralık yalnız %1'in üstündeyse "küçük bir pay" |
| 3. Öncülük | Kazancın süreyle büyümesi, iki yönün farkı (`19`) | Aralık sıfırın üstünde |
| Enlem | > 63°'nin 40-55°'den fazlası, 150-195 dk eksi 60-105 dk (`fig17`'nin özeti) | Aralık sıfırın üstünde; betimleyici |

**Önkoşul:** sabit taban B3, yeni fırtınalarda son geçişin kendisinden (B1) iyi olmalı, kazancının aralığı sıfırın üstünde. Değilse dördü de "okunamadı"dır. `range.csv` hangi girdinin eski aralığın dışına çıktığını yazar.

**Sorulamayanlar.** 4. soru aynı fırtınada ikinci bir uydu ister. 5. soru W05 ısıtma arşivini ister, o da 2019'da bitiyor. `19`'daki okuma kuralı 5. soruyu da istediği için burada uygulanamaz: dış sınama "kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor" cümlesini tek başına yazdırmaz. Ana analizin yanıtını yineler ya da yinelemez.

## Hangi sonuç neyi yazdırır

| Ana koşu | Sabit modeller, yeni fırtınalar | Yeni fırtınalar kendi başına | Yazılacak |
| --- | --- | --- | --- |
| Evet | Evet | — | Yanıt yeni çevrimde de tuttu, o fırtınaları hiç görmemiş modellerle |
| Evet | Hayır | Evet | İlişki yeni çevrimde de var, ama modeller taşınmıyor |
| Evet | Hayır | Hayır | Yanıt yinelenmedi. Özette ve sonuçta böyle yazılır |
| Hayır ya da kararsız | Ne derse desin | — | Ana yanıt değişmez; dış sınamanınki keşif sayılır |
| — | Okunamadı | — | Sabit modellerden sonuç çıkmaz; nedeni yazılır |

Her soru kendi satırıyla okunur. Fırtına başına sayılar (`storms.csv`, `fig18_new_cycle`) betimleyicidir; Mayıs 2024 tek başına kanıt sayılmaz.

## Ön deneme: pilotun kendi fırtınalarında

Aynı düzen, zaten görülmüş 24 kümede (CHAMP, 2001-2005): zaman sırasında ilk k küme öğretiyor, kalanı sınıyor; sonra tersi. Eşikler ve önkoşul bundan önce yazılmıştı, düzeyin gizlenmesi bunun üzerine eklendi. Keşiftir; denenen bölmelerin hepsi burada (`kanit/dis_sinama_pilotta_2026-12-31.py`). Kazançlar %, son iki sütun puan.

| Öğreten → sınanan küme | Taban (B3 / B1) | Değer | Özgülük | Öncülük | Enlem | Olduğu gibi: taban, değer |
| --- | --- | --- | --- | --- | --- | --- |
| **Geçmişten geleceğe** 10 → 14 | +22 | +9,4 [+7,9, +11,0] | +1,6 [−1,2, +3,8] | +1,5 [−0,4, +3,3] | +4,4 [+1,8, +6,8] | +20, +9,6 |
| 12 → 12 | +23 | +9,6 [+7,6, +11,5] | +2,3 [+0,4, +3,9] | +1,2 [−0,7, +3,1] | +5,2 [+2,1, +7,9] | +24, +9,1 |
| 14 → 10 | +24 | +9,8 [+7,6, +12,3] | +2,6 [+1,1, +4,1] | +3,7 [+2,2, +5,0] | +4,4 [+2,1, +6,3] | +23, +10,0 |
| 16 → 8 | +26 | +10,8 [+8,8, +13,1] | +3,0 [+2,0, +4,2] | +3,2 [+1,7, +5,0] | +5,5 [+2,7, +7,8] | +27, +11,2 |
| 18 → 6 | +28 | +11,0 [+8,6, +13,9] | +2,9 [+1,7, +4,0] | +5,7 [+3,6, +7,4] | +5,5 [+2,0, +8,1] | +29, +10,9 |
| **Gelecekten geçmişe** 10 → 14 | +22 | +5,5 [+2,9, +7,9] | +0,3 [−1,8, +2,1] | +4,6 [−0,8, +9,2] | +10,5 [−0,8, +20,1] | +6, +17,8 (çöktü) |
| 12 → 12 | +24 | +4,7 [+2,6, +6,9] | −0,6 [−3,5, +2,8] | +0,5 [−4,0, +4,2] | −1,3 [−4,3, +2,0] | −14, +26,5 (çöktü) |
| 14 → 10 | +25 | +2,6 [−0,6, +5,8] | +1,2 [−2,2, +4,7] | +0,3 [−2,0, +3,8] | +2,2 [−0,9, +6,8] | +18, +7,0 |
| 16 → 8 | +24 | +2,0 [−1,5, +5,7] | +0,5 [−2,2, +3,7] | +1,7 [−0,8, +5,8] | +0,6 [−1,8, +4,6] | +21, +1,4 |
| 18 → 6 | +24 | +3,7 [+0,3, +7,5] | +1,3 [−1,4, +4,7] | +2,2 [−0,4, +7,4] | +2,0 [−1,1, +7,4] | +23, +0,8 |

- **Geçmişten öğrenen modeller sonraki fırtınalarda da tutuyor**: beş bölmenin beşinde kazanç %9-11. Gerçek kullanımın yönü bu, dış sınamanınki de.
- **2001-2002'nin fırtınalarında kazanç küçük** (%2-6), 2. ve 3. soru orada belirsiz. Aynı şey keşfin kendisinde de var (`21`, "Kazanç iki yarıda aynı değil").

## Ne kadar güçlü, ne sıklıkta yanılıyor

Yanıtı bilinen uydurma dünyalarda: her birinde 47 küme (GRACE-A, 2002-2009) öğretiyor, 40 küme (2010-2015, GRACE-FO'nun yüksekliğinde) sınıyor. Fırtınalar, güneş rüzgarı ve indeksler gerçek, yörüngeler ve yoğunluk uydurma; dünya başına 34 çekiliş (`kanit/dis_sinama_dunyalari_2026-12-31.py`, `.csv`). "Evet" diyenlerin yüzdesi:

| Uydurma dünya | 1 | 2 | 3 | **2 ve 3 birlikte** | Enlem | Kazanç, ortanca (en çok) | Olduğu gibi: en çok |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hiçbir şey taşınmıyor; L1 ölçüldüğü kadar yanılıyor | 3 | 0 | 0 | **0** | 35 | +2,1 (+4,2) | +7,0 |
| Aynısının en güçlüsü: kutup erken gösterip çabuk unutuyor | 100 | 50 | 6 | **6** | 56 | +4,8 (+7,4) | +15,2 |
| Hiçbir şey taşınmıyor; enerjinin bir kısmını hiçbir alet görmüyor | 21 | 3 | 0 | **0** | 47 | +2,6 (+5,0) | +5,6 |
| Kutuptaki bozulmanın 0,28'i 130-170 dk sonra alçak enlemde | 100 | 85 | 50 | **47** | 100 | +7,3 (+9,5) | +13,3 |
| Aynısı, 0,4'ü | 100 | 97 | 97 | **94** | 100 | +10,0 (+12,3) | +16,8 |

- **2. ve 3. soru birlikte okunur.** Birlikte, hiçbir şey taşınmayan 102 çekilişin ikisinde "evet" dediler; tek başına 2. soru en güçlü rakipte iki çekilişten birinde yanılıyor. 5. soru sorulamadığı için ana analizin kuralı (üçü birlikte, 1100 denemede hiç) burada yok.
- **Güç sınırlı.** Alçak enleme varan pay küçükse gerçek önceliği iki çekilişten birinde görüyor. Bu yüzden "yinelenmedi", "yok" demek değildir; aralık da yazılır. Gerçek sınamada 47 yerine 89 küme öğretecek, yani bu oranlar biraz temkinli.
- **Enlem satırı ayırt etmiyor**: hiçbir şey taşınmazken de üçte bir ile yarı arasında "evet" diyor. Betimleyici kalmasının nedeni bu.
- **Ana koşunun modelleri olduğu gibi** kullanılsa, hiçbir şey taşınmazken +%15,2'ye varan kazanç çıkıyor; düzeysiz modellerde en çoğu +%7,4. Önkoşul 170 çekilişin hepsinde sağlandı.

## Sıra

1. **Onay, ana koşudan önce.** O zaman ana sonuç bu kuralları etkileyemez. `on-kayit-v2` ve `dis-sinama-v1` aynı commit'e konabilir.
2. Dosyalar iner ve kör denetimden geçer; `disprova` gerçek yörüngelerle, uydurma yoğunlukla bütün hattı dener. İkisi de onay istemez. GitHub'daki "real files, blind" düğmesi bunları da yapar.
3. Ana koşu (`kos`) biter, beş yanıtı yazılır.
4. `dis` bir kez koşar. Etiketsiz, ana koşusuz ya da ikinci kez başlamaz.

ESA sonradan yeni bir sürüm ya da yeni aylar yayımlasa da dönem 30 Nisan 2026'da biter; inen dosyaların SHA-256'sı kayda geçer.

**Ana koşuda değişen tek şey** betimleyici bir satır: kazancın fırtına evresine, yerel saate ve mevsime göre dökümüne yükseklik eklendi (`21`). `17`'deki hiçbir soruyu, ölçütü ya da kararı etkilemez.

## Zayıf yanlar

- **Beklenti keşiftekinden küçük.** Keşfin kazancı güneş maksimumunda, 400 km'nin üstünde, sonrakinin yarısı (`21`). GRACE-FO 500 km dolayında uçuyor ve yeni fırtınalarda güneş akısı da yüksek (F10.7 ortancası 159, GRACE-A'nınkilerde 120): kazanç küçük kalabilir, 2. ve 3. soru sıfırdan ayrılmayabilir.
- **Dst.** Kesin seri 2020'de bitiyor; sonrası geçici ve anlık değerler. Yalnız sürücü sütunlarına giriyor.
- **Tek yörünge düzlemi.** Her fırtına tek bir yerel saat çiftinde görülüyor.
- **Dört soru, düzeltmesiz.** Her biri ana analizin bir yanıtını yineliyor; "dördünden biri tuttu" bir sonuç değildir.

## Komutlar

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_dst.py 2021 2026
PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_omni_yillik.py 2021 2026
PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_champ_pencereleri.py 2021 2026 --satellite GRACE-FO
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py --icerik --dis   # her dosyayı aç; kör
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py disprova            # uydurma yoğunluk; modeller son korprova'dan
git tag dis-sinama-v1                                                             # onaydan sonra
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py dis                 # ana koşudan sonra, bir kez
```

İndirme 1,1 GB dolayında, neredeyse hepsi OMNI. Kod: `experiment/external.py`; ayarlar `configs/dis_sinama.toml`, ana analizinkinden yalnız fırtınalar ve uydu farklı. İki ayrı uygulama aynı öngörüleri vermezse koşu durur. Kazançları projenin uydurma ve puanlama kodu olmadan yeniden hesaplayan bir betik de var (`kanit/dis_sinama_elden_2026-12-31.py`); sentetik yılda aynı sayıları veriyor, gerçek koşudan sonra da çalıştırılabilir.

## Danışmana

1. Dış sınama yapılsın mı, bu kurallarla?
2. Onay ana koşudan önce verilebilir mi?
3. 2018-2020'nin dışarıda kalması uygun mu?

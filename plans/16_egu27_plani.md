# 16 — EGU 2027 planı

28 Aralık 2026; keşif sayıları 30, takvim 31 Aralık'ta yenilendi. Kaynaklar aynı gün okundu; tarih ve ücretler değişebilir, göndermeden önce yeniden bak.

## EGU ne istiyor

EGU tam bildiri almıyor; **100-500 kelimelik özet** ve kabul edilirse sözlü, poster ya da PICO sunumu var. "Paper" bu işin devamı olur (en altta).

| Ne | Değer |
| --- | --- |
| Son gün | **12 Ocak 2027 Salı 13:00 CET** (İstanbul 15:00, ABD doğu kıyısı 07:00) |
| Hak | Birinci yazar olarak tek olağan özet |
| Özet ücreti | 50 €, iade yok. Birinci yazar 2027 EGU üyesi olmalı (öğrenci 10 €) |
| Kayıt | Lisans/yüksek lisans öğrencisi yerinde 160 €, çevrimiçi ücretsiz; belge onayı iki iş gününe kadar |
| Destek başvurusu | 1 Aralık'ta kapandı |
| Konferans | 4-9 Nisan 2027, Viyana ve çevrimiçi |
| Yapay zeka | Özet metninin içeriği yapay zekayla yazılamaz; dil düzeltmesi serbest |
| Özgünlük | Daha önce EGU'da sunulmamış olmalı |

**Copernicus kesintisi.** Gönderim sistemini işleten Copernicus 24 Aralık'ta yetkisiz erişim saptadı ve sistemlerini kapattı. 31 Aralık'ta okunan duyurular: sistemin **6 Ocak Çarşamba** yeniden açılması bekleniyor, **12 Ocak tarihi değişmedi** ve uzatma planı yok; değişirse duyurulacak. O güne kadar özet gönderilemiyor, EGU üyeliği de alınamıyor. Tarih kaçarsa yürütücü 15 Ocak 13:00 CET'e kadar "acil özet" yükleyebiliyor (95 €). Girişler yeni parola ve iki adımlı doğrulamayla açılacak; orada kullanılan parola başka yerde de geçiyorsa değiştirilmeli.

**Oturum.** Konuya en yakın ikisi, sırayla:

- **ST4.4**, *Nowcasting, forecasting, operational monitoring, and post-event analysis of space weather and space climate in the Sun-Earth system*. Soru bir öngörü sorusu olduğu için ilk aday.
- **ST3.1**, iyonosfer ve termosferin açık oturumu.

Yedek ST4.1, uzay havasının açık oturumu. Astrid Maute, Sean Bruinsma, Jack Wang ve Artem Smirnov'un oturumu yürütücülerine bakılınca en yakını görünüyordu, ama başlığı *Bridging the Lower Thermosphere-Ionosphere Gap*: alt termosferi ve çok alçak yörünge yüksekliklerini konu alıyor. Buradaki yoğunluklar 400 ve 480 km dolayından; oraya yazmadan önce yürütücüye sor. Başlıklar 30 Aralık'ta arama motorunun sakladığı oturum listesinden (`meetingorganizer.copernicus.org/EGU27/sessionprogramme/6203`, `…/session/61750`), çünkü sayfaların kendisi kapalıydı. Sistem açılınca tam metinlerini oku, numaralar değişebilir.

## Takvim

Veri D: diskindeki bilgisayarda; koşular orada yapılacak. Süreler makine süresi.

**PC'ye geç ulaşılırsa özet yine yetişir:** 12 Ocak ana analize bağlı değil, keşif sayılarıyla yazılır (aşağıda, "Onay yetişmezse"). PC satırları o zaman nisandaki sunumdan önceye kayar. PC olmadan yürüyen iki iş var: danışmanın `17` ve `22`'ye bakması, bir de gerçek dosyaların kör denemesini GitHub'a yaptırmak; bu artık telefondan tek düğme (`20`, "Bilgisayar olmadan").

| Gün | İş | Kim |
| --- | --- | --- |
| 30 Ara - 2 Oca | `17`'nin 30 Aralık **akşam** sürümünü oku, danışmana gönder; yanında `22` (dış sınama önerisi) ve `23` (kararların listesi). `19`: beş soru ve enlem taraması | Ayberk |
| 3-8 Oca | Özet metni, ortak yazar onayı, oturum seçimi | Ayberk |
| 6 Oca'dan sonra | Copernicus açılınca yeni parola, 2027 üyeliği, oturum sayfaları | Ayberk |
| **9-10 Oca** | Gönderim; 11 Ocak yedek gün | Ayberk |
| Bilgisayara ulaşınca, 1. gün | Dalı al; `indir_dst.py 2006 2015`; `veri_denetimi.py --icerik --kayit` (her dosyayı açar, kör) | PC |
| 2. gün | `ana_analiz.py hepsi --pilot …`: hazırlık, kör havuz, keşif, ikincil analizler, şekiller, zip, kör prova; sonunda ana koşudan önce ne eksik, onu yazar (`20`). Keşif satırı `18`'dekini tekrarlamalı (+10,7 ve +1,9). Danışman onayı gerekmez. Ardından `epok_dogrulama.py CHAMP` | PC |
| Onay gelince, en geç mart ortası | İndirme kaydını commit et, `on-kayit-v2` ile etiketle, `onkontrol`, sonra tek koşu: `kos`; ardından `genislet`, `sekiller`, `capraz_denetim.py`. Commit edilmemiş dosya varsa `kos` başlamaz | PC |
| Ana koşudan sonra, sunumdan önce | Dış sınama (`22`): üç indirme (1,1 GB), `disprova`, tek koşu `dis` | PC |

## Özetin konusu

`decision.csv`'deki iki satır belirler. Eşik ikisinde de aynı: kazanç en az %3 ve aralık sıfırın üstünde.

| M / B3 (H1) | Mc / B3c (H1b) | Özetin konusu |
| --- | --- | --- |
| geçti | geçti | Kutup geçişlerinin, sürücülerde ve 55°'nin altında olmayan katkısı |
| **geçti** | **geçmedi: keşif burada** | Kazanç hangi enlemden geliyor, ne kadar önceden; öncül arayan başka çalışmalar için de bir uyarı |
| geçmedi | — | Uydunun kendi geçmişinin değeri (H4, Db'ye karşı) |

Keşifte H1b +%1,9 [+0,8, +2,8]: %3 eşiğinin altında, ama sıfır değil. Özet, ana koşu ne derse desin geçerli kalacak üç sayının üstüne kurulmalı: M / B3 (+%10,7; `23`'ün 2. maddesi onaylanırsa +%9,5 [+7,2, +12,0], ikinci elden hesap da +%9,3 diyor, özette bu daha sağlam); tam kontrolden sonra kalan, Mc / B3c (+%1,9); ve en açık sonuç, haberin süreyle kutba kayması (`19`, "Hangi enlem, ne kadar önceden"; `fig17`): bir buçuk saat sonrası için en iyisi 40-55°, üç buçuk saatten sonra kutup.

**Onay yetişmezse ön kaydı aceleye getirme.** Özet keşif sayılarıyla, "keşif, tek uydu, 24 küme" diye yazılır ve ön kayıtlı doğrulamanın nisanda sunulacağı söylenir. Sayılar hazır, yani 12 Ocak ana analize bağlı değil. Ana analizi onaysız koşmak ise ön kaydı boşa çıkarır.

## Ne söylenebilir

| Cümle | Durum |
| --- | --- |
| Kutup geçişleri 60-270 dk öngörü hatasını azaltıyor (sayı + aralık) | Keşif: +%10,7 [+7,5, +14,4], CHAMP, 24 küme. Üçte birine yakını tek fırtınadan, Ekim 2003'ten; onsuz +%7,2. Yanına Mc / B3c'yi de yaz: kutuptan hiçbir şey gelmeyen sentetik yıllarda da M, B3'ü %3'e yakın geçebiliyor (`18`) |
| Ne kadar uzağa bakılırsa, haber o kadar kutba yakın enlemde | Söylenebilir, keşif; en açık sonuç bu. Aynı tabana sekiz geçiş eklenince bir buçuk saat sonrası için en iyisi 40-55°, üç buçuk saatten sonra kutup (3 puan önde [1, 5]). Örüntü fırtınaların iki yarısında da aynı, ilkinde yarı boyda (`21`). Tersi yönde kazanç küçük ve süreyle sönüyor (`19`, `fig17`). "Önce şu enlem, sonra bu" de; "taşınma" ya da "hız" deme |
| Kazanç her fırtınada bu kadar | Söyleme. +%10,7 bir ortalama: ilk 12 kümede (2001 - Şubat 2003, 400 km'nin üstü) +%5,8 [+3,5, +8,1], son 12'de (Mart 2003 - 2005, çoğu 400 km'nin altı) +%12,7 [+9,0, +17,6] (`21`, "Kazanç iki yarıda aynı değil"). "Yüksekliğe bağlı" da deme: güneş çevrimiyle birlikte değişiyor |
| Pilotun +%6,0'ı | Artık yazma. 501 satır yinelenmişti, F10.7 taraması yoktu ve t0'dan sonrasını gören sütunlar vardı (`14`, son bölüm) |
| Kazancın çoğunu fazladan yoğunluk ölçümü açıklıyor | Söylenebilir, keşif: aynı altı saatin alçak ve orta enlem geçişleri tabana girince +%10,7, +%1,9'a [+0,8, +2,8] iniyor |
| Kutup önden gidiyor | Keşif: kazanç öngörü süresiyle büyüyor, ters yönde büyümüyor; fark +4,0 puan [+2,3, +5,5] (`19`, 3. soru). "Öncü" sözcüğünü başlığa ancak görülmemiş fırtınalarda da çıkarsa koy |
| Bunu daha önce kimse ölçmedi | Yalnız "to our knowledge" ile. Dayanağı `09`daki tarihli tarama (31 Aralık, altı sorgu); o da başlık ve özet düzeyinde. Kutbun fırtınaya önce yanıt verdiği yeni değil, öyle yazma: Oliveira ve ark. 2017, Weimer ve ark. 2023. Yeni olan, bu sıranın öngörüye ne kattığının ölçülmesi |
| Kazanç yalnız L1'in kaçırdığı enerjiden gelmiyor | Henüz söyleme. AE, AL, PC ve modellenmiş ısıtma tabana girince keşifte kazancın %68'i kalıyor, ama aralık [35, 99] üçte ikinin çok altına iniyor: 24 fırtınayla karar verilemiyor (`19`, 5. soru) |
| Kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor | Henüz söyleme. 2., 3. ve 5. sorunun birlikte "evet" olmasını ister; keşifte 5. kararsız. Ana analiz boyutunda kuralın yanılma payı ölçüldü (`21`) |
| Kazanç, L1'in zaten bildiği bir şey değil | Söylenebilir, keşif: bütün modeller L1'in ölçtüğü ama henüz varmamış rüzgarı da bilince 1. soru +%10,0, 2. soru +%2,1 (`18`) |
| Fırtına tepesini yayımlanmış modellerden iyi öngörüyoruz | Söyleme. Keşifte en yüksek geçişte Liu ve ark. 2010'un ayarlanmış formülü bizim kadar iyi; bütün geçişlerde değil (`18`, `fig19`) |
| L1'deki uydu, termosfere varan enerjiyi eksik ölçüyor | Söylenebilir: L1, PC ve AE'nin karşılaştırmasına göre bir saatlik ortalamada tipik olarak 1,5 kat; üst sınır (`21`). Yayımlanmış bağımsız tahmin: Sivadas ve ark. 2026 |
| Dalgayı gördük, hızını ölçtük | Söyleme. Keşfe benzeyen uydurma dünyada bozulma iki saatte iniyor, ama o dünya keşfe bakarak ayarlandı (`21`). Gecikme eğrisi hiçbir şey taşınmayan sentetik yıllarda da iki saat dolayında tepe yapıyor |
| Kutba özgü pay bir buçuk saat sonrası için yok, 2,5-4,5 saat sonrası için %3 dolayında | Söylenebilir, keşif, süreye ayrı modelle: +%0,3 [−0,4, +1,0]; sonra +%3,2 [+1,3, +4,7], +%3,4 [+1,9, +4,7], +%2,9 [+1,5, +4,1] |
| Bilgi kutba özgü | "55°'nin altında olmayan küçük bir pay var" de: +%1,9 [+0,8, +2,8]; %3 ölçütünü geçmiyor. "Kutup başlığına özgü" deme: 55-63° kuşağı da aynı haberi taşıyor (`19`). **Başlığı buna kurma** |
| p değeri | `kesif`in fırtına düzeyindeki p'si: iki çiftte de 0,001. Pilotunkini yazma, yaklaşık on kat dar bir sıfır dağılımından geliyor (`17`, madde 8) |
| Uydunun kendi geçmişi sürücülerden iyi | Keşif: fırtına öncesi düzeyi bilen doğrusal sürücü modeline (Db) karşı +%51 [+44, +57]. Pilotun %56'sı bu bilgisi olmayan D'ye karşıydı |
| Gerçek zamanlı öngörü | Söyleme. Kesin indeksler ve ortalanmış F10.7 ile geriye dönük kestirim (hindcast) |
| Geçmişten öğrenen model sonraki fırtınalarda da kazanıyor | Söylenebilir, keşif: ilk 10-18 kümeden öğrenip 2002-2005'in kalanını öngören modellerde kutup geçişleri hatayı %9-11 azaltıyor (beş bölme; `22`, "Ön deneme"). Tersine, sonradan önceye, kesin değil |
| Yeni güneş çevriminde de tutuyor | Henüz söyleme. Sınamanın kuralları yazıldı (`22`), hiçbir GRACE-FO yoğunluğuna bakılmadı. Özette "2021-2026 fırtınalarıyla sınanacak" denebilir, danışman `22`'yi onaylarsa |
| Bunu ilk biz yaptık | Söyleme. Birkaç aramada kutup yoğunluğunu gecikmeli öngörücü olarak kendi geçmişe karşı sınayan bir çalışma çıkmadı; sistemli tarama değil |

## Kod

Hepsi yazıldı (dal `egu27-ana-analiz`); sentetik ham dosyalarla baştan sona, gerçek dosyalarla pilotun gördüğü kümelerde keşif olarak koşuldu (CHAMP 2001-2005).

| Dosya | İş |
| --- | --- |
| `configs/main.toml` | Ana analizin bütün düğmeleri; sürüm 1'den ayrılan satırlar `s2` |
| `scripts/ana_analiz.py` | Tek komut: `durum`, `hazirla`, `havuz` (kör), `kesif`, `korprova` (ana analizin tamamı, uydurma yoğunlukla), `onkontrol` (ana koşudan önce ne eksik), `kos` (etiket olmadan ve ikinci kez çalışmaz), `genislet`, `sekiller`, `paket`, `hepsi`, `ikiz` (sentetik yıl); `disprova` ve `dis` (dış sınama, `22`) |
| `scripts/veri_denetimi.py`, `indir_*.py` | Ne eksik, nereden gelir, dosyaların içi doğru mu. Adresler canlı denendi; kopan ve yanlış dosya veren sunuculara karşı testleri var (`20`) |
| `scripts/epok_dogrulama.py` | Hat doğrulaması: kutup ve ekvator beklenen saatlerde mi yükseliyor (`07`). Pilotun CHAMP günleriyle ilk kez koşuldu, dört zamanlamadan üçü tutuyor |
| `scripts/capraz_denetim.py` | Başlıktaki sayılar Uncertis'in koduyla ikinci kez |
| `polar_precursor.experiment` | Hazırlık, ana koşu, karar kuralı, beş sorunun yanıtı ve enlem taraması (`19`), ikincil analizler, 18 şekil, makale tabloları (`18`); dış sınama ve şekli (`22`) |
| `paper/` | Makale iskeleti ve sunum planı; cümleler sende |
| `claims/`, `tests/test_ykn_claims.py` | On bir işlev için YKN iddiaları (`ykn test`) |

**Denetim.** Python 3.10 ve 3.12'de ruff, mypy, katman denetimi ve testler temiz; ham dosyadan şekle zincir testi, Windows'ta Türkçe dil ayarıyla da. Keşif ham dosyalardan ikinci bir elden, projenin kodu olmadan yeniden hesaplandı ve tuttu; bulduğu üç kod-plan uyuşmazlığı düzeldi (`18`, "30 Aralık düzeltmesi"). Uncertis başlık sayılarını, YKN on üç iddiayı doğruluyor. Koşulmayanlar: ana analiz, GRACE-A ve 2006-2015, gerçek indirmelerin tamamı, DTM2020.

**Düzeltme.** Bu planın ilk sürümü "doğrusal modelin eksiği sahte kutup kazancı üretmedi, en çok +%0,11" diyordu. O deneme fazla basitti: kutup ve ekvator aynı biçimde, aynı anda yanıt veriyordu. Ham dosyalardan kurulan sentetik yılda sahte kazanç var; sayılar `18`'de.

## YKN ve Uncertis nerede kullanıldı

- **YKN**: başlık sayısı, nedensellik, permütasyonun hızlı yolu ve yanlış pozitif oranı, karar kuralı, Holm, Dst seçimi; 28 Aralık akşamı hızlı çapraz doğrulama, gecikmeli geçmiş, fırtına düzeyinde aralık, JB2008 ve yayımlanmış modellerin nedenselliği. Kod değişince iddia "gösterilmedi"ye düşüyor. Kurulum ve komutlar `claims/README.md`.
- **Uncertis**: iki kayıtlı çiftin azalması ve aralığı, Holm ve t sınaması bağımsız ikinci hesapla; ağırlıklı konformal yüzdelik bizim fırtına yüzdeliğimizle birebir; işaret ve Wilcoxon testleri; BCa aralığının sınanması (yüzdelikten kötü çıktı, o yüzden kullanılmadı).
- Kullanılmayan ve neden: nedensellik araçları (DML, atlanan değişken yanlılığı) iddiaya uymuyor, iddia öngörü üzerine.

## Makale

EGU'dan sonra tam metin için: Annales Geophysicae (Liu ve ark. 2010, 2011'in dergisi), JSWSC, Space Weather. Seçim ana sonuçtan sonra.

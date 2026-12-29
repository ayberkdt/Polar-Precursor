# 16 — EGU 2027 planı

28 Aralık 2026. Kaynaklar aynı gün okundu; tarih ve ücretler değişebilir, göndermeden önce yeniden bak.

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

**Copernicus kesintisi.** Gönderim sistemini işleten Copernicus 24 Aralık'ta yetkisiz erişim saptadı ve sistemlerini kapattı; 26 Aralık duyurusunda dönüş 30 Aralık'a kadar bekleniyordu ve 12 Ocak tarihinin değişip değişmeyeceği ayrıca duyurulacaktı. Girişler yeni parola ve iki adımlı doğrulamayla açılacak. Orada kullanılan parola başka yerde de geçiyorsa değiştirilmeli. Plan 12 Ocak değişmeyecek varsayımıyla yazıldı.

**Oturum.** Kesin adaylar: ST3.1 (iyonosfer-termosfer açık oturumu), ST3.3 (alçak enlem günden güne değişkenlik ve öngörü), ST4.1 (uzay havası açık oturumu). Bir ST oturumunu daha Astrid Maute, Sean Bruinsma, Jack Wang ve Artem Smirnov yürütüyor; yürütücülerine bakılırsa konuya en yakını o, ama başlığı kesinti yüzünden okunamadı. 30 Aralık'tan sonra bakılıp seçilecek.

## Takvim

Veri D: diskindeki bilgisayarda; koşular orada yapılacak. Süreler makine süresi.

**PC'ye geç ulaşılırsa özet yine yetişir:** 12 Ocak ana analize bağlı değil, keşif sayılarıyla yazılır (aşağıda, "Onay yetişmezse"). PC satırları o zaman nisandaki sunumdan önceye kayar. PC olmadan yürüyen iki iş var: danışmanın `17`'ye bakması ve gerçek dosyaların kör denemesini GitHub'a yaptırmak (`20`, "Bilgisayar olmadan").

| Gün | İş | Kim |
| --- | --- | --- |
| 29 Ara | `19`'u ve `17`'yi oku: beş soru, üç değişiklik, okuma kuralı, üç tanım, ara sonucun adı. Sonra danışmana | Ayberk |
| 29 Ara | Dalı al; `indir_dst.py 2006 2015`; `veri_denetimi.py --icerik --kayit` (her dosyayı açar, kör). `ikiz` artık şart değil: Windows denemesi yapıldı (`20`) | PC |
| 30 Ara | `ana_analiz.py hepsi --pilot …`: hazırlık, kör havuz, keşif, ikincil analizler, şekiller, zip, kör prova; sonunda ana koşudan önce ne eksik, onu yazar (`20`). Keşif satırı `18`'dekini tekrarlamalı (+9,3 ve +2,9). Danışman onayı gerekmez. Ardından `epok_dogrulama.py CHAMP` | PC |
| en geç 2 Oca | Onay geldiyse indirme kaydını commit et, `on-kayit-v2` ile etiketle, `onkontrol`, sonra tek koşu: `kos`; ardından `genislet`, `sekiller`, `capraz_denetim.py`. Commit edilmemiş dosya varsa `kos` başlamaz | PC |
| 3-8 Oca | Özet metni, ortak yazar onayı, oturum seçimi | Ayberk |
| **9-10 Oca** | Gönderim; 11 Ocak yedek gün | Ayberk |

## Özetin konusu

`decision.csv`'deki iki satır belirler. Eşik ikisinde de aynı: kazanç en az %3 ve aralık sıfırın üstünde.

| M / B3 (H1) | Mc / B3c (H1b) | Özetin konusu |
| --- | --- | --- |
| geçti | geçti | Kutup geçişlerinin, sürücülerde ve öteki enlemlerde olmayan katkısı |
| **geçti** | **geçmedi: keşif burada** | Görünen kazanç nereden geliyor. Üç sayı taşır: M / B3; tam kontrolden sonra kalan (Mc / B3c); kalanın öngörü süresiyle büyümesi (`19`, 3. soru). Öncül arayan başka çalışmalar için de bir uyarı |
| geçmedi | — | Uydunun kendi geçmişinin değeri (H4, Db'ye karşı) |

Keşifte H1b'nin aralığı sıfırın üstünde, nokta tahmini %2,9: "karar verilemedi" yaz, "kutba özgü değil" deme.

**Onay yetişmezse ön kaydı aceleye getirme.** Özet keşif sayılarıyla, "keşif, tek uydu, 24 küme" diye yazılır ve ön kayıtlı doğrulamanın nisanda sunulacağı söylenir. Sayılar hazır, yani 12 Ocak ana analize bağlı değil. Ana analizi onaysız koşmak ise ön kaydı boşa çıkarır.

## Ne söylenebilir

| Cümle | Durum |
| --- | --- |
| Kutup geçişleri 60-270 dk öngörü hatasını azaltıyor (sayı + aralık) | Keşif: +%9,3 [+7,0, +11,6], CHAMP, 24 küme. Yanına Mc / B3c'yi de yaz: kutuptan hiçbir şey gelmeyen sentetik yıllarda da M, B3'ü %3'e yakın geçebiliyor (`18`) |
| Pilotun +%6,0'ı | Artık yazma. 501 satır yinelenmişti, F10.7 taraması yoktu ve t0'dan sonrasını gören sütunlar vardı (`14`, son bölüm) |
| Kazancın çoğunu fazladan taze yoğunluk ölçümü açıklıyor | Söylenebilir, keşif: aynı geçişlerin orta enlemi tabana girince +%9,3, +%3,4'e [+2,0, +4,6] iniyor |
| Kutup önden gidiyor | Keşif: kazanç öngörü süresiyle büyüyor, ters yönde büyümüyor; fark +2,7 puan [+0,8, +4,6] (`19`, 3. soru). "Öncü" sözcüğünü başlığa ancak görülmemiş fırtınalarda da çıkarsa koy |
| Kazanç yalnız L1'in kaçırdığı enerjiden gelmiyor | Keşif: AE, AL, PC ve modellenmiş ısıtma tabana girince kazancın %96'sı kalıyor [%74, %138]; L1'in ölçüldüğü kadar yanıldığı ama hiçbir şeyin taşınmadığı uydurma dünyalarda en güçlü rakipte %55 ± 16 (`19`) |
| Kutup geçişi, alçak enleme varacak bir bozulmayı önceden gösteriyor | Keşif: 2., 3. ve 5. soru birlikte olumlu. Hiçbir şey taşınmayan 45 uydurma dünyanın hiçbirinde, taşınan 20 dünyanın 14'ünde böyle (`19`) |
| L1'deki uydu, termosfere varan enerjiyi eksik ölçüyor | Söylenebilir: L1, PC ve AE'nin karşılaştırmasına göre bir saatlik ortalamada tipik olarak 1,5 kat; üst sınır (`19`). Yayımlanmış bağımsız tahmin: Sivadas ve ark. 2026 |
| Dalgayı gördük, hızını ölçtük | Söyleme. Keşfe benzeyen uydurma dünyada bozulma iki saatte iniyor, ama o dünya keşfe bakarak ayarlandı (`19`). Gecikme eğrisi hiçbir şey taşınmayan sentetik yıllarda da iki saat dolayında tepe yapıyor |
| Kazanç 105 dakikadan önce yok | Söyleme. Tek modelin bütün sürelere aynı katsayıyı vermesinden geliyordu; süreye ayrı modelle ilk kutuda da +%2,5 [+0,6, +4,1] |
| Bilgi kutba özgü | **Söyleme, başlığı da buna kurma**, H1b geçmedikçe. Keşifte +%2,9 [+1,2, +4,4]. Eski kontrol bunu sınayamıyor (`17`, madde 15) |
| p değeri | `kesif`in fırtına düzeyindeki p'si: iki çiftte de 0,001. Pilotunkini yazma, yaklaşık on kat dar bir sıfır dağılımından geliyor (`17`, madde 8) |
| Uydunun kendi geçmişi sürücülerden iyi | Keşif: fırtına öncesi düzeyi bilen doğrusal sürücü modeline (Db) karşı +%50 [+42, +56]. Pilotun %56'sı bu bilgisi olmayan D'ye karşıydı |
| Gerçek zamanlı öngörü | Söyleme. Kesin indeksler ve ortalanmış F10.7 ile geriye dönük kestirim (hindcast) |
| Bunu ilk biz yaptık | Söyleme. Birkaç aramada kutup yoğunluğunu gecikmeli öngörücü olarak kendi geçmişe karşı sınayan bir çalışma çıkmadı; sistemli tarama değil |

## Kod

Hepsi yazıldı (dal `egu27-ana-analiz`); sentetik ham dosyalarla baştan sona, gerçek dosyalarla pilotun gördüğü kümelerde keşif olarak koşuldu (CHAMP 2001-2005).

| Dosya | İş |
| --- | --- |
| `configs/main.toml` | Ana analizin bütün düğmeleri; sürüm 1'den ayrılan satırlar `s2` |
| `scripts/ana_analiz.py` | Tek komut: `durum`, `hazirla`, `havuz` (kör), `kesif`, `korprova` (ana analizin tamamı, uydurma yoğunlukla), `onkontrol` (ana koşudan önce ne eksik), `kos` (etiket olmadan ve ikinci kez çalışmaz), `genislet`, `sekiller`, `paket`, `hepsi`, `ikiz` (sentetik yıl) |
| `scripts/veri_denetimi.py`, `indir_*.py` | Ne eksik, nereden gelir, dosyaların içi doğru mu. Adresler canlı denendi; kopan ve yanlış dosya veren sunuculara karşı testleri var (`20`) |
| `scripts/epok_dogrulama.py` | Hat doğrulaması: kutup ve ekvator beklenen saatlerde mi yükseliyor (`07`). Pilotun CHAMP günleriyle ilk kez koşuldu, dört zamanlamadan üçü tutuyor |
| `scripts/capraz_denetim.py` | Başlıktaki sayılar Uncertis'in koduyla ikinci kez |
| `polar_precursor.experiment` | Hazırlık, ana koşu, karar kuralı, beş sorunun yanıtı (`19`), ikincil analizler, 16 şekil, makale tabloları (`18`) |
| `paper/` | Makale iskeleti ve sunum planı; cümleler sende |
| `claims/`, `tests/test_ykn_claims.py` | On bir işlev için YKN iddiaları (`ykn test`) |

**Denetim.** Python 3.10 ve 3.12'de ruff, mypy, katman denetimi ve testler temiz; ham dosyadan şekle zincir testi ve YKN'nin on üç iddiası da geçiyor. Yeni çapraz doğrulama kodu ekimdeki pilotun sayısını, ekimdeki tasarımdan aynen üretiyor (+5,99 [+3,27, +9,85]). Uncertis gerçek keşfin ve iki sentetik provanın bütün sayılarını doğruladı. Gerçek dosyalar, sentetiklerin göstermediği bir hatayı ortaya çıkardı (yinelenen örnekler, `17`); sentetik yıllara o yüzden art arda gelen fırtınalar eklendi. `hepsi`, 2001-2015'in tamamını taklit eden sentetik dosyalarla ve gerçek apexpy ile 14 dakikada bitti (`kanit/tam_donem_provasi_cikti_2026-12-28.txt`). Koşulmayanlar: ana analiz, GRACE-A ve 2006-2015, indirmeler, Windows, DTM2020.

**Düzeltme.** Bu planın ilk sürümü "doğrusal modelin eksiği sahte kutup kazancı üretmedi, en çok +%0,11" diyordu. O deneme fazla basitti: kutup ve ekvator aynı biçimde, aynı anda yanıt veriyordu. Ham dosyalardan kurulan sentetik yılda sahte kazanç var; sayılar `18`'de.

## YKN ve Uncertis nerede kullanıldı

- **YKN**: başlık sayısı, nedensellik, permütasyonun hızlı yolu ve yanlış pozitif oranı, karar kuralı, Holm, Dst seçimi; 28 Aralık akşamı hızlı çapraz doğrulama, gecikmeli geçmiş, fırtına düzeyinde aralık, JB2008 ve yayımlanmış modellerin nedenselliği. Kod değişince iddia "gösterilmedi"ye düşüyor. Kurulum ve komutlar `claims/README.md`.
- **Uncertis**: iki kayıtlı çiftin azalması ve aralığı, Holm ve t sınaması bağımsız ikinci hesapla; ağırlıklı konformal yüzdelik bizim fırtına yüzdeliğimizle birebir; işaret ve Wilcoxon testleri; BCa aralığının sınanması (yüzdelikten kötü çıktı, o yüzden kullanılmadı).
- Kullanılmayan ve neden: nedensellik araçları (DML, atlanan değişken yanlılığı) iddiaya uymuyor, iddia öngörü üzerine.

## Makale

EGU'dan sonra tam metin için: Annales Geophysicae (Liu ve ark. 2010, 2011'in dergisi), JSWSC, Space Weather. Seçim ana sonuçtan sonra.

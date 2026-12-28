# 16 — EGU 2027 planı

28 Aralık 2026. Kaynaklar aynı gün okundu; tarih ve ücretler değişebilir, göndermeden önce yeniden bak.

## EGU ne istiyor

EGU tam bildiri almıyor; **100-500 kelimelik özet** ve kabul edilirse sözlü, poster ya da PICO sunumu var. "Paper" bu işin devamı olur (en altta).

| Ne | Değer |
| --- | --- |
| Son gün | **12 Ocak 2027 Salı 13:00 CET** (İstanbul 15:00) |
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

| Gün | İş | Kim |
| --- | --- | --- |
| 28-29 Ara | `17`: üç değişiklik ve üç tanım için evet/hayır | Ayberk |
| 29 Ara | `17` danışmana | Ayberk |
| 29 Ara | `indir_dst.py 2006 2015`; `indir_istege_bagli.py set heating`; `ana_analiz.py durum` | PC |
| 29-30 Ara | `ana_analiz.py hepsi --pilot …`: hazırlık, kör havuz, pilotun kümeleriyle keşif, ikincil analizler, şekiller, zip (sentetik tam dönemle burada 14 dk). `durum` ya da `hepsi` eksik gün söylerse önce onu indir, sonra aynı komutu yeniden çalıştır. Danışman onayı gerekmez. Ardından `epok_dogrulama.py CHAMP` | PC |
| 2-3 Oca | Onay geldiyse indirme kaydını commit et, `on-kayit-v2` ile etiketle, tek koşu: `kos`; ardından `genislet`, `sekiller`, `capraz_denetim.py`. Çalışma ağacında commit edilmemiş dosya varsa `kos` başlamaz | PC |
| 4-8 Oca | Özet metni, ortak yazar onayı, oturum seçimi | Ayberk |
| **9-10 Oca** | Gönderim; 12 Ocak yedek gün | Ayberk |

`kesif` klasöründeki iki satır özetin konusunu belirler (`decision.csv`). Eşik ikisinde de aynı: kazanç en az %3 ve aralık sıfırın üstünde.

| M / B3 (H1) | Mc / B3c (H1b) | Özetin konusu |
| --- | --- | --- |
| geçti | geçti | Kutup geçişlerinin, sürücülerde ve öteki enlemlerde olmayan katkısı |
| geçti | geçmedi | Görünen kazancın kaynağı: fazladan yoğunluk ölçümü ve doğrusal taban. Öncül arayan başka çalışmalar için de geçerli bir uyarı, kendi başına bir özet konusu. Hangisi olduğunu `genis/added.csv` söyler (B3m, B3n satırları) |
| geçmedi | — | Uydunun kendi geçmişinin değeri (H4, Db'ye karşı). Pilotun +%6,0'ı bu kurallara dayanmamış demektir |

30 küme H1b için az: aralık geniş çıkarsa "karar verilemedi" yaz, "kutba özgü değil" deme.

**Onay yetişmezse ön kaydı aceleye getirme.** Özet `kesif` sayısıyla, "keşif, tek uydu, en çok 24 küme" diye yazılır ve ön kayıtlı doğrulamanın nisanda sunulacağı söylenir. Bu dürüst bir özettir; ana analizi onaysız koşmak ise ön kaydı boşa çıkarır.

## Ne söylenebilir

| Cümle | Durum |
| --- | --- |
| Kutup geçişleri 60-270 dk öngörü hatasını azaltıyor (sayı + aralık) | Pilotta +%6,0 [+3,3, +9,9], keşif. `kesif` sayısı çıkınca onu kullan: pilotta t0'dan sonrasını gören sütunlar vardı. Yanına Mc / B3c'yi de yaz: kutuptan hiçbir şey gelmeyen sentetik yıllarda da M, B3'ü %3'e yakın geçebiliyor (`18`) |
| Kazanç 105 dakikadan sonra | Pilotta öyle; keşif |
| Bilgi kutba özgü | **Söyleme, başlığı da buna kurma**, H1b (Mc / B3c) geçmedikçe. Eski kontrol bunu sınayamıyor (`17`, madde 15). Pilotta tek bir orta enlem değeri bile kazancı +%6,0'dan +%2,9'a indirmişti; sekiz değerlik kontrolde %3'ün altında kalması şaşırtıcı olmaz |
| Pilotun p = 0,001'i | Söyleme; `kesif`in fırtına düzeyindeki p'sini yaz. Pilotunki yaklaşık on kat dar bir sıfır dağılımından geliyor (`17`, madde 8). Kazanç %6'ya yakın kalırsa yeni p de küçük çıkar |
| Kendi geçmişi sürücülerden %56 iyi | Söyleme. Rakip model fırtına öncesi seviyeyi bilmiyor (`17`, H4) |
| Gerçek zamanlı öngörü | Söyleme. Kesin indeksler ve ortalanmış F10.7 ile geriye dönük kestirim (hindcast) |
| Bunu ilk biz yaptık | Söyleme. Birkaç aramada kutup yoğunluğunu gecikmeli öngörücü olarak kendi geçmişe karşı sınayan bir çalışma çıkmadı; sistemli tarama değil |

## Kod

Hepsi yazıldı (dal `egu27-ana-analiz`); sentetik ham dosyalarla baştan sona, gerçek dosyalarla pilotun gördüğü kümelerde keşif olarak koşuldu (CHAMP 2001-2005).

| Dosya | İş |
| --- | --- |
| `configs/main.toml` | Ana analizin bütün düğmeleri; sürüm 1'den ayrılan satırlar `s2` |
| `scripts/ana_analiz.py` | Tek komut: `durum`, `hazirla`, `havuz` (kör), `kesif`, `kos` (etiket olmadan çalışmaz), `genislet`, `sekiller`, `paket`, `hepsi`, `ikiz` (sentetik yıl) |
| `scripts/veri_denetimi.py`, `indir_dst.py`, `indir_istege_bagli.py` | Ne eksik, nereden gelir. Sunuculara buradan erişilemedi, indirme adımları denenmedi |
| `scripts/epok_dogrulama.py` | Hat doğrulaması: kutup ekvatordan önce mi yükseliyor (`07`; hiç koşulmamıştı) |
| `scripts/capraz_denetim.py` | Başlıktaki sayılar Uncertis'in koduyla ikinci kez |
| `polar_precursor.experiment` | Hazırlık, ana koşu, karar kuralı, ikincil analizler, 15 şekil, makale tabloları (`18`) |
| `paper/` | Makale iskeleti ve sunum planı; cümleler sende |
| `claims/`, `tests/test_ykn_claims.py` | On bir işlev için YKN iddiaları (`ykn test`) |

**Denetim (28 Aralık).** Python 3.10 ve 3.12'de ruff, mypy, katman denetimi ve testler temiz; ham dosyadan şekle zincir testi ve YKN'nin on üç iddiası da geçiyor. Uncertis iki sentetik provanın bütün sayılarını doğruladı. Pilot betiği eski ve yeni kodla, aynı sentetik dosyalarda aynı sonucu veriyor. `hepsi`, 2001-2015'in tamamını taklit eden sentetik dosyalarla ve gerçek apexpy ile 14 dakikada bitti (`kanit/tam_donem_provasi_cikti_2026-12-28.txt`). Koşulmayanlar: ana analiz, GRACE-A ve 2006-2015, indirmeler, Windows, DTM2020.

**Düzeltme.** Bu planın ilk sürümü "doğrusal modelin eksiği sahte kutup kazancı üretmedi, en çok +%0,11" diyordu. O deneme fazla basitti: kutup ve ekvator aynı biçimde, aynı anda yanıt veriyordu. Ham dosyalardan kurulan sentetik yılda sahte kazanç var; sayılar `18`'in başında.

## YKN ve Uncertis nerede kullanıldı

- **YKN**: başlık sayısı, nedensellik, permütasyonun hızlı yolu ve yanlış pozitif oranı, karar kuralı, Holm, Dst seçimi; 28 Aralık akşamı hızlı çapraz doğrulama, gecikmeli geçmiş, fırtına düzeyinde aralık, JB2008 ve yayımlanmış modellerin nedenselliği. Kod değişince iddia "gösterilmedi"ye düşüyor. Kurulum ve komutlar `claims/README.md`.
- **Uncertis**: iki kayıtlı çiftin azalması ve aralığı, Holm ve t sınaması bağımsız ikinci hesapla; ağırlıklı konformal yüzdelik bizim fırtına yüzdeliğimizle birebir; işaret ve Wilcoxon testleri; BCa aralığının sınanması (yüzdelikten kötü çıktı, o yüzden kullanılmadı).
- Kullanılmayan ve neden: nedensellik araçları (DML, atlanan değişken yanlılığı) iddiaya uymuyor, iddia öngörü üzerine.

## Makale

EGU'dan sonra tam metin için: Annales Geophysicae (Liu ve ark. 2010, 2011'in dergisi), JSWSC, Space Weather. Seçim ana sonuçtan sonra.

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
| 29-30 Ara | `indir_dst.py 2006 2015`; `ana_analiz.py prova`; `ana_analiz.py hazirla` (~1,5 sa); `havuz`; `epok_dogrulama.py` | PC |
| 30 Ara | `kesif --pilot …`: pilotun kümeleri bugünkü kurallarla, danışman onayı gerekmez | PC |
| 2-3 Oca | Onay geldiyse indirme kaydını commit et, `on-kayit-v2` ile etiketle, tek koşu: `kos`; ardından `capraz_denetim.py`. Çalışma ağacında commit edilmemiş dosya varsa `kos` başlamaz | PC |
| 4-8 Oca | Özet metni, ortak yazar onayı, oturum seçimi | Ayberk |
| **9-10 Oca** | Gönderim; 12 Ocak yedek gün | Ayberk |

`kesif` sonucu özetin cümlesini belirler. Kazanç %3 ve üstünde, aralık sıfırın üstünde kalırsa özet kutup geçişlerinin katkısını anlatır. Kalmazsa pilotun +%6,0'ı bu kurallara (t0'da bilinen sütunlar, ölçülmüş L1, orta ve üstü sınıf) dayanmamış demektir; özet o zaman kendi geçmişin değerini (H4, Db'ye karşı) anlatır.

**Onay yetişmezse ön kaydı aceleye getirme.** Özet `kesif` sayısıyla, "keşif, tek uydu, en çok 24 küme" diye yazılır ve ön kayıtlı doğrulamanın nisanda sunulacağı söylenir. Bu dürüst bir özettir; ana analizi onaysız koşmak ise ön kaydı boşa çıkarır.

## Ne söylenebilir

| Cümle | Durum |
| --- | --- |
| Kutup geçişleri 60-270 dk öngörü hatasını azaltıyor (sayı + aralık) | Pilotta +%6,0 [+3,3, +9,9], keşif. `kesif` sayısı çıkınca onu kullan: pilotta t0'dan sonrasını gören sütunlar vardı |
| Kazanç 105 dakikadan sonra | Pilotta öyle; keşif |
| Bilgi kutba özgü | **Söyleme, başlığı da buna kurma.** Eski kontrol bunu sınayamıyor (`17`, madde 15). Pilotta tek bir orta enlem değeri bile kazancı +%6,0'dan +%2,9'a indirmişti; sekiz değerlik kontrolde %3'ün altında kalması şaşırtıcı olmaz |
| Pilotun p = 0,001'i | Söyleme; `kesif`in fırtına düzeyindeki p'sini yaz. Pilotunki yaklaşık on kat dar bir sıfır dağılımından geliyor (`17`, madde 8). Kazanç %6'ya yakın kalırsa yeni p de küçük çıkar |
| Kendi geçmişi sürücülerden %56 iyi | Söyleme. Rakip model fırtına öncesi seviyeyi bilmiyor (`17`, H4) |
| Gerçek zamanlı öngörü | Söyleme. Kesin indeksler ve ortalanmış F10.7 ile geriye dönük kestirim (hindcast) |
| Bunu ilk biz yaptık | Söyleme. Birkaç aramada kutup yoğunluğunu gecikmeli öngörücü olarak kendi geçmişe karşı sınayan bir çalışma çıkmadı; sistemli tarama değil |

## Kod

Yazıldı ve sentetik fırtınalarla baştan sona denendi (dal `egu27-ana-analiz`):

| Dosya | İş |
| --- | --- |
| `configs/main.toml` | Ana analizin bütün düğmeleri; sürüm 1'den ayrılan satırlar `s2` |
| `scripts/ana_analiz.py` | `prova`, `hazirla`, `havuz` (kör), `kesif`, `kos` (etiket olmadan çalışmaz) |
| `scripts/indir_dst.py` | Kyoto Dst 2006-2015; sunucuya buradan erişilemedi, indirme adımı denenmedi |
| `scripts/epok_dogrulama.py` | Hat doğrulaması: kutup ekvatordan önce mi yükseliyor (`07`; hiç koşulmamıştı) |
| `scripts/capraz_denetim.py` | Başlıktaki sayılar Uncertis'in koduyla ikinci kez |
| `polar_precursor.experiment.{main_run, pool, decision}` | Havuz kuralları, karar kuralı, etiket bekçisi, rapor |
| `polar_precursor.statistics.permutation` | Bütün fırtına permütasyonu; bir uyduluk 1000 tekrar dakikalar içinde |
| `polar_precursor.design.{layers, ladder}` | t0'da bilinmeyen sütunların yasağı; yeni basamaklar Db, B3m, Mm |
| `claims/`, `tests/test_ykn_claims.py` | Başlık sayısının dayandığı altı işlev için yedi YKN iddiası (`ykn test`) |

Denetim (28 Aralık, Linux): 180 test geçti (Python 3.12), 162 test geçti (3.10; YKN, Uncertis ve parquet testleri orada atlanır), ruff ve lint-imports temiz. mypy bu ortamda `main` dalında da 103 hata veriyor (numpy ve pandas tip dosyaları); sayı artmadı. Tam provanın raporu `kanit/prova_rapor_2026-12-28.md`. Gerçek veriyle yalnız 29 Ekim 2003 CHAMP günü denendi.

Yazılacak, sırayla (hiçbiri özet için gerekli değil):

1. **Sunum şekilleri** (özet kabul edilince): kutu başına kazanç, fırtına başına kazanç, sıfır dağılımı, epok haritası. Girdileri `results/ana_*` ve `results/epok_*` içinde.
2. **Epok duyarlılığı ±30 dk** (madde 16, ikincil).
3. **Gradient boosting** (madde 10, ikincil). Acelesi yok: doymalı tepkiyle yapılan sentetik denemede doğrusal modelin eksiği sahte kutup kazancı üretmedi (en çok +%0,11).
4. **Yörünge karşılığı**: yoğunluk hatasındaki azalma iz boyunca kaç metre (`08`, Sidera).

## YKN ve Uncertis nerede kullanıldı

- **YKN**: başlık sayısı, nedensellik, permütasyonun hızlı yolu ve yanlış pozitif oranı, karar kuralı, Holm, Dst seçimi. Kod değişince iddia "gösterilmedi"ye düşüyor; başlık formülü bilerek bozularak denendi, dört iddia düştü ve test itiraz etti. Kurulum ve komutlar `claims/README.md`.
- **Uncertis**: azalma, aralık ve Holm'ün bağımsız ikinci hesabı; işaret ve Wilcoxon testleri; BCa aralığının sınanması (yüzdelikten kötü çıktı, o yüzden kullanılmadı).
- Kullanılmayanlar ve neden: nedensellik araçları (DML, atlanan değişken yanlılığı) iddiaya uymuyor, iddia öngörü üzerine; konformal aralık ve iki uydunun meta-analizi yeni bir soru açar.

## Makale

EGU'dan sonra tam metin için: Annales Geophysicae (Liu ve ark. 2010, 2011'in dergisi), JSWSC, Space Weather. Seçim ana sonuçtan sonra.

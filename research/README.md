# Araştırma hatları

Bu depo tek bir makalenin kodu olarak başladı. Artık ortak bir tezgâhı ve onun üzerinde ilerleyen hatları var. Her hat bir soru sorar, bir makaleye dönüşebilir ya da kapanır. İkisi de sonuçtur.

<!-- hatlar: başı -->
| Hat | Soru | Önceki işler | Veri | Prova | Kayıt | Sonuç | Sıradaki adım |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [Kutup öncüsü](01_polar_precursor/README.md) | Kutuptan geçerken ölçülen yoğunluk, alçak enlemin 1-4,5 saat sonraki yoğunluğu hakkında, sürücülerin ve aracın kendi geçmişinin bilmediği bir şey söyler mi? | geçti | yarım | geçti | açık | açık | Kyoto'nun 2006-2015 Dst dosyaları ve 23 numaralı planın onayı; sonra tek ana koşu. |
| [Mars: bir sonraki geçiş](02_mars_next_pass/README.md) | Mars yörüngesindeki bir araç, bir sonraki alçak geçişte karşılaşacağı yoğunluğu ne kadar önceden bilebilir; kendi son geçişleri, yere bağlı dalgalar, Güneş ve toz buna ne katar? | yarım | açık | geçti | açık | açık | MAVEN kayıtlarını indir (cdaweb), geometriye bakıp yüksekliği sabitle, kör prova, sonra açık dönemde keşif. |
| [Ölçümün erimi](03_measurement_reach/README.md) | Bir uydunun şimdi ölçtüğü yoğunluk sapması, kaç saat sonrası ve kaç derece ötesi için hâlâ bilgi taşır; tahmini iyileştirmek için daha çok uydu mu gerekir, daha taze veri mi? | yarım | yarım | geçti | açık | açık | Sonucu iki ayrı uyduda sınamak: önce ana koşu bitince CHAMP ile GRACE-A, sonra Swarm A, B ve C. |
<!-- hatlar: sonu -->

Tabloyu `python scripts/hatlar.py yaz` yazar; kaynağı her hattın `line.toml` dosyasıdır.

## Ortak soru ve ortak tezgâh

Hatların hepsi aynı türden soru sorar: **elimdeki bir ölçüm, daha sonrası ya da başka bir yer hakkında, zaten bildiklerimin üstüne ne söyler?** Bu yüzden aynı araçları kullanırlar:

| Araç | Ne yapar | Nerede |
| --- | --- | --- |
| Basamaklar | Bir modelin neyi bildiğini ve ne zaman bildiğini adıyla yazar; iki model yalnız sorulan bilgiyle ayrılır | `measurement_value.steps` |
| Bloklu tahmin | Bir bloğu (fırtına, altmış sol) yalnız öteki bloklarda öğrenen model tahmin eder | `measurement_value.bench` |
| Yanıt kuralı | Kazanç en az %3, aralığın tamamı sıfırın üstünde, p < 0,05; aralık %3'ün altında biterse "yok", arada kalırsa "karar yok" | `measurement_value.bench` |
| Yanılma oranı | Yanıtı bilinen dünyalarda her yanıtın kaç kez çıktığı | `measurement_value.rates` |
| Emniyet payı | Daha küçük bir hatanın, sınırı aşmaması gereken bir araç için ne demek olduğu | `measurement_value.margins` |

Tahmin motoru ve aralıklar kutup hattının sınanmış kodudur (`polar_precursor.validation`, `polar_precursor.statistics`). Yeni paketler onu kullanır; o, yeni paketleri tanımaz. `lint-imports` bunu denetler.

## Beş kapı

1. **Önceki işler.** Aynı sorunun yanıtı var mı? Arama sözcükleri, tarih ve bulunanlar `PRIOR_ART.md` içinde. "Bulamadım" ile "yok" aynı şey değildir; hangisi olduğu yazılır.
2. **Veri.** Gerçek bir dosya okuyucudan geçti mi? Biçimi görülmemiş bir dosya için okuyucu yazılmaz.
3. **Prova.** Analiz, yanıtı bilinen dünyalarda doğru yanıtı veriyor mu, ve olmayan bir şeyi kaç kez buluyor?
4. **Kayıt.** Sorular, eşikler ve kapalı veri sonuçtan önce etiketle sabitlenir. Provası geçmeyen hat kaydedilemez.
5. **Sonuç.** Tek koşu. Keşif sayıları sonuç değildir ve her yerde "keşif" diye yazılır.

Hattı düşürecek sonuç baştan yazılır (`refutes`). Bir hattın kapalı verisi öteki hatlara da kapalıdır.

## Yeni hat açmak

```bash
mkdir research/04_kisa_ad            # line.toml, README.md, PRIOR_ART.md, PROTOCOL.md, RESULTS.md
python scripts/hatlar.py             # eksikleri söyler
python scripts/islevler.py yaz       # yeni işlevleri deftere "?" sınıfıyla ekler
```

Her açık işlevin bir dayanağı olur: yayımlanmış bir kaynak, bir veri tanımı ya da hattın protokolü ([kurallar](../science/README.md)).

## Elenen ve bekleyen fikirler

| Fikir | Durum | Neden |
| --- | --- | --- |
| Azot oksit soğuması fırtınanın sonunu haber verir mi? | elendi | 2026'da 269 fırtınayla aynı sınama yayımlandı (ön baskı, Zenodo 10.5281/zenodo.25046042) ve kesin yanıt çıkmadı. Aynı veriyle yeni bir şey söylenemez |
| Mars'ın alt atmosferini makine öğrenmesiyle tahmin etmek | elendi | 2026'da en az üç geniş model var (MarsNet, Aircast-Mars, Mars-ENS); tek kişilik bir iş onlara bir şey katmaz |
| Hangi bilgi önce haber verir: kutup, güneş rüzgârı, geçmiş geçiş? | bekliyor | Kutup hattının ana koşusu bitince aynı veriyle sorulabilir |
| 350 km için kurulan model 250 km'de ne kadar yanılır? | bekliyor | Çok alçak yörünge araçları için değerli; açık ölçüm az (GOCE, CHAMP'in son ayları) |
| Venüs'te hava freni | bekliyor | Yöntem Mars hattıyla aynı; önce o hattın gerçek veride işlemesi gerekir |

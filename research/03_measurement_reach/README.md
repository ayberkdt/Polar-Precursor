# Ölçümün erimi

Bir uydu beklenenden %20 fazla havayla karşılaştı. Bu, üç saat sonra dünyanın öteki yanında uçan bir başka uyduya ne söyler?

**Soru.** Ölçülen sapma kaç saat sonrası ve kaç derece ötesi için hâlâ bilgi taşır? Tahmini iyileştirmek için daha çok uydu mu gerekir, daha taze veri mi?

**Neden önemli.** Sürüklenmeyi ölçen takımyıldızlar tasarlanıyor. Kaç yörünge düzlemi gerektiği ve verinin kaç saatte inmesi gerektiği aynı bütçeden ödenir. İkisini aynı terazide tartan, ölçümden çıkarılmış bir sayı bulamadım ([önceki işler](PRIOR_ART.md)).

**Nasıl.** Sapma, `ln(ölçülen / modelin beklediği)`, dört parçaya ayrılır: bütün küre için aynı olan ve zamanla sönen, bir bölgeye ait olan ve hem zamanla hem uzaklıkla sönen, bir bölgede olay boyunca kalan, ve gürültü. Parçaların büyüklüğü ve ömrü fırtınalardan en çok olabilirlikle bulunur; aralıklar fırtınalardan gelir. Sonra bir uydu saklanır ve ötekinden tahmin edilir: gerçek hata, kovaryansın söz verdiği hataya uyuyor mu?

![Keşif](kanit/erim_kesif_msis_2027-01-01.png)

*Keşif: CHAMP, 2001-2005 pilotunun gördüğü 30 fırtına. Solda iki ölçümün benzerliği, sağda ona göre hesaplanan tahmin hatası.*

Keşfin sayıları ve sınırları [RESULTS.md](RESULTS.md), kurallar [PROTOCOL.md](PROTOCOL.md) içinde.

```bash
P="python scripts/olcum_erimi.py"       # PYTHONPATH=src
$P dunyalar --tekrar 40                 # yanıtı bilinen dünyalar; veri gerekmez
$P kesif                                # CHAMP, yalnız açık fırtınalar, NRLMSIS 2.1'e göre
$P kesif --model jb2008                 # JB2008'e göre
$P kesif --enlem 60                     # kutup yayları olmadan
```

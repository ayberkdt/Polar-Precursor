# Mars: bir sonraki geçiş

Mars çevresinde alçaktan uçan bir araç her turda atmosfere değer. Ne kadar gazla karşılaşacağını önceden bilmez: aynı araç bir turdan ötekine %15 ile %40 arasında değişen yoğunluk ölçer. Hava freni yapan bir araç bu yüzden sınırın epey altında uçar ve yörüngesini daha çok geçişte küçültür.

**Soru.** Araç bir sonraki geçişin yoğunluğunu ne kadar önceden bilebilir? Kendi son geçişleri, yere bağlı dalgalar, Güneş'in morötesi ışığı ve alt atmosferdeki toz buna ne katar?

**Neden şimdi.** MAVEN'in görevi 3 Haziran 2026'da resmen bitti. On bir yıllık kayıt artık tamam; içinde bir toz fırtınası yılı (2018) ve bütün bir güneş çevrimi var. Aynı soruyu soran ve makine öğrenmesi kullanan bulabildiğim tek çalışma, uçuş verisi yerine model çıktısıyla eğitilmiş ([önceki işler](PRIOR_ART.md)).

## Beş model, beş soru

| Model | Ne bilir |
| --- | --- |
| iklim | mevsim, yerel saat, enlem, Güneş'in yüksekliği |
| hafıza | iklim + aracın son geçişleri |
| hafıza ve dalga | hafıza + yere bağlı duran dalgaların hedefteki evresi |
| hafıza ve Güneş | hafıza + Mars'taki morötesi ışık |
| hafıza ve toz | hafıza + bir önceki günün tozu |

1. Son geçişler iklimden fazlasını söyler mi, kaç sol sonrasına kadar?
2. Yere bağlı dalgalar birbirini izleyen geçişleri ayırır mı?
3. Günün morötesi ışığı, onun ısıttığı geçişlere bir şey ekler mi?
4. Toz, geçişlerin göstereceği değişikliği önceden haber verir mi?
5. Hepsi birden, bugünkü uygulamadan (son geçişi tekrarlamak) ne kadar iyi? Aynı riskle kaç frenleme geçişi kazandırır?

Kurallar [PROTOCOL.md](PROTOCOL.md), eldeki sayılar [RESULTS.md](RESULTS.md) içinde.

## Çalıştırmak

```bash
P="python scripts/mars_gecis.py"        # PYTHONPATH=src
$P dunyalar --tekrar 60                 # ağ gerekmez
$P indir 2014-10-15 2016-12-31          # NASA CDAWeb; parça parça iner, yalnız geçişler saklanır
$P geometri                             # hangi yükseklik kaç geçişte ölçülmüş; yoğunluk yazmaz
$P kor                                  # gerçek geçişler, uydurma yoğunluk
$P kesif                                # gerçek yoğunluk, yalnız açık dönem
```

GitHub'da "Mars, first look" iş akışı (`mars_kesfi.yml`) aynı adımları bulutta yapar. Actions sayfasından elle başlatılır; gerçek yoğunluğa ancak kutusu işaretlenirse bakar.

## Sınırı

MAVEN'in kaydı 150-220 km'de başlar; hava freni 95-150 km'de yapılır. Bu yüzden kazanılan geçiş sayısı MAVEN yüksekliğindeki hatalardan hesaplanmış bir ölçektir, bir görev planı değildir. Frenleme yüksekliğinin sınaması eski araçların (MGS, Odyssey, MRO) ivmeölçer geçişleriyle ayrıca yapılır.

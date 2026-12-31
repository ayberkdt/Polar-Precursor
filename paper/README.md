# paper/ — makale iskeleti ve sunum planı

Burada yazarın cümlesi yok: bölüm başlıkları, hangi tablonun ve şeklin nereye gireceği ve sayıların nereden geleceği var. Gri köşeli parantezler ne yazılacağını ve dayanağının hangi plan olduğunu söyler; hepsi silinmeden metin bitmiş sayılmaz.

| Dosya | İş |
| --- | --- |
| `main.tex` | İskelet. Tablolar, şekiller ve sayılar tek bir koşu klasöründen gelir (`\run`); dış sınama koşulduysa onunkiler `\dis`'ten |
| `references.bib` | Kaynakça. Her kaydın üstünde künyenin nerede okunduğu yazar; ezberden yazılmış kayıt yok. Bir kaydın (Sivadas 2026) sayfa numarası eksik |
| `sunum_plani.md` | EGU posteri ya da PICO: hangi şekil, hangi sırayla |

## Derleme

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py sekiller results/ana_<tarih>   # şekiller + makale/
cd paper && latexmk -pdf main.tex      # önce \run satırını koşu klasörüne çevir
```

Sayıyı elle yazma: `\ppMOverBThreePercent` gibi komutlar `makale/sayilar.tex` içinde. Koşu değişince metin kendiliğinden değişir. Sentetik koşuyla derlenen her tabloda ve şekilde "SYNTHETIC DATA, NOT A RESULT" yazar.

## Kurallar

- **EGU özeti**: metnin içeriğini yapay zeka yazamaz, dil düzeltmesi serbest (`plans/16`). Bu klasördeki gri notlar da özet metnine kopyalanmaz.
- **Dergi**: yapay zeka kullanımını nasıl istediğine gönderimden önce bakılır; iskelette yeri ayrılı. Kod Claude ile yazıldı, bu söylenir.
- **Başlık**: "kutup bilgisi" ancak H1b (Mc, B3c'ye karşı) geçerse kullanılır (`plans/17`).
- **JB2008 kodu**: SET'in izni netleşmedi; kod 29 Aralık 2026'dan beri herkese açık depoda. Makale gönderilmeden ya izin alınır ya da kod çıkarılır (`plans/18`, "Lisans").

# Kaynaklar, işlevler, türetmeler

Bu klasör üç soruya yanıt verir: **bu sayı hangi kaynaktan geliyor, o kaynak ne kadar okundu, kod değişince ne düşer?** Biçimler [YKN](https://github.com/ayberkdt/YKN)'ninkilerdir; testler YKN olmadan da koşar.

| Dosya | Ne |
| --- | --- |
| `references.json` | Kaynak deposu. Her kaynağın bir `REF-…` numarası, yazarı, yılı ve varsa DOI'si |
| `doi_istisnalari.json` | Kataloğun yanlış ya da eksik olduğu kayıtlar: taramanın ne dediği ve neden kaydın değişmediği |
| `sources/*.method.json` | `polar_precursor` ve `space_environment` işlevlerinin kaynakları. Kodları ana koşudan önce değişmesin diye ayrı dosyada |
| `functions.csv` | İşlev defteri: her açık işlevin sınıfı, dayanağı ve parmak izi |
| `FUNCTIONS.md` | Defterin okunur hali; `python scripts/islevler.py tablo` yazar |
| `theories/*.theory.toml` | Formüllerin türetmeleri. YKN hem türetmeyi hem de işlevin o formülü hesapladığını kesin cebirle denetler |

Yeni paketlerde (`mars_thermosphere`, `measurement_reach`, `measurement_value`) kaynak, işlevin hemen üstünde `@source(...)` satırındadır.

## Alışkanlık: yeni bir işlev yazarken

1. Kaynağı depoya ekleyin (`references.json`). DOI'yi yalnız bir sayfada gördüyseniz yazın.
2. İşlevin üstüne `@source("REF-…", where=…, relation=…, note=…)` koyun. `where` denklem, tablo ya da sayfadır; **metni açmadıysanız `where=None`** bırakın ve notta söyleyin.
3. `python scripts/islevler.py yaz` işlevi deftere ekler. Sınıfını elle yazın:

| Sınıf | Dayanağı |
| --- | --- |
| `published` | yayımlanmış formül, yöntem ya da model: `REF-…` |
| `data` | bir veri ürününün tanımı: `REF-…` |
| `own` | bu projenin kendi tanımı: yazıldığı plan ya da protokol dosyası |
| `elementary` | kaynak gerektirmeyen matematik: ne olduğu |
| `plumbing` | kendi formülü olmayan iş: gerekçe |

4. Formül kısaysa türetmesini `theories/` altına yazın ve `[code.…]` ile işleve bağlayın.

`tests/test_function_ledger.py` şu durumlarda düşer: defterde olmayan işlev, sınıfsız işlev, kaynağı depoda olmayan alıntı, hiçbir testin adını anmadığı formül, ve **kaynağıyla karşılaştırıldıktan sonra kodu değişen işlev**. Sonuncusu için formülü kaynağıyla yeniden karşılaştırıp `python scripts/islevler.py onayla <işlev>` yazın.

## Komutlar

```bash
python scripts/islevler.py          # denetim
python scripts/islevler.py tablo    # FUNCTIONS.md
ykn check --offline                 # depo, kaynak dosyaları, türetmeler
ykn theory check science/theories   # türetmeler doğru mu, kod onları mı hesaplıyor
ykn read <işlev>                    # kodu çalıştırmadan formül olarak yazar
ykn refs verify --online            # DOI'leri Crossref ve DataCite'ta arar (ağ gerekir)
```

Son komutu GitHub'da "sources" iş akışı (`kaynakca.yml`) koşar; yanıt o koşunun sayfasında görünür. Koşu, açıklanmamış her uyuşmazlıkta düşer. Önce künyeye bakın: hata bizdeyse `references.json` düzelir. Hata katalogdaysa (bozuk yazar listesi, başka kurumda kayıtlı DOI, çevrimiçi çıkış yılı) kayıt ona uydurulmaz; `doi_istisnalari.json` içine gerekçesiyle yazılır. İstisna yalnız yazılı olan yanıtı kapsar (`scripts/doi_denetimi.py`).

## Sınırı

- Kaynakların çoğu **okunmadı**: `review` alanı `pending`, `where` boş. Künyelerin bir kısmı ezberden yazıldı ve `unchecked` durumda; DOI taraması onları sınar.
- Türetme, formülün doğru türetildiğini ve kodun onu hesapladığını gösterir. Varsayımların atmosferde geçerli olduğunu göstermez.
- Defter "test adını anıyor" der; testin yeterli olduğunu söylemez.

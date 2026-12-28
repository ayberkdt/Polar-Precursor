# İddialar (YKN)

Bildiriye giren sayıların dayandığı işlevler için neyin, hangi durumlarda gösterildiği. İddia `*.method.json` dosyasında, testi `tests/test_ykn_claims.py` içinde.

| İşlev | Ne iddia ediliyor | Beklenen değer nereden |
| --- | --- | --- |
| `relative_rmse_reduction` | Başlık sayısının formülü | elle |
| `layer_a_violations` | A katmanı t0'dan sonrasını görmüyor | t0 sonrası veri değiştirilip bakılır |
| `permutation_test` | Hızlı değiş tokuş, yeniden uydurmayla aynı; yanlış pozitif oranı | satır satır çapraz doğrulama; 150 sentetik tekrar |
| `decide`, `holm_adjust` | Karar kuralı, Holm | elle |
| `latest_complete_hour` | t0'da bilinen son Dst | veri dosyasının kendisi |
| `moment_cross_validate` | Toplamlarla çözülen ridge, satırlarla çözülenle aynı | ikinci uygulama |
| `lagged_blocks` | Gecikmesiz geçmiş tasarımdakiyle aynı; geç veri t0 - gecikmeden sonrasını görmüyor | `build_design`; değiştirilmiş veri |
| `storm_quantile` | Yeni fırtına için aralık genişliği | elle |
| `jb2008_density` | pyatmos ile aynı yoğunluk | pyatmos 1.2.7'nin saklı değerleri |
| `forecast_columns` | Yayımlanmış model öngörüsü t0'dan sonraki indeksi görmüyor | değiştirilmiş veri |

```bash
python -m pip install "git+https://github.com/ayberkdt/YKN@369285cdce2e6f6f46a3d71a939377ec3ac234f7"
python -m pip install "git+https://github.com/ayberkdt/uncertis@40f68f919a64dec83af5daa7f5f3189b0c1bd853"   # scripts/capraz_denetim.py
ykn test                                        # testleri koşar, neyin gösterildiğini söyler (~1 dk)
ykn test --no-run                               # koşmadan: hangi iddia kod değiştiği için düştü
ykn export --format paper --output results/ykn  # varsayımlar ve iddialar tablosu, ek için
```

İkisi de Python 3.11 ister ve `uv.lock` içinde değildir; yoksalar testleri atlanır. Kayıtlar `.ykn/` ve `.science/` altındadır, depoya girmez.

"Gösterildi", yalnız adı geçen durumlarda kodun beklenen değerle uyuştuğunu söyler. Verinin ya da sorunun doğru olduğunu söylemez.

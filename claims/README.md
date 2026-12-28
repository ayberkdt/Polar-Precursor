# İddialar (YKN)

Bildiriye giren sayının dayandığı işlevler için neyin, hangi durumlarda gösterildiği. İddia `*.method.json` dosyasında, testi `tests/test_ykn_claims.py` içinde.

```bash
python -m pip install "git+https://github.com/ayberkdt/YKN@369285cdce2e6f6f46a3d71a939377ec3ac234f7"
python -m pip install "git+https://github.com/ayberkdt/uncertis@40f68f919a64dec83af5daa7f5f3189b0c1bd853"   # scripts/capraz_denetim.py
ykn test                                        # testleri koşar, neyin gösterildiğini söyler (~1 dk)
ykn test --no-run                               # koşmadan: hangi iddia kod değiştiği için düştü
ykn export --format paper --output results/ykn  # varsayımlar ve iddialar tablosu, ek için
```

İkisi de Python 3.11 ister ve `uv.lock` içinde değildir; yoksalar testleri atlanır. Kayıtlar `.ykn/` ve `.science/` altındadır, depoya girmez.

"Gösterildi", yalnız adı geçen durumlarda kodun beklenen değerle uyuştuğunu söyler. Verinin ya da sorunun doğru olduğunu söylemez.

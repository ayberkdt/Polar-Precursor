# results/ — koşu çıktıları

Her koşu kendi klasörüne yazar: `results/<yapilandirma>_<YYYYMMDD>/`. Klasör
`.gitignore` ile dışarıdadır; yalnız bu README depodadır. Git'e girecek olan,
kanıt niteliğindeki özet metinlerdir ve onlar `plans/kanit/` altına kopyalanır
(örnek: `plans/kanit/iskelet_testi_cikti_2026-10-06.txt`).

Bir koşu klasörünün içeriği:

| Dosya | Üreten | İçerik |
| --- | --- | --- |
| `manifest.json` | `polar_precursor.experiment.manifest.build_manifest` | git commit (+dirty), yapılandırma ve SHA-256 özeti, Python/numpy/pandas sürümleri, kullanılan veri dosyalarının SHA-256'ları, tohumlar |
| `design.parquet` | `polar_precursor.design.build_design` | tasarım matrisi: örnek başına hedef, girdiler, grup, sınıf, öngörü süresi kutusu |
| `predictions.parquet` | `polar_precursor.validation.cross_validate` | fırtına dışı kat tahminleri, model başına sütun; kat kimliği |
| `per_storm.csv` | `polar_precursor.metrics.per_storm_losses` | fırtına × model MSE tablosu, örnek sayısı, sınıf |
| `scores.csv` | `polar_precursor.metrics.report_table` | model × öngörü kutusu × sınıf: artık ortalaması/SD, RMSE, korelasyon, beceri |
| `peaks.csv` | `polar_precursor.metrics.peak_errors` | fırtına başına tepe genliği ve zamanlama hatası |
| `primary.txt` | `ExperimentResult.primary_line` | tek satır: göreli RMSE azalması, %95 aralık, permütasyon p, G |

`scripts/ana_analiz.py` koşuları (`ana_*`, `kesif_*`, `prova_*`) ayrıca `numbers.json` (metne girebilecek
sayılar), `decision.csv` (kayıtlı karşılaştırmalar ve karar), `pool.csv`, `pairs.csv`, `lead.csv`,
`satellites.csv`, `subsets.csv`, `severity.csv`, `instants.csv` (kazancı en çok oynatan tek tek
öngörü anları) ve `null.csv` yazar; `prova_*` ve `ikiz/` sentetiktir ve bulgu değildir. `ana_*` ve `kesif_*` kendi geçişlerini (`passes.parquet`) ve fırtına tablosunu
(`storms.csv`) da taşır: hazırlık sonradan yenilense bile ikincil analizler o koşunun verisini okur.
Koşudan sonraki komutlar aynı klasöre ekler:

| Klasör | Komut | İçerik |
| --- | --- | --- |
| `genis/` | `ana_analiz.py genislet <koşu>` | `sorular.csv`: beş araştırma sorusunun yanıtı, `hipotezler.csv`: bütün hipotezler, tutmayanlar dahil, `unseen.csv`: aynı beş soru yalnız pilotun görmediği kümelerde, `latitudes.csv`: hangi enlem, ne kadar önceden (`plans/19`), `l1_lead.csv`: bütün modeller L1'in ölçtüğü ama henüz varmamış rüzgarı da bilseydi, `engineering.csv`: yayımlanmış modellerin yanında yoğunluk, sürüklenme ve tepe hatası (`plans/23`); ikincil analizlerin tabloları, `rapor.md`, `durum.json`; hatalı parça `hata_*.txt` (`plans/18`) |
| `sekiller/` | `ana_analiz.py sekiller <koşu>` | 18 şekil (tek uydulu koşuda 17), PDF ve PNG |
| `makale/` | aynı komut | `sayilar.tex` (her sayı bir komut) ve LaTeX/Markdown tabloları (`paper/README.md`) |
| `capraz_denetim.md` | `capraz_denetim.py <koşu>` | aynı sayılar Uncertis'in koduyla |
| `../<koşu>_paket.zip` | `ana_analiz.py paket <koşu>` | küçük dosyaların hepsi; paylaşılacak olan bu |

Öteki hatların koşuları: `mars_dunyalar_*`, `mars_kor_*`, `mars_kesif_*` (`scripts/mars_gecis.py`) ve `erim_kesif_*`
(`scripts/olcum_erimi.py`). Her birinde `rapor.md`, tablolar ve `manifest.json`; kanıt olarak saklananlar
`research/<hat>/kanit/` altına kopyalanır.

`results/ana/` hazırlanmış veridir (tasarım, geçişler, iz önbelleği, günlük), koşu değildir.

Yeniden üretme kuralı: aynı `manifest.json` içindeki commit'e dönüp aynı
yapılandırma dosyasıyla koşmak aynı sayıları vermelidir (tohumlar
yapılandırmada; bootstrap ve permütasyon `numpy.random.default_rng(seed)`).
Sayı değişiyorsa önce `config_digest` ve veri özetleri karşılaştırılır.

Pilot (`configs/pilot.toml`) sonrası yalnız ön kayıt belgesinin 9. maddesi
("en küçük anlamlı etki") yazılır; başka hiçbir ayar değişmez (`plans/07`).

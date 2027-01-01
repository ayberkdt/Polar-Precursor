# Polar Precursor

Üst atmosferde ölçülen bir şey, daha sonrası ya da başka bir yer hakkında, zaten bildiklerimizin
üstüne ne söyler? Bu depo o sorunun ortak araçlarını ve onunla ilerleyen araştırma hatlarını tutar.
Her hat bir makaleye dönüşebilir ya da kapanır; kapıları ve kuralları [`research/`](research/README.md) içinde.

| Hat | Soru | Durum (1 Ocak 2027) |
| --- | --- | --- |
| [Kutup öncüsü](research/01_polar_precursor/README.md) | Kutupta ölçülen yoğunluk, alçak enlemin 1-4,5 saat sonrasını haber verir mi? | Kör prova tamam; ana koşu onay ve Kyoto dosyalarını bekliyor. EGU 2027 |
| [Mars: bir sonraki geçiş](research/02_mars_next_pass/README.md) | Mars'ta bir araç, bir sonraki alçak geçişin yoğunluğunu ne kadar önceden bilebilir? | Yöntem yanıtı bilinen dünyalarda sınandı; MAVEN verisi henüz inmedi |
| [Ölçümün erimi](research/03_measurement_reach/README.md) | Bir ölçüm kaç saat ve kaç derece öteye söz söyler; daha çok uydu mu, daha taze veri mi? | CHAMP'in 30 açık fırtınasında keşif: bölgesel hata 2-3 saatte ve 35-40 derecede sönüyor. İki uyduda sınanmadı |

Her açık işlevin bir dayanağı vardır: yayımlanmış bir kaynak, bir veri tanımı ya da yazılı bir
protokol ([`science/`](science/README.md)).

## Kutup öncüsü

CME fırtınalarında bir uydunun kutup geçişleri, alçak enlem termosfer yoğunluğunun
1-4,5 saat sonraki değerini, sürücülerin ve uydunun öteki enlemlerde ölçtüklerinin ötesinde ne
kadar iyi öngörtür, ve bu kazanç nereden gelir? CHAMP ve GRACE ivmeölçer yoğunlukları,
2001-2015.

| Araştırma sorusu ([`plans/19`](plans/19_arastirma_sorulari.md)) | Keşif: CHAMP, 24 küme |
| --- | --- |
| **1. Değer.** Öngörü hatası ne kadar azalıyor? | +%10,7 [+7,5, +14,4]; onay bekleyen kuralla (`plans/23`, madde 2) +%9,5 [+7,2, +12,0] |
| **2. Kutba özgülük.** Aynı altı saatin alçak ve orta enlemi de bilinince ne kalıyor? | +%1,9 [+0,8, +2,8]; ölçüt %3 |
| **3. Öncülük.** Kutup önden mi gidiyor, yoksa bütün enlemler birlikte mi oynuyor? | Önde: kazanç süreyle büyüyor, +4,0 puan [+2,3, +5,5] |
| **4. Atmosfer mi, alet mi?** Kutbu başka bir uydu ölçünce kazanç kalıyor mu? | Bakılmadı |
| **5. Kaçan enerji mi?** Enerji ölçüleri de tabandayken kazancın ne kadarı kalıyor? | %68 [35, 99]; üçte iki sınırına göre karar verilemedi |

Keşfin en açık sonucu tek şekilde: ne kadar uzağa bakılırsa, haber o kadar kutba yakın enlemde
([`fig17`](plans/kanit/kesif_enlem_2026-12-30.png)). Keşif, pilotun gördüğü fırtınalardır; doğrulama
ana koşuyla gelecek.

### Durum (31 Aralık 2026)

- Veri erişimi doğrulandı (ESA/TU Delft CDF, OMNI, GFZ, Kyoto, SET, SILSO,
  Richardson-Cane); okuyucular gerçek veri kesitleriyle test ediliyor.
- Referans model tanımı ölçüldü: NRLMSIS 2.1, her Ap diliminde 4.
- Fırtına kataloğu kurucu, şok ve epok kuralları, sürücü/indeks/geometri
  öznitelikleri, geçiş bölütleme ve örnek kurucu yazıldı; hepsi 29 Ekim 2003
  CHAMP günü üzerinde sınandı.
- Deney katmanı yazıldı (`polar_precursor`): model merdiveni B0-M (ridge),
  fırtına gruplu iç içe çapraz doğrulama, küme bootstrap, tabakalı permütasyon,
  güç; sentetik iskelet testi plan 07'deki iki ölçütle koşuldu
  (`plans/kanit/iskelet_testi_cikti_2026-10-06.txt`).
- Gerçek veri hattı uçtan uca çalışıyor: CDF → QD → sakin NRLMSIS referansı →
  parçalar → örnekler → fırtına tablosu → tasarım matrisi ve koşu kaydı, 29 Ekim
  2003 gününde ölçüldü (`plans/kanit/uctan_uca_2003_10_29_cikti.txt`).
- Pilot koşuldu (CHAMP 2001-2005, 30 fırtına kümesi, 20 525 örnek): M vs B3 göreli
  RMSE azalması +6,0 % [+3,3, +9,9], 28 Aralık koduyla +8,4 % [+6,6, +10,2]; kazanç 105-270 dk
  kutularında (`plans/14_pilot_2001_2005.md`). Statü: keşif, ön kayıt öncesi.
- Ana analiz, yanındaki bütün karşılaştırmalar ve şekiller yazıldı (28 Aralık 2026); sentetik ham
  dosyalarla baştan sona, gerçek veride yalnız **keşif** olarak koştu (CHAMP, pilotun kümelerinden 24'ü):
  M / B3 +%10,7 [+7,5, +14,4], Mc / B3c +%1,9 [+0,8, +2,8]; ham dosyalardan, projenin kodu olmadan
  yapılan ikinci hesap aynı yanıtları veriyor; M / B3'teki farkı (+%9,3) çoğunlukla tek bir öngörü anından
  (`plans/18`). Ana analiz koşulmadı. Ön kayıt sürüm 1 onaylı
  ([`plans/15`](plans/15_on_kayit_taslagi.md)), sürüm 2 öneri ([`plans/17`](plans/17_on_kayit_surum2_onerisi.md));
  EGU 2027 planı [`plans/16`](plans/16_egu27_plani.md), karşılaştırmalar [`plans/18`](plans/18_genisletilmis_analizler.md).
- **M / B3 kazancı tek başına "kutup bilgisi" demek değil:** M, kutuptan hiçbir bilgi gelmediğinde de
  B3'ü geçiyor, çünkü daha çok ölçüm görüyor ve doğrusal tabanı onarıyor (`plans/18`). Kontrolü
  B3c → Mc; keşifte kazancın beşte birinden azı ona karşı da kalıyor.
- Ekimdeki pilotta 20 525 satırın 501'i yinelenmişti ve F10.7 taraması yoktu; ikisi de düzeldi
  (`plans/14`, son bölüm).
- Ana koşunun bütün gerçek dosyaları **kör** denendi (31 Aralık): 802 yoğunluk günü açıldı, ana analizin
  tamamı bunların 102 kümesinde uydurma yoğunlukla 34 dakikada bitti. Ölçülmüş yoğunlukla puan
  hesaplanmadı ([`plans/20`](plans/20_kosu_oncesi_sinavlar.md)). Ana koşu beş soruyu, pilotun görmediği
  78 kümenin hatasıyla bir kez daha yanıtlayacak ([`plans/21`](plans/21_sorularin_sinavlari.md)).
- **Karar bekleyenler tek listede:** [`plans/23`](plans/23_onay_maddeleri.md). Ham veri ve gelecek bilgisi 31 Aralık
  akşamı kör denetlendi: 102 küme projenin kodu olmadan da çıkıyor; her kümede öngörü anından sonrası
  bozulunca hiçbir girdi değişmiyor ([`plans/20`](plans/20_kosu_oncesi_sinavlar.md)).
- Ana koşudan sonrası için bir **dış sınama** hazır ([`plans/22`](plans/22_dis_sinama_onerisi.md), öneri): eski
  fırtınalardan öğrenen modeller 2021-2026 fırtınalarında ve GRACE-FO'da. Hiçbir GRACE-FO yoğunluğuna
  bakılmadı.
- Henüz yok: danışman onayı, ana analiz, tez metni. Durum ve kararlar: [`plans/00_genel_bakis.md`](plans/00_genel_bakis.md).

## Yapı

```
00_ana_plan.md         Tez araştırma planı (kaynak belge)
plans/                 00-23 numaralı tasarım, durum ve karar belgeleri
plans/kanit/           Ölçüm betikleri ve çıktıları; plandaki her sayının kaynağı
configs/               Deney yapılandırmaları (pilot, main, dis_sinama), veri kaydı, yayımlanmış skorlar
research/              Araştırma hatları: soru, önceki işler, protokol, eldeki sayılar, kapılar
science/               Kaynak deposu, işlev defteri, formüllerin türetmeleri (YKN biçiminde)
paper/                 Makale iskeleti ve sunum planı; sayılar ve tablolar koşudan gelir
claims/                Başlık sayısının dayandığı işlevler için YKN iddiaları (isteğe bağlı)
scripts/               İndirme, veri denetimi, pilot ve ana analiz betikleri
src/space_environment/ Güneş ve jeomanyetik etkinlik paketi (aşağıda; Sidera'ya gidecek)
src/polar_precursor/   Tez hattı: merdiven, doğrulama, istatistik, sentetik, deney (plans/13)
src/measurement_value/ Hatların ortak tezgâhı: basamaklar, bloklu tahmin, yanıt kuralı, yanılma oranı
src/measurement_reach/ Ölçümün erimi: kovaryans, en çok olabilirlik, saklanan uydu, düzlem çizelgesi
src/mars_thermosphere/ Mars: saat, yörünge, MAVEN okuyucu, geçişler, dalgalar, öngörü tasarımı
tests/                 Gerçek veri kesitleri ve sentetik veriyle testler (tests/fixtures)
examples/              Sidera ortamında koşan örnek
sidera_merge/          Sidera'ya taşıma için kayıt, kaynakça ve veri kataloğu taslakları
data/                  Ham ve türetilmiş veri (depoda yok; data/README.md yerleşimi anlatır)
results/               Koşu çıktıları (depoda yok; results/README.md içeriği anlatır)
```

`space_environment` paketi Sidera'nın katman düzenini taşır ve
`lint-imports` ile korunur (`analysis | integration` → `physics` → `io` → `common`):

| Paket | İçerik | Sidera hedefi |
| --- | --- | --- |
| `io` | GFZ, OMNI (1 ve 5 dk), HAPI (Kyoto Dst, ACE), SET SOLFSMY/DTCFILE, Zenodo ısıtma, SILSO, ESA CDF yoğunluk okuyucuları | `sidera.io.space_weather` |
| `physics` | NRLMSIS indeks kuralları ve sağlayıcılar (ölçülen, sakin), JB2008 girdileri ve modeli, bağlaşım fonksiyonları, hafıza integrali, şok ve fırtına kuralları, fırtına evreleri, iz boyu hata, L1 gecikmesi, QD koordinatlar | `sidera.physics.atmosphere.space_weather`, `sidera.physics.space_environment` |
| `analysis` | Richardson-Cane kataloğu ve fırtına tablosu, öznitelik kurucular (sürücü, indeks, AE/PC, W05 ısıtma), geçiş bölütleme ve örnekler, yayımlanmış modeller öngörü olarak, güneş çevrimi bağlamı | `sidera.analysis.space_environment` |
| `integration` | Sidera `SpaceWeatherProvider` köprüsü | taşımada kalkar |

Tasarım ilkeleri: ağdan veri çekilmez, her dosya SHA-256 ile kaydedilir;
eksik değer doldurulmaz; birim ve çerçeve adın içindedir; tahmin anından
sonraki veri hiçbir özniteliğe sızmaz (test edilir). Ayrıntı:
[`plans/11_space_environment_modulu.md`](plans/11_space_environment_modulu.md),
Sidera entegrasyonu: [`plans/12_sidera_entegrasyon_tasarimi.md`](plans/12_sidera_entegrasyon_tasarimi.md).

`polar_precursor` paketi tezin araştırma kodudur ve `space_environment`'ın
üstünde durur (ters bağımlılık `lint-imports` ile yasak):

| Paket | İçerik |
| --- | --- |
| `config` | Ön kayıt düğmeleri (`configs/main.toml`), yapılandırma özeti |
| `design` | Sütun sözleşmesi, merdiven B0-M ve genişletilmiş basamaklar, tasarım matrisi, gecikmeli geçmiş, doymalı sürücü terimleri |
| `models`, `metrics` | Kapalı biçim ridge, gradient boosting; RMSE, korelasyon, beceri, fırtına başına kayıp, tepe hataları, μ ve σ |
| `validation` | Fırtına gruplu, epok sıralı katlar; 57 saat tampon denetimi; iç içe çapraz doğrulama, satırlarla ve fırtına toplamlarıyla iki ayrı uygulama |
| `statistics` | Küme bootstrap, bütün fırtına permütasyonu, güç, Holm, model güven kümesi, Diebold-Mariano, Clark-West, fırtına düzeyinde konformal aralık |
| `synthetic`, `twin` | Bilinen kutup katkılı sentetik tasarım tablosu; aynı şey ham dosya biçimlerinde |
| `experiment` | Hazırlık, ana koşu, karar kuralı, beş sorunun yanıtı, ikincil analizler, uydurma yoğunluklu kör dünyalar, dış sınama, şekiller, makale tabloları |

Ayrıntı ve ölçülen iskelet sonuçları: [`plans/13_deney_katmani.md`](plans/13_deney_katmani.md).

## Kurulum

Python 3.10-3.12. Ortam `uv.lock` ile sabittir:

```bash
uv sync --locked --inexact --extra dev --extra catalog --extra density --extra heating --extra reference --extra run --extra boost
```

`--inexact` listede olmayan paketi silmez; elle derlenmiş apexpy'yi korumak için gerekli.
`pip` ile de kurulur (`pip install -e ".[dev,catalog,density,heating,reference,run,boost]"`).

Ekler: `catalog` (openpyxl, Richardson-Cane xlsx), `density` (cdflib, ESA CDF), `heating` (h5py,
Zenodo arşivi), `reference` (pymsis, sakin NRLMSIS referansı), `run` (parquet ve şekiller), `boost`
(scikit-learn, gradient boosting), `magnetic` (apexpy; Windows'ta kaynak derleme, tarif `plans/04`).
Çekirdek yalnız numpy ve pandas ister.

## Denetimler

```bash
.venv/Scripts/ruff.exe check src tests examples scripts
.venv/Scripts/python.exe -m mypy
.venv/Scripts/lint-imports.exe
.venv/Scripts/python.exe -m pytest tests -q
.venv/Scripts/python.exe -m pytest tests -q -m chain   # sentetik yıl: ham dosyadan şekle, ~3 dk
.venv/Scripts/python.exe scripts/islevler.py           # her işlevin dayanağı var mı, formül değişti mi
.venv/Scripts/python.exe scripts/hatlar.py             # hatların kapıları ve eksikleri
```

Büyük ham dosyalara bağlı testler `requires_data` işaretlidir ve dosya yoksa
atlanır; Sidera köprüsü testleri Sidera kurulu değilse atlanır. Aynı kapılar
`.github/workflows/ci.yml` ile her push'ta koşar; bütün testler Linux'ta ve Windows'ta.
`.github/workflows/gercek_dosyalar.yml` elle başlatılır (Actions > "real files, blind" > Run workflow): ham
veriyi sağlayıcılardan indirir, her dosyayı denetler, ana analizin ve dış sınamanın kör provasını GitHub'ın
makinesinde koşar.

`mars_kesfi.yml` ("Mars, first look") MAVEN kayıtlarını aynı yolla indirip geçişleri keser ve provayı gerçek
yörüngelerde koşar; `kaynakca.yml` ("sources") kaynak deposunu, türetmeleri ve DOI'leri denetler.

Sentetik iskelet testi (plan 07; gerçek veride birincil test bundan önce koşulmaz):

```bash
PYTHONPATH=src .venv/Scripts/python.exe -m polar_precursor.experiment.skeleton --repeats 200 --out plans/kanit/iskelet_testi_cikti_2026-10-06.txt
```

## Ana analiz

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py ikiz      # sentetik yıl; veri istemez
PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_dst.py 2006 2015
PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_istege_bagli.py set heating
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py durum     # ne var, ne eksik
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py --icerik --kayit   # her dosyayı aç; kör
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py hepsi --pilot results/pilot_20261006
```

`hepsi` etiket istemeyen bütün adımları yapar (hazırlık, kör havuz sayımı, pilotun kümeleriyle
keşif, ikincil analizler, şekiller, zip, kör prova), ana koşudan önce ne eksik onu yazar ve yarıda
kalırsa aynı komutla sürer. **Kör prova** ana analizin tamamıdır: gerçek fırtınalar, yörüngeler ve
sürücüler, ama uydurma yoğunluk; onaydan önce koşulabilir ([`plans/20`](plans/20_kosu_oncesi_sinavlar.md)). Sonradan inen bir
yoğunluk günü, yenilenen bir indeks dosyası ya da değişen bir ayar varsa yalnız ona bağlı olanlar
yeniden yapılır; elle önbellek silmek gerekmez.

`scripts/kor_dunyalar.py 20` aynı kör denemeyi beş tür uydurma dünyada yirmişer kez koşar: kutuptan
hiçbir şeyin taşınmadığı üç tür, taşındığı iki tür. Beş sorunun kurallarının gerçek fırtınalarda ne
sıklıkta yanıldığını sayar. `--rastgele` ile dünyaların ayarları da rastgele çekilir. Fırtınalar bir
kez kurulur, sonra dünya başına saniyeler; kesilirse kaldığı dünyadan devam eder.

Onaydan sonra:

```bash
git tag on-kayit-v2
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py onkontrol --pilot results/pilot_20261006
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py kos --pilot results/pilot_20261006
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py genislet results/ana_<tarih>
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py sekiller results/ana_<tarih>
PYTHONPATH=src .venv/Scripts/python.exe scripts/capraz_denetim.py results/ana_<tarih>
```

`kos` yalnız ön kayıt etiketini taşıyan, değişikliksiz bir çalışma ağacında ve yalnız bir kez çalışır. Ondan sonra
gelen dış sınamanın (`dis`) kendi etiketi ve üç indirmesi var: [`plans/22`](plans/22_dis_sinama_onerisi.md). Bütün komutlar:
`ana_analiz.py --help`. Karşılaştırmaların ne sorduğu: [`plans/18`](plans/18_genisletilmis_analizler.md).

## Veri

Ham veri depoda değildir (`data/` yok sayılır). Kaynaklar, adresler ve indirilen
dosyaların özetleri `plans/01` ve `plans/02` içinde; her indirmenin SHA-256'sı
kanıt çıktılarında kayıtlıdır. Testler için gereken kesitler `tests/fixtures/`
altındadır ve bayt-birebir korunur (`.gitattributes`).

## Sidera ile ilişki

Paket, [Sidera](https://github.com/ayberkdt/sidera) astrodinamik çerçevesine
paralel geliştiriliyor ve aynı kod kurallarıyla yazılıyor. Sidera'nın
NRLMSIS adaptörü fırtına kipini bugün gerçek veriyle süremiyor; bu paketin
GFZ sağlayıcısı o boşluğu kapatıyor (`examples/storm_vs_quiet_nrlmsis.py`,
29 Ekim 2003 CHAMP izinde ölçüm). Taşıma kararı ve adımları `plans/12`.

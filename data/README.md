# data/ — ham ve türetilmiş veri (depoda yok)

Bu klasör `.gitignore` ile dışarıda tutulur; yalnız bu README depodadır. Analiz
kodu ağdan hiçbir şey indirmez; indirme ayrı betiklerin işidir ve SHA-256
`plans/kanit/indirme_kaydi_*.txt` dosyasına yazılır. Kopan indirme aynı komutla sürer, diskteki
tam dosyaya hiçbir betik dokunmaz. Testlerin gerek
duyduğu kesitler `tests/fixtures/` altında bayt-birebir saklanır; büyük dosyaya
bağlı testler `requires_data` işaretlidir ve dosya yoksa atlanır.

## Ne gerekli, ne eksik

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py          # diskte ne var, eksik nasıl gelir
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py --icerik # + her dosyayı aç, denetle (kör; ~5 dk)
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py --kayit  # + indiğinden beri değişen var mı
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py --ozet   # + bütün dosyaların SHA-256 listesi
```

Liste, adresler, lisanslar ve atıflar `configs/veri_kaydi.toml` içinde; ana analizin istediği klasörler:

| Yol | Zorunlu | Komut |
| --- | --- | --- |
| `raw/density/CHAMP/**` | evet | `indir_champ_pencereleri.py 2001 2010` |
| `raw/density/GRACE-A/**` | evet | `indir_champ_pencereleri.py 2002 2015 --satellite GRACE-A` |
| `raw/omni/yearly_min/omni_min<YYYY>.asc` | evet | `indir_omni_yillik.py 2001 2015` |
| `raw/kyoto/hour_dst_final_*` | evet | `indir_dst.py 2001 2015` |
| `raw/gfz/`, `raw/catalog/` | evet | `indir_indeksler.py` (fırtına listesi depodaki kopyadan, sürüm 5.1) |
| `raw/set/`, `raw/heating/` | hayır; yoksa JB2008 ve W05 karşılaştırmaları atlanır | `indir_istege_bagli.py set heating` |
| `raw/density/GRACE-FO/**` | yalnız dış sınama (`plans/22`) | `indir_champ_pencereleri.py 2021 2026 --satellite GRACE-FO` |
| `raw/omni/yearly_min/omni_min202[1-6].asc` | yalnız dış sınama | `indir_omni_yillik.py 2021 2026` |
| `raw/kyoto/hour_dst_2021…` | yalnız dış sınama; kesin seri 2020'de bitiyor | `indir_dst.py 2021 2026` |

Öteki hatların verisi (`research/`): ölçümün erimi aynı CHAMP, GFZ ve SET dosyalarını okur. Mars hattı MAVEN
kayıtlarını kendisi indirir (`mars_gecis.py indir 2014-10-15 2016-12-31`); ham parçalar silinir, geçişler
`interim/maven/gecisler_<yükseklik>km_*.parquet`, adresleri ve SHA-256'ları `interim/maven/parcalar.csv` içinde kalır.

## Yerleşim (6 Ekim 2026'da diskte olanlar; `find data/raw` ile okundu)

| Yol | İçerik | Kaynak (`plans/`) | Okuyucu |
| --- | --- | --- | --- |
| `raw/density/CHAMP/CH_OPER_DNS_ACC_2__<YYYYMMDD>T000000_<YYYYMMDD>T235959_0001.cdf` | Günlük 10 s yoğunluk, ESA/TU Delft V2 (şimdilik tek gün: 2003-10-29) | `01` | `space_environment.io.toleos.read_dns_acc_cdf` |
| `raw/docs/SW-TN-DUT-GS-129-01_TOLEOS_Product_Definition_Document.pdf` | Ürün tanım belgesi | `01` | — |
| `raw/omni/monthly_1min/omni_min<YYYYMM>.asc` | OMNI HRO 1 dk, aylık ASCII (2001-11, 2003-11, 2004-11, 2005-05, 2005-08) | `02` | `space_environment.io.omni.read_omni_hro(path, "1min")` |
| `raw/omni/yearly_5min/omni_5min<YYYY>.asc` | OMNI HRO 5 dk, yıllık (2003) | `02` | `read_omni_hro(path, "5min")` |
| `raw/gfz/Kp_ap_Ap_SN_F107_since_1932.txt` | GFZ günlük Kp/ap/F10.7 | `02` | `space_environment.io.gfz.read_gfz_daily` |
| `raw/kyoto/hour_dst_final_<start>_<end>.csv`, `hour_dst_final_info.json` | Kyoto Dst, HAPI CSV + info | `02` | `space_environment.io.kyoto.read_kyoto_dst_hapi` |
| `raw/ace/AC_H0_MFI_<start>_<end>.csv`, `AC_H0_SWE_…csv`, `*_info.json` | ACE MFI/SWEPAM, HAPI (CDAWeb) | `02` | `space_environment.io.ace` |
| `raw/set/SOLFSMY.TXT`, `raw/set/DTCFILE.TXT` | JB2008 indeksleri (SET) | `02` | `space_environment.io.set_jb2008` |
| `raw/heating/Heating_DeltaT.h5` (+ arşivin README ve örnek betikleri) | Weimer ve ark. 2023 ısıtma/ΔT, Zenodo 7667515 | `02`, `06` | `space_environment.io.weimer_heating` |
| `raw/silso/SN_m_tot_V2.0.txt`, `SN_ms_tot_V2.0.txt`, `TableCyclesMiMa.txt` | SILSO aylık, düzgünleştirilmiş, çevrim tablosu | `02` | `space_environment.io.silso` |
| `raw/catalog/icmetable2.xlsx` | Richardson-Cane ICME listesi | `05` | `space_environment.analysis.catalog.read_richardson_cane` |
| `derived/champ_track_20031029_60s.csv` | 60 s'ye indirgenmiş iz (test kesiti de buradan) | bu depo | `pandas.read_csv(..., index_col="time_utc", parse_dates=True)` |

`derived/design_cache`, `derived/track_cache` ve `derived/omni_min` önbellektir; silinirse
`ana_analiz.py hazirla` yeniden kurar. Silmek gerekmez: sonradan inen günler ve değeri değişen
sürücü ya da indeksler kendiliğinden fark edilir.

6 Ekim'den sonra inenler `plans/kanit/indirme_kaydi_2026-10-06.txt` ve `plans/14`'te. 2006-2015 Dst
28 Aralık'ta hâlâ eksikti.

Ham veri ve önbellekler C: sürücüsüne yazılmaz; proje D: üzerindedir
(`plans/00`). Türetilmiş her dosyanın üreten komutu ve kaynak dosya özetleri
`results/<kosu>/manifest.json` içinde kaydedilir (`polar_precursor.experiment.manifest`).

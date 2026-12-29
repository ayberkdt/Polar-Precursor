# 20 — Ana koşudan önce: ne sınandı, ne kaldı

29 Aralık 2026. Amaç: gerçek koşu, kodun bu dosyalarla ilk karşılaşması olmasın. Görülmemiş fırtınaların hiçbir puanına bakılmadı.

## Durum

| Ne | Nasıl sınandı | Sonuç | Kalan |
| --- | --- | --- | --- |
| **Windows** | (a) GitHub'ın Windows makinesi, `main` (`6b97480`), 28 Aralık: zincir testi. (b) Burada Windows Python 3.12.1 (Wine üstünde), kilit dosyasının Windows tekerlekleri, Türkçe dil ayarı (cp1254) | (a) geçti. (b) @@WIN@@ | apexpy'nin Windows derlemesi yalnız senin bilgisayarında |
| **İndirme betikleri** | Beş sağlayıcının canlı adresleri; kopan, reddeden, susan, yanlış dosya veren yerel sunucuya karşı 20 test | Adresler çalışıyor. Eski betiklerde altı kusur bulundu, düzeldi (aşağıda) | Baştan sona gerçek indirme: Dst 2006-2015 senin bilgisayarında ya da GitHub'da |
| **GRACE-A ve 2006-2015 dosyaları** | Ekim indirme kaydı, ESA'nın bugünkü listesi, buradaki gerçek dosyalar | 748 GRACE-A ve 531 CHAMP dosyasının hepsi ESA'nın listesindeki tam boyda; OMNI'nin on beş yılı dakikası dakikasına tam; Kp, ap, Hp30, F10.7, JB2008 indeksleri, W05 ve fırtına listesi 2015 sonuna kadar eksiksiz | İçlerini açmak: `veri_denetimi.py --icerik --kayit` |
| **Ana analiz** | Kör prova: gerçek yörünge, boşluk, sürücü ve fırtınalar, uydurma yoğunluk | @@KOR@@ | 103 kümelik kör prova senin bilgisayarında ya da GitHub'da |
| **Dört araştırma sorusu** | Yalnız bir açıklamanın var olduğu beş sentetik dünya | @@DORT@@ | — |

## Kör prova nedir

`ana_analiz.py korprova` ana analizin **tamamını** gerçek dosyalarla koşar, tek farkla: ölçülmüş yoğunluk okunur okunmaz atılır, yerine gerçek güneş rüzgarına yanıt veren, yanıtı bilinen bir alan konur (`experiment/blind.py`). Yörüngeler, bayraklar, veri boşlukları, sürücüler, indeksler ve fırtına listesi gerçektir. Bu yüzden:

- ön kayıt onaylanmadan koşulabilir; sonuç hakkında hiçbir şey öğretmez. Test bunu sınıyor: diskteki yoğunluk değişse de kör tablolar aynı (`tests/test_blind.py`);
- her dosyanın okunduğunu, her adımın gerçek boşluklarda çalıştığını ve ne kadar sürdüğünü gösterir;
- konan yanıtın bulunup bulunmadığını ve **aralıkların gerçek fırtına sayısıyla ne kadar geniş olacağını** önceden söyler. Ana koşudan çıkacak "karar verilemedi"nin veri azlığından mı geldiği baştan bilinir.

## Bulunan ve düzelen kusurlar

| Nerede | Ne olurdu | Şimdi |
| --- | --- | --- |
| Yoğunluk indirme | Bağlantı bir kez kopunca bütün komut dururdu | Beş kez dener, kaldığı yerden sürer, olmazsa ötekilere geçer |
| Yoğunluk indirme | Sunucunun 200 ile gönderdiği hata sayfası `.cdf` diye kaydedilirdi | İlk baytlar ve boy denetlenir |
| Yoğunluk indirme | ESA dosyaları yeni sürümle (`_0002`) yayımlasa hepsi "yok" görünürdü | Ad ESA'nın kendi listesinden gelir; diskteki sürüm korunur |
| OMNI indirme | Eksik inen yıl kayda "BOYUT FARKLI" diye geçer, komut yine 0 ile biterdi | Her dakika sayılır; tam olmayan dosya bırakılmaz, komut 1 verir |
| Bütün indirmeler | İki süreç aynı dosyaya yazabilirdi (6 Ekim'de 2003 yılı böyle bozuldu) | İkincisi durur ve söyler |
| Bütün indirmeler | Komut yeniden koşulunca sunucudaki değişmiş dosya diskteki tam dosyanın yerine geçebilirdi: kayıtlı analizin girdisi değişirdi | Tam dosyaya dokunulmaz |
| `kos` | İkinci kez koşulabilirdi | Bitmiş bir ana koşu varsa durur; ön kayıt tek koşu diyor |
| Eski betiklerin çıktısı | İngilizce Windows'ta "ı, ş, ğ" harfinde dururdu | Bütün betikler UTF-8 yazar |

## Gerçek dosyalarda bakılanlar

- **F10.7:** 2001-2015'te 10 gün değer yok (örneğin 3-4 Aralık 2006). NRLMSIS önceki günün akısını ister ve bu yoksa hazırlık durur. 334 fırtına penceresinin hiçbiri bu günlere değmiyor. Patlama taraması 2006-2015'te üç günü değiştiriyor: 6 Aralık 2006, 7 Mart 2011, 22 Haziran 2015.
- **PC indeksi:** 29 Ekim 2003'te −64 mV/m; gerçek bir değer, sınırlar ona göre.
- **Kyoto Dst:** kesin seri 2020 sonuna kadar yayımda; betiğin iki isteği de (2006-2010 ve 2011-2015) son saatine kadar yanıt veriyor.
- **Buradaki dosyalar:** 181 dosyanın SHA-256'sı Ekim kaydıyla aynı; 175 CHAMP gününde sorun yok.

## Komutlar

```bash
PYTHONPATH=src .venv/Scripts/python.exe scripts/indir_dst.py 2006 2015
PYTHONPATH=src .venv/Scripts/python.exe scripts/veri_denetimi.py --icerik --kayit
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py hepsi --pilot results/pilot_20261006
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py onkontrol --pilot results/pilot_20261006
```

`hepsi` artık keşiften sonra kör provayı da koşar ve denetim listesiyle biter: ana koşudan önce hangi madde eksik, hangi komut tamamlar.

**Bilgisayar olmadan:** `.github/workflows/gercek_dosyalar.yml` aynı işi GitHub'ın makinesinde yapar: ham veriyi sağlayıcılardan indirir, her dosyayı açar, Ekim kaydıyla karşılaştırır, kör provayı koşar, raporları bırakır. Elle başlatılır (Actions > "real files, blind" > Run workflow). Henüz hiç koşmadı.

# 20 — Ana koşudan önce: ne sınandı, ne kaldı

29 Aralık 2026. Amaç: gerçek koşu, kodun bu dosyalarla ilk karşılaşması olmasın. Görülmemiş fırtınaların hiçbir puanına bakılmadı.

## Durum

| Ne | Nasıl sınandı | Sonuç | Kalan |
| --- | --- | --- | --- |
| **Windows** | (a) GitHub'ın Windows makinesi, `main` (`6b97480`), 28 Aralık: zincir testi. (b) Burada Windows Python 3.12.1 (Wine üstünde), kilit dosyasının Windows tekerlekleri, Türkçe dil ayarı (cp1254) | (a) geçti. (b) 309 test geçti, zincir testi dahil. Sentetik yıl baştan sona koştu; ilk dört yanıt Linux'takiyle beş basamağa kadar aynı, yalnız gradient boosting satırları oynuyor (kazançta en çok 0,4 puan) | apexpy'nin Windows derlemesi yalnız senin bilgisayarında |
| **İndirme betikleri** | Beş sağlayıcının canlı adresleri; kopan, reddeden, susan, yanlış dosya veren yerel sunucuya karşı 20 test | Adresler çalışıyor. Eski betiklerde altı kusur bulundu, düzeldi (aşağıda) | Baştan sona gerçek indirme: Dst 2006-2015 senin bilgisayarında ya da GitHub'da |
| **GRACE-A ve 2006-2015 dosyaları** | Ekim indirme kaydı, ESA'nın bugünkü listesi, buradaki gerçek dosyalar | 748 GRACE-A ve 531 CHAMP dosyasının hepsi ESA'nın listesindeki tam boyda; OMNI'nin on beş yılı dakikası dakikasına tam; Kp, ap, Hp30, F10.7, JB2008 indeksleri, W05 ve fırtına listesi 2015 sonuna kadar eksiksiz | İçlerini açmak: `veri_denetimi.py --icerik --kayit` |
| **Ana analiz** | Kör prova: gerçek yörünge, boşluk, sürücü ve fırtınalar, uydurma yoğunluk (CHAMP, 24 küme) | Konan yanıtı buluyor, konmayanı bulmuyor (aşağıda). İki uydulu, 15 yıllık, 142 kümelik sentetik klasörde `hepsi` 36 dakikada, en çok 2,3 GB bellekle bitti; ikinci kez 15 saniye (`kanit/tam_donem_provasi_cikti_2026-12-29.txt`) | 103 kümelik kör prova senin bilgisayarında ya da GitHub'da |
| **Kuralların yanılma oranı** | Aynı 24 gerçek fırtına, 60 ayrı uydurma dünya (`kor_dunyalar.py`) | Kutuptan hiçbir şey taşınmazken 1. soru 40'ta 13 yanılıyor, 2. ve 3. hiç. Ama L1'in alanı kaçırdığı dünyalarda üçü de yanılıyor; 5. soru bunun için eklendi (`19`) | Aynısı 103 küme ve iki uyduyla: `kor_dunyalar.py` |

## Kör prova nedir

`ana_analiz.py korprova` ana analizin **tamamını** gerçek dosyalarla koşar, tek farkla: ölçülmüş yoğunluk okunur okunmaz atılır, yerine gerçek güneş rüzgarına yanıt veren, yanıtı bilinen bir alan konur (`experiment/blind.py`). Yörüngeler, bayraklar, veri boşlukları, sürücüler, indeksler ve fırtına listesi gerçektir. Bu yüzden:

- ön kayıt onaylanmadan koşulabilir; sonuç hakkında hiçbir şey öğretmez. Test bunu sınıyor: diskteki yoğunluk değişse de kör tablolar aynı (`tests/test_blind.py`);
- her dosyanın okunduğunu, her adımın gerçek boşluklarda çalıştığını ve ne kadar sürdüğünü gösterir;
- konan yanıtın bulunup bulunmadığını ve **aralıkların gerçek fırtına sayısıyla ne kadar geniş olacağını** önceden söyler. Ana koşudan çıkacak "karar verilemedi"nin veri azlığından mı geldiği baştan bilinir.

Keşfin 24 kümesiyle iki kez koşuldu (yüzde, %95 küme aralığı):

| Konan yanıt | M / B3 | Mc / B3c | 3. soru, puan |
| --- | --- | --- | --- |
| Kutup değişkenliğinin dörtte biri iniyor | +7,6 [+4,5, +9,9] | +4,0 [+1,9, +5,6], "özgül" | +1,2 [−0,4, +2,5], karar verilemedi |
| Hiçbir şey inmiyor | +1,2 [−0,8, +3,1] | −0,5 [−1,0, −0,1] | 0,0 [−0,7, +0,7] |

Tek koşu tek zar atışı. `kor_dunyalar.py` aynı fırtınalarda uydurma yoğunluğun rastgele kısmını yeniden çekip kuralların ne sıklıkta yanıldığını sayıyor; sonuç `19`, "Keşif bu dünyaların neresinde".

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
PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py 20      # gece boyu; kesilirse sürer
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py onkontrol --pilot results/pilot_20261006
```

`hepsi` artık keşiften sonra kör provayı da koşar ve denetim listesiyle biter: ana koşudan önce hangi madde eksik, hangi komut tamamlar.

**Bilgisayar olmadan:** `.github/workflows/gercek_dosyalar.yml` aynı işi GitHub'ın makinesinde yapar: ham veriyi sağlayıcılardan indirir, her dosyayı açar, Ekim kaydıyla karşılaştırır, kör provayı ve kör dünyaları koşar, raporları bırakır. İki yolu var: dosya `main`'deyse Actions > "real files, blind" > Run workflow; değilse `gercek-dosyalar` adlı bir dala push. Henüz hiç koşmadı.

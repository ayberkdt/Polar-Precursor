# 20 — Ana koşudan önce: ne sınandı, ne kaldı

30 Aralık 2026, akşam sürümü. Amaç: gerçek koşu, kodun bu dosyalarla ilk karşılaşması olmasın. Görülmemiş fırtınaların hiçbir puanına bakılmadı.

## Durum

| Ne | Nasıl sınandı | Sonuç | Kalan |
| --- | --- | --- | --- |
| **Windows** | (a) GitHub'ın Windows makinesi, `main` (`6b97480`), 28 Aralık: zincir testi. (b) Burada Windows Python 3.12.1 (Wine üstünde), kilit dosyasının Windows tekerlekleri, Türkçe dil ayarı (cp1254) | (a) geçti. (b) 320 test geçti, zincir testi dahil. Sentetik yıl baştan sona koştu; ilk dört yanıt Linux'takiyle beş basamağa kadar aynı, yalnız gradient boosting satırları oynuyor (kazançta en çok 0,4 puan) | apexpy'nin Windows derlemesi yalnız senin bilgisayarında |
| **İndirme betikleri** | Beş sağlayıcının canlı adresleri; kopan, reddeden, susan, yanlış dosya veren yerel sunucuya karşı 20 test | Adresler çalışıyor. Eski betiklerde altı kusur bulundu, düzeldi (aşağıda) | Baştan sona gerçek indirme: Dst 2006-2015 senin bilgisayarında ya da GitHub'da |
| **GRACE-A ve 2006-2015 dosyaları** | Ekim indirme kaydı, ESA'nın bugünkü listesi, buradaki gerçek dosyalar | 748 GRACE-A ve 531 CHAMP dosyasının hepsi ESA'nın listesindeki tam boyda; OMNI'nin on beş yılı dakikası dakikasına tam; Kp, ap, Hp30, F10.7, JB2008 indeksleri, W05 ve fırtına listesi 2015 sonuna kadar eksiksiz | İçlerini açmak: `veri_denetimi.py --icerik --kayit` |
| **Hesabın kendisi** | Bütün zincir ham dosyalardan ikinci kez, projenin kodu olmadan, planlardaki tanımlardan yazıldı (`kanit/bagimsiz_hesap_2026-12-30.py`). CHAMP, pilotun 24 kümesi | 55 fırtına, 17 081 satırın 17 070'i ve bütün sütunlar tutuyor; dört sorunun yanıtı aralıkların içinde (Mc / B3c ikisinde de +%1,9). Üç kod-plan uyuşmazlığı bulundu, düzeldi (`18`, "30 Aralık düzeltmesi") | GRACE-A ile aynısı, ana koşudan sonra |
| **Ana analiz** | Kör prova: gerçek yörünge, boşluk, sürücü ve fırtınalar, uydurma yoğunluk (CHAMP, 24 küme) | Konan yanıtı buluyor, konmayanı bulmuyor (aşağıda). İki uydulu, 15 yıllık, 142 kümelik sentetik klasörde `hepsi` 36 dakikada, en çok 2,3 GB bellekle bitti; ikinci kez 15 saniye (`kanit/tam_donem_provasi_cikti_2026-12-29.txt`) | 103 kümelik kör prova senin bilgisayarında ya da GitHub'da |
| **Ana koşu günü** | README'deki komutlar sırasıyla, sentetik 2001-2015, iki uydu, 142 küme, `on-kayit-v2` etiketli bir kopyada: `hepsi`, `onkontrol`, `kos`, `genislet`, `sekiller`, `capraz_denetim.py` | Hatasız. `kos` 79 saniye, ikincil analizler 18 dakika, en çok 2,4 GB. İkinci `kos` ve commit edilmemiş dosya varken `kos` reddedildi; sonra koşulan `hepsi` ana koşuya dokunmadı (`kanit/kosu_gunu_provasi_cikti_2026-12-29.txt`) | Aynısı gerçek dosyalarla |
| **Kuralların yanılma oranı** | Yeni kontrolle baştan: gerçek fırtınalar, uydurma yoğunluk. Dört elle kurulmuş dünya, fırtınalar 2200 kez yeniden çekilerek, 24 ve 103 kümeyle, 103'te ana analizin şiddet karışımıyla (`kanit/kume_ornekleme_2026-12-30.py`). Ayarları rastgele 389 dünya, 24 küme (`kor_dunyalar.py --rastgele`) | 2., 3. ve 5. soru birlikte, hiçbir şey taşınmayan 1100 denemenin hiçbirinde "evet" demedi; bozulma alçak enleme varırken 103 kümeyle %97, varan pay keşifteki kadar küçükse %91 dedi (24 kümeyle %57 ve %19). Rastgele dünyalarda "evet" dediği 49'un 46'sında kutup gerçekten en az bir buçuk saat önde. Sorular tek tek yanılıyor (`19`) | Aynısı 2006-2015'in kendi fırtınaları ve GRACE-A'nın yörüngesiyle: `kor_dunyalar.py`. İki uydulu küçük deneme: `kanit/kor_dunyalar_iki_uydu_2026-12-29.csv` |

## Kör prova nedir

`ana_analiz.py korprova` ana analizin **tamamını** gerçek dosyalarla koşar, tek farkla: ölçülmüş yoğunluk okunur okunmaz atılır, yerine gerçek güneş rüzgarına yanıt veren, yanıtı bilinen bir alan konur (`experiment/blind.py`). Yörüngeler, bayraklar, veri boşlukları, sürücüler, indeksler ve fırtına listesi gerçektir. Bu yüzden:

- ön kayıt onaylanmadan koşulabilir; sonuç hakkında hiçbir şey öğretmez. Test bunu sınıyor: diskteki yoğunluk değişse de kör tablolar aynı (`tests/test_blind.py`);
- her dosyanın okunduğunu, her adımın gerçek boşluklarda çalıştığını ve ne kadar sürdüğünü gösterir;
- konan yanıtın bulunup bulunmadığını ve **aralıkların gerçek fırtına sayısıyla ne kadar geniş olacağını** önceden söyler. Ana koşudan çıkacak "karar verilemedi"nin veri azlığından mı geldiği baştan bilinir.

Keşfin 24 kümesinde, kutup değişkenliğinin dörtte biri alçak enleme inerken: M / B3 +%6,2 [+3,1, +8,5], Mc / B3c +%3,5 [+1,5, +5,1] "özgül", 3. soru +1,1 puan [−0,2, +2,4] "karar verilemedi". Tek koşu tek zar atışı; kuralların ne sıklıkta yanıldığını `kor_dunyalar.py` sayıyor (`19`, "Kural ne zaman evet diyor").

## Bulunan ve düzelen kusurlar

| Nerede | Ne olurdu | Şimdi |
| --- | --- | --- |
| Yoğunluk indirme | Bağlantı bir kez kopunca bütün komut dururdu | Beş kez dener, kaldığı yerden sürer, olmazsa ötekilere geçer |
| Yoğunluk indirme | Sunucunun 200 ile gönderdiği hata sayfası `.cdf` diye kaydedilirdi | İlk baytlar ve boy denetlenir |
| Yoğunluk indirme | ESA dosyaları yeni sürümle (`_0002`) yayımlasa hepsi "yok" görünürdü | Ad ESA'nın kendi listesinden gelir; diskteki sürüm korunur |
| OMNI indirme | Eksik inen yıl kayda "BOYUT FARKLI" diye geçer, komut yine 0 ile biterdi | Her dakika sayılır; tam olmayan dosya bırakılmaz, komut 1 verir |
| Bütün indirmeler | İki süreç aynı dosyaya yazabilirdi (6 Ekim'de 2003 yılı böyle bozuldu) | İkincisi durur ve söyler |
| Bütün indirmeler | Komut yeniden koşulunca sunucudaki değişmiş dosya diskteki tam dosyanın yerine geçebilirdi: kayıtlı analizin girdisi değişirdi | Tam dosyaya dokunulmaz |
| Tam kontrol (B3c) | Eklenen kutup bloğu altı saat geriye bakarken kontrol üç saat bakıyordu, orta enlemin de yarısını biliyordu: kutup geçişleri yalnız daha eski olmakla da kazanıyordu | Kontrol iki kuşağın altı saatteki bütün geçişlerini biliyor; keşifte H1b +%3,5'ten +%1,9'a indi (`19`, "Kontrol neden değişti") |
| `kos` | İkinci kez koşulabilirdi | Bitmiş bir ana koşu varsa durur; ön kayıt tek koşu diyor |
| Bütün koşular | Aynı dakikada başlayan iki koşu aynı klasöre yazar, tabloları karışırdı | Her koşunun kendi klasörü var |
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
PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py 20      # beş tür dünya; kesilirse sürer
PYTHONPATH=src .venv/Scripts/python.exe scripts/kor_dunyalar.py 500 --rastgele --kosu results/kesif_<tarih> --uydu CHAMP --son 2005
PYTHONPATH=src .venv/Scripts/python.exe scripts/ana_analiz.py onkontrol --pilot results/pilot_20261006
```

`hepsi` artık keşiften sonra kör provayı da koşar ve denetim listesiyle biter: ana koşudan önce hangi madde eksik, hangi komut tamamlar.

**Bilgisayar olmadan:** `.github/workflows/gercek_dosyalar.yml` aynı işi GitHub'ın makinesinde yapar: ham veriyi sağlayıcılardan indirir, her dosyayı açar, Ekim kaydıyla karşılaştırır, kör provayı ve kör dünyaları koşar, raporları bırakır. İki yolu var: dosya `main`'deyse Actions > "real files, blind" > Run workflow; değilse `gercek-dosyalar` adlı bir dala push. Henüz hiç koşmadı.

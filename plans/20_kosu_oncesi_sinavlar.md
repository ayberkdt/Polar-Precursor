# 20 — Ana koşudan önce: ne sınandı, ne kaldı

31 Aralık 2026, akşam. Karar bekleyenler `23`'te. Amaç: gerçek koşu, kodun bu dosyalarla ilk karşılaşması olmasın. Görülmemiş fırtınaların hiçbir puanına bakılmadı.

## Durum

| Ne | Nasıl sınandı | Sonuç | Kalan |
| --- | --- | --- | --- |
| **Windows** | (a) GitHub'ın Windows makinesi, `main` (`6b97480`), 28 Aralık: zincir testi. (b) Burada Windows Python 3.12.1 (Wine üstünde), kilit dosyasının Windows tekerlekleri, Türkçe dil ayarı (cp1254) | (a) geçti. (b) 320 test geçti, zincir testi dahil. Sentetik yıl baştan sona koştu; ilk dört yanıt Linux'takiyle beş basamağa kadar aynı, yalnız gradient boosting satırları oynuyor (kazançta en çok 0,4 puan) | apexpy'nin Windows derlemesi yalnız senin bilgisayarında |
| **İndirme betikleri** | Beş sağlayıcının canlı adresleri; kopan, reddeden, susan, yanlış dosya veren yerel sunucuya karşı 20 test | Adresler çalışıyor. Eski betiklerde altı kusur bulundu, düzeldi (aşağıda) | Baştan sona gerçek indirme: Dst 2006-2015 senin bilgisayarında ya da GitHub'da |
| **Ana havuzun bütün yoğunluk dosyaları** | 31 Aralık'ta bilgisayardan kopyalandı: havuzun ürünü olan bütün günler, CHAMP 319, GRACE-A 483 dosya. Hepsi kör açıldı, Ekim'in indirme kaydıyla karşılaştırıldı, tablolar kuruldu, geçiş ortalamaları denetlendi (`kanit/ana_havuz_kor_2026-12-31.txt`) | Hepsi okunuyor, SHA-256'ları Ekim'inkiyle aynı. Havuz kayıttaki sayımı birebir veriyor (103 küme, 40'ı iki uydulu); L1 kuralı bunu **102**'ye indiriyor: Kasım 2014 fırtınasında güneş rüzgarı eksik. Sıfıra yakın yoğunluklar geçiş ortalamalarını bozmuyor (alçak enlemde %99'unda fark 0,03'ün altında, en çok 0,10). OMNI'nin on beş yılı dakikası dakikasına tam; Kp, ap, Hp30, F10.7, JB2008 indeksleri, W05 ve fırtına listesi 2015 sonuna kadar eksiksiz | Dst 2006-2015: `indir_dst.py`. Burada yerine SYM-H'den yapılmış bir vekil kondu |
| **Dış sınama** (`22`, öneri) | GRACE-FO dosya biçiminde sentetik yıl, uydurma ve "ölçülmüş" yoğunlukla baştan sona; kurallar yanıtı bilinen dünyalarda | Zincir testi geçiyor; yanılma oranları `22`'de | Dosyalar inmedi, hiçbir GRACE-FO yoğunluğu açılmadı |
| **Hesabın kendisi** | Bütün zincir ham dosyalardan ikinci kez, projenin kodu olmadan, planlardaki tanımlardan yazıldı (`kanit/bagimsiz_hesap_2026-12-30.py`). CHAMP, pilotun 24 kümesi | 55 fırtına, 17 081 satırın 17 070'i ve bütün sütunlar tutuyor; dört sorunun yanıtı aralıkların içinde (Mc / B3c ikisinde de +%1,9). Üç kod-plan uyuşmazlığı bulundu, düzeldi (`18`, "30 Aralık düzeltmesi"). 1. sorudaki 1,3 puanlık farkın nedeni bulundu: çoğu tek bir öngörü anı (`18`) | GRACE-A ile aynısı, ana koşudan sonra |
| **Ana analiz** | Kör prova: ana koşunun kendisi, yalnız yoğunluk uydurma. 102 küme, iki uydu, gerçek yörünge, boşluk, sürücü ve fırtınalar (`kanit/ana_havuz_kor_2026-12-31.txt`). Önce 24 kümede ve iki sentetik klasörde | Baştan sona bitti: 34 dakika, en çok 2,3 GB bellek. Konan yanıtı buluyor, beş soru da "evet" diyor; konmayanı bulmuyor (aşağıda). İlk denemede yeni enlem taraması 3 GB'ı aşıp durdu; şimdi 1,6 GB ile aynı sayıları veriyor. Öğleden sonra pilot klasörü ve yeni parçalarla bir daha koşuldu: eski tablolar aynı, beş soru pilotun görmediği 78 kümede de "evet". Akşam `23`'ün 2. maddesindeki kuralla üçüncü kez: 26 dakika, hatalı parça yok, yanıtlar aynı | Aynısı senin bilgisayarında, kesin Dst ile: `hepsi` |
| **Ana koşu günü** | README'deki komutlar sırasıyla, sentetik 2001-2015, iki uydu, 142 küme, `on-kayit-v2` etiketli bir kopyada: `hepsi`, `onkontrol`, `kos`, `genislet`, `sekiller`, `capraz_denetim.py` | Hatasız. `kos` 79 saniye, ikincil analizler 18 dakika, en çok 2,4 GB. İkinci `kos` ve commit edilmemiş dosya varken `kos` reddedildi; sonra koşulan `hepsi` ana koşuya dokunmadı (`kanit/kosu_gunu_provasi_cikti_2026-12-29.txt`) | Aynısı gerçek dosyalarla |
| **Kuralların yanılma oranı** | Yeni kontrolle baştan: gerçek fırtınalar, uydurma yoğunluk. Dört elle kurulmuş dünya, fırtınalar 2200 kez yeniden çekilerek, 24 ve 103 kümeyle, 103'te ana analizin şiddet karışımıyla (`kanit/kume_ornekleme_2026-12-30.py`). Ayarları rastgele 389 dünya, 24 küme (`kor_dunyalar.py --rastgele`) | 2., 3. ve 5. soru birlikte, hiçbir şey taşınmayan 1100 denemenin hiçbirinde "evet" demedi; bozulma alçak enleme varırken 103 kümeyle %97, varan pay keşifteki kadar küçükse %91 dedi (24 kümeyle %57 ve %19). Rastgele dünyalarda "evet" dediği 49'un 46'sında kutup gerçekten en az bir buçuk saat önde. Sorular tek tek yanılıyor (`21`) | Ana koşunun kendi 102 kümesi ve iki uydunun gerçek yörüngeleriyle de koşuldu, aynı sonuç (`21`) |

## 31 Aralık akşamı: dosyaların söylediği doğru mu, gelecek sızıyor mu

Hepsi kör: yoğunluk hiçbir şeyle karşılaştırılmadı, hiçbir puan hesaplanmadı.

| Soru | Nasıl bakıldı | Sonuç |
| --- | --- | --- |
| **102 küme, 82.000 satır** | Havuz, projenin kodu olmadan ham dosyalardan ikinci kez sayıldı (`kanit/bagimsiz_sayim_2026-12-31.py`) | Altı kuralın her birinden sonra aynı küme sayısı. Sonunda ikisinde de **102 küme, 40'ı iki uydulu**; satır projede 82 090, ikinci sayımda 82 093 |
| **Gelecek bilgisi** | 102 kümenin her birinde bir öngörü anı seçildi, ondan sonra biten her ölçüm rastgele sayıyla değiştirildi: yoğunluk, rüzgar, AE, AL, PC, Kp, ap, ap30, Dst, JB2008 ve W05 (`kanit/gelecek_bilgisi_2026-12-31.py`) | 20 083 öngörü, 155 girdi, 3,1 milyon hücre: **hiçbiri değişmedi**. Bunun için `23`'ün 2. maddesi gerekti; eskiden yalnız öngörünün kendi dakikası sızıyordu |
| **Saat** | 7,1 milyon kaydın yerel saati, dosyanın UTC'si, boylamı ve Güneş'in yerinden yeniden hesaplandı; uydunun her adımdaki hızı yörünge hızıyla karşılaştırıldı (`kanit/ham_veri_capraz_denetim_2026-12-31.py`) | En büyük fark 3 saniye; GPS ile UTC karışsa 13-17 çıkardı. Hız yüzde 1'in içinde, gece yarısını geçerken de: kaymış ya da atlamış damga yok |
| **Ayrı kurumların saatleri** | Aynı şeyi gören seriler hangi kaymada en iyi uyuşuyor: SYM-H ile Dst, AE ile ap ve ap30, GFZ ile SET'in F10.7'si; beşer yıllık üç dönem | Hepsinde sıfır kayma |
| **Birim** | Yoğunluk dosyalarının birim öznitelikleri; OMNI'de basınç n ve V'den, elektrik alanı V ve Bz'den yeniden | 823 dosyada aynı: kg/m³, m, derece, saat, UTC. OMNI'de oranlar 1,000 |
| **Bayrak** | Bütün kayıtlar | %1,2'si "anormal", hepsi atılıyor; "iyi" bayraklı boş kayıt yok |
| **Vekil Dst** | Dst, SYM-H'nin saatlik ortalamasıyla kaç saatte aynı sayı | Kyoto'nun serisinde %5, buradaki vekilde %100. Ana koşu vekille başlamıyor |

Düzeltilmeyen, bilinen üç kusur `18`'de, "Sınırlar": OMNI'nin damgası, sakin başvurunun 81 günlük ortalaması, rüzgar ile yoğunluğun ayrılamaması.

## Kör prova nedir

`ana_analiz.py korprova` ana analizin **tamamını** gerçek dosyalarla koşar, tek farkla: ölçülmüş yoğunluk okunur okunmaz atılır, yerine gerçek güneş rüzgarına yanıt veren, yanıtı bilinen bir alan konur (`experiment/blind.py`). Yörüngeler, bayraklar, veri boşlukları, sürücüler, indeksler ve fırtına listesi gerçektir. Bu yüzden:

- ön kayıt onaylanmadan koşulabilir; sonuç hakkında hiçbir şey öğretmez. Test bunu sınıyor: diskteki yoğunluk değişse de kör tablolar aynı (`tests/test_blind.py`);
- her dosyanın okunduğunu, her adımın gerçek boşluklarda çalıştığını ve ne kadar sürdüğünü gösterir;
- konan yanıtın bulunup bulunmadığını ve **aralıkların gerçek fırtına sayısıyla ne kadar geniş olacağını** önceden söyler. Ana koşudan çıkacak "karar verilemedi"nin veri azlığından mı geldiği baştan bilinir.

Kutup değişkenliğinin dörtte biri alçak enleme inerken, aynı uydurma yasa iki boyda:

| | Keşfin 24 kümesi | Ana koşunun 102 kümesi |
| --- | --- | --- |
| 1. Değer, % | +6,2 [+3,1, +8,5] | +6,5 [+5,4, +7,6] |
| 2. Özgülük, % | +3,5 [+1,5, +5,1] | +4,2 [+3,3, +5,1] |
| 3. Öncülük, puan | +1,1 [−0,2, +2,4], karar yok | +2,1 [+1,5, +2,7], kutup önde |
| 4. Alet, % | sorulamaz, tek uydu | +2,9 [+1,5, +4,1] (40 küme) |

Aralıklar yarıya iniyor: keşfin veremediği kararı ana koşu verebilir. Tek koşu tek zar atışı; kuralların ne sıklıkta yanıldığını `kor_dunyalar.py` sayıyor (`21`, "Kural ne zaman evet diyor").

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
| `genislet`, seçimler | Az fırtınalı bir koşuda boş tabloyla dururdu | Nedenini yazar, öteki analizler sürer |
| `kos` | İkinci kez koşulabilirdi | Bitmiş bir ana koşu varsa durur; ön kayıt tek koşu diyor |
| Bütün koşular | Aynı dakikada başlayan iki koşu aynı klasöre yazar, tabloları karışırdı | Her koşunun kendi klasörü var |
| Eski betiklerin çıktısı | İngilizce Windows'ta "ı, ş, ğ" harfinde dururdu | Bütün betikler UTF-8 yazar |

## Gerçek dosyalarda bakılanlar

- **F10.7:** 2001-2015'te 10 gün değer yok (örneğin 3-4 Aralık 2006). NRLMSIS önceki günün akısını ister ve bu yoksa hazırlık durur. 334 fırtına penceresinin hiçbiri bu günlere değmiyor. Patlama taraması 2006-2015'te üç günü değiştiriyor: 6 Aralık 2006, 7 Mart 2011, 22 Haziran 2015.
- **PC indeksi:** 29 Ekim 2003'te −64 mV/m; gerçek bir değer, sınırlar ona göre.
- **Kyoto Dst:** kesin seri 2020 sonuna kadar yayımda; betiğin iki isteği de (2006-2010 ve 2011-2015) son saatine kadar yanıt veriyor.
- **GRACE-A, düşük yoğunluk:** beş dosyada "iyi" bayraklı 110 kaydın yoğunluğu negatif ya da olanaksız küçük: 19 Kasım 2007, 20, 21 ve 23 Temmuz 2009, bir de 17 Aralık 2006 (beş kayıt). `--icerik` bu beşini "sorunlu" diye sayar. İlk dördü ana havuzun dışında (`15`, madde 3); kod böyle kayıtları zaten atıyor. Bir şey yapman gerekmez.
- **Öteki yıllar:** GRACE-A'nın 2007-2009'unda geçişlerin %2'sinde (kutupta %6) sıfıra yakın değerler ortalamayı 0,10'dan çok aşağı çekiyor; ana havuzda bu pay on binde bir (kutupta binde beş). O yılları dışarıda bırakan kuralın gerekçesi dosyalarda da görünüyor.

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

**Bilgisayar olmadan:** `.github/workflows/gercek_dosyalar.yml` aynı işi GitHub'ın makinesinde yapar: ham veriyi sağlayıcılardan indirir, her dosyayı açar, Ekim kaydıyla karşılaştırır, kör provayı ve kör dünyaları koşar, raporları bırakır. Dosya 30 Aralık'tan beri `main`'de, yani telefondan da başlar: GitHub > Actions > "real files, blind" > Run workflow. Raporlar koşunun kendi sayfasında görünür. Dış sınamanın dosyalarını da indirir ve onu da kör dener. Henüz hiç koşmadı.

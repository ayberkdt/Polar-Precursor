# 23 — Ana koşudan önce karar verilecekler

31 Aralık 2026. Sürüm 2 (`17`), kod ve ham veri baştan denetlendi. **Ana koşu yapılmadı; GRACE-A'nın ve 2006-2015'in hiçbir puanına bakılmadı.** Yedi madde sonuçlar görülmeden kararlaştırılmalı. Sürüm 2'nin metni 30 Aralık akşamındaki gibi; aşağıdaki 2., 3. ve 4. madde ona ek.

## Kararlar

| # | Ne | Önerim | Neden |
| --- | --- | --- | --- |
| **1** | **Sürüm 2** (`17`): üç kural değişikliği, üç yeni soru, okuma kuralı, "küçük pay" | Olduğu gibi. Danışman da onaylasın, etiketten önce | Sürüm 1'in kontrolü, kutupla ilgisi olmayan bir kazanca uydurma dünyalarda 40'ta 40 "kutba özgü" diyor. Metin ile kod 32 maddede karşılaştırıldı, fark yok; bunu artık bir test tutuyor |
| **2** | **Son tam dakika** (yeni). Dakikalık güneş rüzgarı ve AE, AL, PC, öngörü anından önce *bitmiş* son dakikaya kadar okunur | Evet | Şimdiye kadar öngörünün kendi dakikası da okunuyordu: en çok 59 saniye gelecek. Keşifte 1. soru +%10,7'den +%9,5'e [+7,2, +12,0] iniyor, dört yanıt da aynı kalıyor. İkinci elden hesapla aradaki 1,3 puan 0,2'ye iniyor |
| **3** | **İki eksik tanım** (yeni). H3 ve H4 hangi sayıyla okunur | H3: fırtınanın göreli kazancı ile en düşük SYM-H'si arasındaki sıra korelasyonu, iki yönlü, p < 0,05. H4: B3'ün (kendi geçmişi ve sürücüler) Db'ye (sürücüler ve fırtına öncesi düzey) karşı kazancı, alt uç sıfırın üstünde | Rapor H3 için iki sayı yazıyor, hangisinin sayılacağı hiçbir yerde yazmıyordu. İkisi de ikincil, 1. ve 2. sorunun kararına girmez |
| **4** | **Koşudan sonra hata çıkarsa** (yeni) | Aşağıdaki kural | "Tek koşu" yazıyor, hata bulunursa ne yapılacağı yazmıyordu |
| **5** | **Dış sınama** (`22`): GRACE-FO, 2021-2026 | Şimdi onaylansın | Ana sonuçtan sonra onaylanırsa kurallarını o sonuç etkilemiş olabilir |
| **6** | **Kyoto Dst, 2006-2015** | Kesin seri inmeden koşulmaz | Buradaki provalarda yerine SYM-H'den yapılmış bir vekil var. Kod artık vekili tanıyor ve ana koşuyu reddediyor |
| **7** | **DTM2020** karşılaştırmaya girsin mi | Sen karar ver; lisansı kabul edersen girsin | Akademik, ticari olmayan kullanım serbest; değiştirmek ve dağıtmak yasak. "Kullanmak, kabul etmektir" diyor, o yüzden senin yerine kurmadım. Girmezse NRLMSIS 2.1, JB2008 ve Liu ve ark. 2010 kalır |

**4. maddenin kuralı.** Ana koşu bittikten sonra kodda ya da veride bir hata bulunursa:

1. İlk koşunun klasörü ve sayıları kalır, metinde yazılır.
2. Hatanın, sonuca bakmadan gösterilebilmesi gerekir: eski kodda kalan, düzeltilmişinde geçen bir test. "Sayı beklediğimiz gibi değil" hata sayılmaz.
3. Koşu bir kez daha yapılır. İki sonuç yan yana verilir; kararı düzeltilmiş olan verir.
4. ESA'nın, Kyoto'nun ya da başka bir sağlayıcının yeni sürümü yeni bir koşu nedeni değildir.

**Onay.** Ayberk, 1-7: ______ (tarih). Danışman, 1-6: ______ (tarih). İkisi yazılmadan etiket konmaz.

## Onaydan sonra eklenemeyecek iki tablo

İkisi de ikincil, hiçbir karara girmez; ama sonuçlar görüldükten sonra eklenseler seçilmiş görünürlerdi. İkisi de kör provada koştu.

- **L1'in öncülüğü** (`l1_lead.csv`). OMNI rüzgarı Dünya'ya vardığı anla damgalar; L1 onu ortanca 48 dakika önce ölçmüştür. Taban yalnız varmış rüzgarı biliyordu. Bir hakem haklı olarak sorar: kutup geçişinin söylediğini L1 zaten biliyor muydu? Tablo, her modele L1'in o ana kadar ölçtüğü bütün rüzgarı verip beş soruyu yeniden soruyor. Keşifte kazanç yerinde duruyor: 1. soru +%10,0, 2. soru +%2,1, 3. soru +3,1 puan, 5. soru %64.
- **Yayımlanmış modellerin yanında** (`engineering.csv`, `fig19`). Aynı geçişlerde yoğunluk, sürüklenme ve fırtına tepesi hatası, beş öngörü süresinde; iz boyu hata `orbit.csv`'de. Keşifte M bütün geçişlerde yayımlanmışlardan iyi: hata %8,4; son geçişe göre ayarlanmış Liu %10,2, NRLMSIS 2.1 %11,8, JB2008 %12,3. **Fırtınanın tepesinde değil:** Liu'nun basit formülü %18,7, M %21,3. Hepsi tepeyi %12-20 düşük veriyor.

Koşu ayrıca **bütün hipotezlerin listesini** kendisi yazar, tutmayanlar dahil (`hipotezler.csv`), ve yanıtların `19`'a göre hangi cümleyi yazdırdığını. Liste ve kurallar koddadır; sonuçtan sonra bir satır eksiltilemez.

## Beş açıklama, beş ayrı sayı

"Yüksek enlem ölçümü, sürücüler, geçmiş yoğunluk ve güçlü kontroller biliniyorken ne kadar ek bilgi veriyor?" sorusunun tek sayılık yanıtı **2. sorunun kazancı**dır (Mc / B3c): 102 kümeyle, ayrıca pilotun görmediği 78 kümeyle, aralığıyla.

| Olası açıklama | Hangi sayı ayırıyor | Keşif: 24 küme, 2. maddenin kuralıyla |
| --- | --- | --- |
| Yalnız atmosferin genel durumu ölçülüyor | 1. sorunun kazancından, alçak ve orta enlem aynı saatlerde bilinince giden kısım | Kazancın beşte dördü gidiyor: +%9,5'ten +%1,9'a |
| Kutba özgü ek bilgi | 2. soru: gitmeyen kısım | +%1,9 [+0,8, +2,8]; %3 eşiğinin altında |
| Gecikmeli yanıt | 3. soru: kazanç süreyle büyüyor mu, ters yönde de büyüyor mu | +4,2 puan [+2,4, +5,6] |
| Ortak güneş ve jeomanyetik sürücüler | 5. soru (AE, AL, PC ve modellenmiş ısıtma tabandayken kalan pay) ve L1'in öncülüğü | %65 [34, 91]: karar yok. L1'in öncülüğü değiştirmiyor |
| Uydu ya da alet | 4. soru: kutbu öteki uydu ölçünce | Bakılmadı |

Beşi de "evet" çıksa yazılacak cümle "önceden gösteriyor"dur; "neden oluyor" ya da "kutuptan yola çıkıyor" yazılmaz.

**Şimdiden bilinsin:** en olası sonuç 1. soruya "evet", 2. soruya "%3'ten az, ama sıfır değil". Kutbun gerçek payı %2 ise H1b, 103 kümeyle bile yedi denemede bir kez "desteklendi" çıkar. Eşiği bu yüzden düşürmek önerilmiyor.

## Onaydan sonra sıra

| Kim | Ne |
| --- | --- |
| Sen | Kyoto'nun iki dosyası; kararlar; danışmanın onayı |
| Ben | Kesin Dst ile son kör prova, onay tarihleri, son commit |
| Sen | `main`'e al. GitHub'da Releases > Draft a new release, etiket `on-kayit-v2`; aynı commit'e `dis-sinama-v1`. Yayının tarihini GitHub yazar: kaydın, koşudan önce yapıldığının kanıtı bu |
| Ben ya da senin bilgisayarın | `kos --pilot …` (bir kez, 2 dk), `genislet` (25 dk), `sekiller`, `paket`; sonra tam rapor |
| Sonra | GRACE-FO dosyaları iner, `dis` bir kez koşar |

## Makale için bundan sonra da eksik kalacaklar

- **Rüzgar.** İvmeölçer, iz boyunca esen rüzgarı yoğunluktan ayıramaz: 500 m/s'lik bir kutup rüzgarı %13 yoğunluk gibi görünür. Öngörünün değerini etkilemez, "kutupta yoğunluk arttı" okumasını etkiler. Yatay rüzgar modeliyle (HWM ya da TIE-GCM) büyüklüğü verilmeli.
- **Fiziksel model.** Bozulmanın kutuptan ekvatora ne kadar sürede vardığını TIE-GCM gibi bir modelin aynı fırtınaları da söylemeli; Space Weather hakemi ister.
- **Gerçek zaman.** Bütün indeksler ve OMNI sonradan işlenmiş kesin değerler; bu bir geriye dönük kestirim. En az birkaç fırtına, o günkü hızlı verilerle yinelenmeli.
- **Lisans.** JB2008'in kodu depoda; SET'ten izin alınmalı ya da kod çıkarılmalı (`18`).
- **Arşiv.** Kod ve tablolar DOI ile (Zenodo); ham verinin SHA-256 listesi hazır.

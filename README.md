# Reklam hesabı denetim ve sunum skill'leri

Google Ads, Meta Ads ve TikTok Ads için üç Claude skill'i. Her biri iki iş yapar:

- **Denetim (audit):** hesapta neyin yanlış olduğunu, kaça mal olduğunu ve önce ne yapılması gerektiğini bulur.
- **Performans sunumu:** indirdiğin raporları tek tek değerlendirip slaytlı bir sunuma çevirir.

Hesapları Python betikleri yapar, yorumu Claude yapar. Skill'ler hesapta hiçbir şeyi değiştirmez; onaylayacağın bir plan üretir.

## Hangisini kullanmalıyım?

| | Denetim | Performans sunumu |
|---|---|---|
| Sorusu | Ne yanlış, kaça mal oluyor, önce ne yapmalı? | Her rapor ne söylüyor? |
| Ne zaman | Ayda ya da üç ayda bir, veya bir şey bozulunca | Haftalık ya da aylık toplantı için |
| Gereken veri | Gün gün rapor, tercihen 60-90 gün | Haftalık toplamlar yeterli |
| Çıktısı | `report.html`, `report.md`, `actions.csv` | `sunum.html` |
| Ölçüm kurulumunu denetler mi? | Evet | Hayır |

İkisini birlikte istersen önce denetim çalışır. Sunum onun dönemini, hedef maliyetini ve bulgularını kullanır.

## Kurulum

Python 3.9 veya üstü yeterli. Ek paket gerekmez.

```bash
git clone https://github.com/aslikocer00/ads-audit-skills
mkdir -p ~/.claude/skills
cp -R ads-audit-skills/skills/* ~/.claude/skills/
```

`~/.claude/skills/` tüm projelerde çalışır. Tek proje için projenin `.claude/skills/` klasörüne, bir plugin için plugin'in kendi `skills/` klasörüne kopyala.

**Güncelleme:** kopyalar kendiliğinden yenilenmez. Repo klasöründe `git pull` yap ve kopyalama komutunu yeniden çalıştır.

## Kullanım

1. Raporları indir ve tek klasöre koy, örneğin `veriler/`. Her platform için ayrı klasör kullan. Dosya adları önemli değil.
2. Claude'u o projede aç ve ne istediğini yaz.
3. Claude eksik bilgiyi sorar: hedef maliyet, marka kelimeleri, dönem içindeki değişiklikler. Bilmiyorsan "bilmiyorum" de; o zaman hesap ortalamasıyla karşılaştırır.

| Şunu yaz | Şunu al |
|---|---|
| "veriler klasöründeki Google Ads hesabını denetle, hedef maliyetim 250 TL" | Denetim raporu ve yapılacaklar listesi |
| "Bu raporlardan sunum hazırla" | Slaytlı sunum |
| "Hesabı denetle ve sunumunu hazırla" | İkisi birden, aynı rakamlarla |
| "Meta'da dönüşüm maliyeti neden arttı?" | Nedeni açıklayan kısa cevap |
| "Hangi reklamı kapatayım, hangisini büyüteyim?" | Kapatılacak, büyütülecek ve yorulan reklamlar |
| "Boşa giden aramaları bul" | Gözden geçirilmiş negatif kelime listesi (Google) |
| "GMV Max gerçekten satıyor mu?" | Ek satış tahmini (TikTok Shop) |
| "Sunuma event ve funnel bölümü de ekle" | Funnel slaytları ve 30-60-90 gün planı (dönüşüm işlemleri listesini de ver) |

## Hangi raporları indirmeliyim?

CSV ve Excel olur. API'den gelen JSON da okunur. Türkçe ve İngilizce başlıklar, 1.234,56 ve 1,234.56 sayı biçimleri desteklenir.

### Denetim için

| Platform | Şart olan | Çok işe yarayan |
|---|---|---|
| Google Ads | Kampanyalar, güne göre bölünmüş, 60-90 gün: gösterim, tıklama, maliyet, dönüşüm, gösterim payı ve kayıp gösterim payı | Arama terimleri, anahtar kelimeler, kampanya ayarları, PMax kanalları, değişiklik geçmişi |
| Meta | Reklam düzeyinde, güne göre bölünmüş, 60-90 gün: gösterim, bağlantı tıklaması, sayfa görüntüleme, ödeme başlatma, sonuç, harcama, 3 saniyelik oynatma, ThruPlay | Kitle segmenti, yaş, cinsiyet ve yerleşim kırılımı; reklam seti bazında erişim ve sıklık |
| TikTok | Reklam düzeyinde, güne göre bölünmüş, 60-90 gün: gösterim, tıklama, sayfa görüntüleme, dönüşüm, maliyet, 2 ve 6 saniyelik izlenme | Yerleşim, yaş, cinsiyet; GMV Max için günlük toplam mağaza satışı |

Hepsi için en değerli ek dosya mağazanın ya da CRM'in günlük gerçek satışıdır: tarih, sipariş sayısı, net gelir. Tüm kanalların satışını içersin.

### Sunum için

Elindeki raporları olduğu gibi ver. Her dosya bir slayt olur, dosyası olmayan slayt hiç görünmez. Üç kural:

- Hepsini **aynı tarih aralığıyla** indir.
- **Maliyet ve dönüşüm** sütunları aynı dosyada olsun. Yalnız gösterim varsa slayt sadece yoğunluğu gösterebilir.
- Gün gün bir rapor eklersen trend slaytı da gelir: son 28 gün, önceki 28 günle karşılaştırılır.

Hangi raporun hangi slaytı ürettiği `references/sunum.md` içinde, menü yolları ve hazır API sorguları her skill'in `references/data-access.md` dosyasında ve `assets/` klasöründe.

## Sonuçlar nasıl okunur?

- **Kırmızı ve yeşil** kanıtlanmış farktır. **Sarı** "pahalı görünüyor ama kanıt az", **gri** "karar için veri yetersiz" demektir.
- **İzin verilen maliyet** senin verdiğin hedeftir. Hedef vermezsen hesap ortalaması kullanılır ve bu açıkça yazılır.
- **İsraf** iki sayıyla verilir: alt sınır kanıtlanan kısım, üst sınır olabilecek en yüksek tutar.
- **Marka ve yeniden hedefleme** kampanyaları hep ucuz görünür, çünkü o insanlar zaten sana geliyordu.
- Metindeki bir sayı veride yoksa rapor da sunum da oluşturulmaz.
- Gün gün raporlarda son birkaç gün hesaba katılmaz, çünkü o günlerin dönüşümleri hâlâ geliyor. Bu yüzden toplamlar panelden farklı olabilir; kullanılan tarih aralığı raporda yazar. Gün sütunu olmayan dosyalar olduğu gibi kullanılır.

`sunum.html` tarayıcıda açılır ve ok tuşlarıyla ilerler. PDF için tarayıcıdan yazdır: her slayt bir sayfa olur.

## Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| Beklediğin slayt yok ya da sütun tanınmadı | Claude'a doğru sütunu söyle: "dönüşüm sütunu 'Satın alma'" (`--map conversions="Satın alma"`) |
| Toplamlar 1.000 kat yanlış | "Ondalık ayırıcı virgül" de (`--decimal ,`) |
| "Need a campaign report segmented by day" | Denetim gün gün rapor ister. Raporu güne bölerek indir ya da yalnız sunum iste |
| Her şey gri | Dönem kısa ya da dönüşüm az. Daha uzun dönem indir |
| Hedef maliyetini bilmiyorsun | Fiyat, kâr marjı ve iptal oranını söyle, skill hesaplasın |

## Betikleri elle çalıştırmak

Claude bunları kendisi çalıştırır. Elle denemek istersen, örnek Google Ads için; Meta ve TikTok'ta klasör adını ve `--platform` değerini değiştir.

```bash
S=skills/google-ads-audit/scripts

# Denetim: hesaplar, sonra doldurulacak yorum dosyası, sonra rapor
python3 $S/audit.py veriler/ --target-cpa 250 --brand "marka" --backend siparisler.csv --out audit_out
python3 $S/report.py --out audit_out --lang tr --template     # audit_out/review.json doldurulur
python3 $S/report.py --out audit_out --lang tr

# Sunum: önce taslak, sonra doldurulan yorum dosyasıyla son hali
python3 $S/deck.py veriler/ --platform google --target-cpa 250 --brand "marka" --rivals "rakip" --out audit_out --template
python3 $S/deck.py veriler/ --platform google --target-cpa 250 --brand "marka" --rivals "rakip" --out audit_out

# İzin verilen maliyet: aylık fiyat, marj, iptal oranı ve denemeden ücretliye geçişten
python3 $S/economics.py subscription --arpu 199 --margin 0.60 --churn 0.09 --trial-to-paid 0.45
```

Yorum dosyasını doldurmadan bakmak için sunumun ikinci komutuna `--draft` ekle; kapağında "TASLAK" yazar. Funnel bölümü için iki sunum komutuna da `--funnel` ekle; mevcut durumu gösterebilmesi için klasörde dönüşüm işlemlerinin (olayların) listesi de olmalı.

## Test

```bash
python3 skills/google-ads-audit/scripts/selftest.py
python3 skills/meta-ads-audit/scripts/selftest.py
python3 skills/tiktok-ads-audit/scripts/selftest.py
```

Test, içine bilinen sorunlar yerleştirilmiş sahte hesaplar üretir. Denetimin bunları bulduğunu, sağlıklı hesaplarda sessiz kaldığını ve sunumun uydurma bir sayıyı reddettiğini kontrol eder.

## Sınırlar

- Şimdiye kadar platformlardan indirilmiş gerçek dosyalarla denetim yapılmadı. İlk kullanımda toplamları platformun kendi arayüzüyle karşılaştır.
- Sunum, "bu hafta ile geçen hafta" kıyası yapmaz. Karşılaştırma yalnız gün gün rapor varsa ve 28 günlük dönemlerle gelir.
- Platform kuralları Aralık 2026'da kontrol edildi. "Reported" işaretli bilgiler basın kaynaklıdır, kullanmadan önce doğrula.
- Platformların bildirdiği dönüşümler iddiadır. Reklamın gerçekten ek satış getirdiğini yalnız bir artış testi gösterir.

## Gizlilik

İndirilen raporlar, denetim çıktıları ve sunumlar gerçek hesap verisi içerir. `.gitignore` bunları dışarıda bırakır; yine de her commit'ten önce `git status` ile kontrol et. Sunumu paylaşırken içinde harcama ve maliyet bilgisi olduğunu unutma.

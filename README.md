# Reklam performans raporu ve denetim skill'leri

Google Ads, Meta Ads ve TikTok Ads için yedi Claude skill'i. İki ayrı iş yaparlar:

- **Performans raporu:** her hafta (ya da ay) ne oldu, neden oldu, ne yapmalı. Kampanyadan tek tek kreatife kadar iner.
- **Denetim (audit):** hesapta yapısal olarak neyin yanlış olduğunu, kaça mal olduğunu ve önce neyin düzeltileceğini bulur.

Hesapları Python betikleri yapar, yorumu Claude yapar. Skill'ler hesapta hiçbir şeyi değiştirmez.

## Hangi skill ne işe yarar?

| Skill | Ne zaman |
|---|---|
| `ads-performance` | Tüm platformların haftalık raporu tek seferde |
| `google-ads-performance` | Yalnız Google Ads haftalık raporu |
| `meta-ads-performance` | Yalnız Meta haftalık raporu |
| `tiktok-ads-performance` | Yalnız TikTok haftalık raporu |
| `google-ads-audit` | Google Ads hesap denetimi |
| `meta-ads-audit` | Meta hesap denetimi |
| `tiktok-ads-audit` | TikTok hesap denetimi |

| | Performans raporu | Denetim |
|---|---|---|
| Sorusu | Bu hafta ne değişti, hangi kampanya ve kreatif yüzünden? | Ne yanlış, kaça mal oluyor, önce ne yapmalı? |
| Sıklık | Her hafta, her ay | Üç ayda bir ya da bir şey bozulunca |
| Dönem | Son tam hafta, önceki haftayla | 60-90 gün |
| Çıktısı | Sohbette tablolar, `rapor.html`, `rapor.xlsx`; istersen `sunum.html` | `report.html`, `report.md`, `actions.csv` |

## Kurulum

Python 3.9 veya üstü yeterli. Ek paket gerekmez.

```bash
git clone https://github.com/aslikocer00/ads-audit-skills
mkdir -p ~/.claude/skills
cp -R ads-audit-skills/skills/* ~/.claude/skills/
```

`~/.claude/skills/` tüm projelerde çalışır. Tek proje için projenin `.claude/skills/` klasörüne, bir plugin için plugin'in kendi `skills/` klasörüne kopyala.

**Güncelleme:** kopyalar kendiliğinden yenilenmez. Repo klasöründe `git pull` yap ve kopyalama komutunu yeniden çalıştır.

**Eski bir haftalık rapor skill'in varsa** onu kaldır. İkisi aynı cümleyle çağrıldığı için Claude eskisini seçebilir. Yerini `ads-performance` alır.

## Haftalık performans raporu

### 1. Verini hazırla

Her platforma bir klasör aç. Dosya adları önemli değil, dosyalar sütunlarından tanınır.

```
veriler/
  google/
  meta/
  tiktok/
```

| Platform | Şart olan | Ekledikçe açılan bölümler |
|---|---|---|
| Google Ads | Kampanyalar, **güne göre**, son 8 hafta: kampanya türü, gösterim, tıklama, maliyet, dönüşüm, dönüşüm değeri, gösterim payı ve kayıp gösterim payları | **Haftaya göre** bölünmüş reklam grupları, reklamlar, öğe grupları, öğeler, anahtar kelimeler, arama terimleri; cihaz, yaş, bölge, saat ve PMax kanalı |
| Meta | **Reklam düzeyinde, güne göre**, son 5 hafta: kampanya, amaç, reklam seti, reklam, gösterim, bağlantı tıklaması, sayfa görüntüleme, satın alma, değer, harcama, 3 saniyelik oynatma, ThruPlay | Haftaya göre erişim ve sıklık; yerleşim, yaş ve cinsiyet, cihaz, bölge, yeni ve mevcut müşteri |
| TikTok | **Reklam düzeyinde, güne göre**, son 5 hafta: kampanya, reklam grubu, reklam, gösterim, tıklama, sayfa görüntüleme, dönüşüm, maliyet, 2 ve 6 saniyelik izlenme | Erişim ve sıklık; yerleşim, yaş, işletim sistemi |

- **Kreatif bölümü için reklam düzeyinde rapor gerekir.** Yalnız kampanya raporu verirsen rapor kampanyada biter.
- **Performance Max kreatifleri** reklam raporunda görünmez, **öğe (asset) raporundan** gelir.
- **Güne bölemiyorsan** aynı raporu iki kez indir: `meta/bu_hafta/` ve `meta/onceki_hafta/`. Adında "onceki" geçen klasör önceki dönem sayılır.
- **Kreatif görselleri** de raporda görünsün istersen, dosya adı reklam adıyla aynı olan görselleri bir klasöre koy ve klasörü söyle.
- **Bağlantın varsa** (API, bağlayıcı ya da plugin'indeki analist ajanlar) indirmene gerek yok. Claude hazır ve yalnız okuyan sorguları `assets/` klasöründen kullanır.

CSV, Excel ve API'den gelen JSON okunur. Türkçe ve İngilizce başlıklar, 1.234,56 ve 1,234.56 biçimleri desteklenir.

### 2. Claude'a yaz

| Şunu yaz | Şunu al |
|---|---|
| "veriler klasöründen haftalık performans raporunu hazırla" | Üç platformun raporu, geçen tam hafta ile önceki hafta |
| "Meta'nın haftalık raporunu çıkar, hedef maliyetim 250 TL" | Yalnız Meta; kreatifler hedefe göre etiketlenir |
| "Kasım ayı performans raporu" | Aylık rapor, önceki ayla karşılaştırmalı |
| "Geçen haftayı geçen yılın aynı haftasıyla karşılaştır" | Yıllık kıyas (geçen yılın verisi de klasörde olmalı) |
| "Bu hafta hangi kreatifler yoruldu, hangisini büyüteyim?" | Kreatif tablosu ve kısa cevap |
| "Bunu yönetime sunum olarak hazırla" | `sunum.html`: her rapor bir slayt |

Claude bilmediği şeyi sorar: hedef maliyet, dönüşümün tanımı, o hafta olağan dışı bir şey olup olmadığı. Bilmiyorsan "bilmiyorum" de, devam eder.

### 3. Ne alırsın?

Sohbette özet, kararlar ve ana tablolar gelir. İki dosya da eklenir:

- **`rapor.html`:** tam rapor. Kampanyaya tıkla, reklam setleri açılır; sete tıkla, kreatifler açılır. Tarayıcıdan PDF olarak yazdırılabilir.
- **`rapor.xlsx`:** her satır, iki dönemin değeri ve değişimi yan yana.

| Bölüm | İçinde ne var |
|---|---|
| Özet ve kararlar | Haftanın tek cümlesi, 3-5 madde, ne yapılacağı ve nedeni |
| Platform özeti | Harcama, gösterim, tıklama, dönüşüm, maliyet ve değişimleri |
| Toplam | Bütün metrikler: bu hafta, önceki hafta, değişim, önceki 4 haftanın ortalaması; günlük grafik ve son 8 hafta |
| Ne değiştirdi? | Farkı hangi kampanyaların yarattığı ve asıl neden: gösterim fiyatı, tıklama oranı ya da dönüşüm oranı |
| Kampanyalar, reklam grupları | Harcama, tıklama, tıklama oranı, tıklama maliyeti, dönüşüm, dönüşüm başı maliyet, değişim ve kanıt |
| Kreatifler | Aynı metrikler, ayrıca harcama payı, sıklık, ilk saniyelerde tutma, sonuna kadar tutma, yayında kaç gün, etiket ve nerede kaybettiği |
| Google'a özel | Öğeler, anahtar kelimeler, kalite puanı, arama terimleri, dönüşümsüz aramalar, PMax kanalları |
| Kırılımlar | Yerleşim, yaş, cinsiyet, cihaz, bölge, saat, yeni ve mevcut müşteri |
| Kontrol listesi | Önem sırasıyla sorunlar ve fırsatlar, kanıtı ve önerisiyle |

**Örneğe bak:** [`ornek/ornek-haftalik-rapor.html`](ornek/ornek-haftalik-rapor.html) ve [`ornek/ornek-haftalik-rapor.xlsx`](ornek/ornek-haftalik-rapor.xlsx). Marka ve bütün rakamlar kurgusaldır. GitHub HTML dosyasını kod olarak gösterir; dosyayı indirip tarayıcıda aç.

Kreatif tablosundan kısaltılmış bir örnek (kurgusal marka):

| Kreatif | Durum | Harcama | Pay | İlk 3 sn | Tıklama oranı | Dönüşüm | Dönüşüm başı maliyet | Okuma |
|---|---|---|---|---|---|---|---|---|
| Fiyat_Ece_UGC | Yoruluyor | 25.498,09 TL | %30,0 | %28,0 | %0,66 (-0,30 puan) | 100 (-%15,3) | 254,98 TL (+%20,7) | tıklama oranı %31 düştü |
| Cihaz_Can_EskiLaptop | Güçlü | 10.526,64 TL | %12,4 | %41,0 | %1,42 | 115 (yeni) | 91,54 TL | bu dönem başladı; çok tıklatıyor |
| Marka_Filmi_30sn | Ortalama | 9.060,42 TL | %10,7 | %13,0 | %0,62 (+0,01 puan) | 25 (+%31,6) | 362,42 TL (-%27,3) | ilk saniyede kaybediyor |

### 4. Nasıl okunur?

**Kreatif etiketleri**

| Etiket | Anlamı |
|---|---|
| Güçlü, Zayıf | Hedeften ya da aynı amaçlı kreatiflerden kesin iyi veya kötü |
| Yoruluyor | Tıklama oranı önceki döneme göre %20'den fazla düştü ve bu şans değil |
| Ortalama | Kanıtlanmış bir fark yok |
| Veri az, Yeni | Karar vermek için erken, dokunma |

- **Kanıt sütunu** maliyet değişiminin şansla açıklanıp açıklanamayacağını söyler. "Zayıf" yazıyorsa yüzde büyük olsa da ona göre işlem yapma.
- **Trafik ve erişim kampanyaları** dönüşüm maliyetiyle değil, kendi amaçlarıyla değerlendirilir.
- **Marka araması ve yeniden hedefleme** hep ucuz görünür, çünkü o insanlar zaten sana geliyordu.
- **Platformların dönüşümleri toplanmaz.** Her platform kendi kuralıyla sayar, aynı satışı ikisi de yazabilir.
- **Son günler** biraz kötü görünebilir. Geç gelen dönüşümler sonradan eklenir.

## Denetim

Raporları tek klasöre koy ve yaz. Gün gün, 60-90 günlük veri gerekir.

| Şunu yaz | Şunu al |
|---|---|
| "veriler/google klasöründeki hesabı denetle, hedef maliyetim 250 TL" | Denetim raporu ve yapılacaklar listesi |
| "Meta'da dönüşüm maliyeti üç aydır neden artıyor?" | Nedeni açıklayan kısa cevap |
| "Boşa giden aramaları bul" | Gözden geçirilmiş negatif kelime listesi (Google) |
| "GMV Max gerçekten satıyor mu?" | Ek satış tahmini (TikTok Shop) |

Yukarıdaki şart olan raporlar denetim için de yeterli, yalnız dönemi uzat. Google'da arama terimleri, kampanya ayarları ve değişiklik geçmişi çok işe yarar. Hepsi için en değerli ek dosya mağazanın ya da CRM'in günlük gerçek satışıdır: tarih, sipariş sayısı, net gelir. Menü yolları her denetim skill'inin `references/data-access.md` dosyasında.

Denetimde **israf** iki sayıyla verilir: alt sınır kanıtlanan kısım, üst sınır olabilecek en yüksek tutar. Son birkaç gün hesaba katılmaz, çünkü o günlerin dönüşümleri hâlâ geliyor; bu yüzden toplamlar panelden farklı olabilir.

## Sunum

Performans skill'leri aynı dosyalardan slaytlı bir sunum da hazırlar: "Bu raporlardan sunum hazırla" yaz. Her dosya bir slayt olur, dosyası olmayan slayt görünmez. Dosyaların hepsini **aynı tarih aralığıyla** indir. Event ve funnel bölümünü yalnız istersen ekler.

`sunum.html` tarayıcıda açılır, ok tuşlarıyla ilerler. Hangi raporun hangi slaytı ürettiği `references/sunum.md` içinde.

## Sorun çıkarsa

| Belirti | Çözüm |
|---|---|
| Kreatif bölümü yok | Reklam düzeyinde rapor ekle. PMax için öğe raporu gerekir |
| Yanlış hafta seçildi | Tarihleri yaz: "14-20 Aralık" (`--start 2026-12-14 --end 2026-12-20`) |
| Karşılaştırma boş | Önceki hafta dosyada yok. Daha uzun dönem indir ya da `onceki_hafta` klasörü ekle |
| Dönüşümler paneldekinden farklı | Meta'da "Sonuçlar" sütunu farklı olayları karıştırır. "Satın alma sütununu kullan" de (`--map conversions="Satın alma"`) |
| Toplamlar 1.000 kat yanlış | "Ondalık ayırıcı virgül" de (`--decimal ,`) |
| "Rapor yazılmadı. yorum.json içinde düzeltin" | Yorumda veride olmayan bir sayı var. Claude düzeltip yeniden çalıştırır |
| "Need a campaign report segmented by day" | Denetim gün gün rapor ister. Raporu güne bölerek indir ya da haftalık rapor iste |
| Kanıt hep zayıf, etiketler "Veri az" | Haftalık hacim düşük. Aylık rapor iste |

## Betikleri elle çalıştırmak

Claude bunları kendisi çalıştırır. Elle denemek istersen:

```bash
# Haftalık rapor. İlk çalıştırma tabloları ve rapor/yorum.json taslağını yazar.
python3 skills/ads-performance/scripts/perf.py --google veriler/google --meta veriler/meta --tiktok veriler/tiktok \
  --urun "Ürün adı" --hedef google=230 --hedef meta=250 --hedef tiktok=250 --out rapor
# yorum.json'ı düzenle, "gozden_gecirildi": true yap, aynı komutu yeniden çalıştır.

# Tek platform ve aylık
python3 skills/meta-ads-performance/scripts/perf.py --meta veriler/meta --urun "Ürün adı" --donem ay --out rapor_ay

# Sunum: önce yorum dosyası, onu doldurduktan sonra son hali (doldurmadan bakmak için ikincisine --draft ekle)
python3 skills/google-ads-performance/scripts/deck.py veriler/google --platform google --target-cpa 230 --out sunum_out --template
python3 skills/google-ads-performance/scripts/deck.py veriler/google --platform google --target-cpa 230 --out sunum_out

# Denetim: hesaplar, sonra doldurulacak yorum dosyası, sonra rapor
python3 skills/google-ads-audit/scripts/audit.py veriler/google --target-cpa 230 --brand "marka" --out audit_out
python3 skills/google-ads-audit/scripts/report.py --out audit_out --lang tr --template
python3 skills/google-ads-audit/scripts/report.py --out audit_out --lang tr

# Hedef maliyetini bilmiyorsan: aylık fiyat, marj, iptal oranı ve denemeden ücretliye geçişten hesapla
python3 skills/google-ads-audit/scripts/economics.py subscription --arpu 199 --margin 0.60 --churn 0.09 --trial-to-paid 0.45
```

Platformun o hafta verisi yoksa `--atla tiktok="Kampanya duraklatıldı"` ekle; raporda nedeniyle görünür. Görseller için `--gorseller klasor/`. Bütün seçenekler: `perf.py --help`.

## Test

```bash
python3 skills/ads-performance/scripts/selftest.py
python3 skills/google-ads-audit/scripts/selftest.py
python3 skills/meta-ads-audit/scripts/selftest.py
python3 skills/tiktok-ads-audit/scripts/selftest.py
```

Testler, içine bilinen olaylar yerleştirilmiş sahte hesaplar üretir: yorulan kreatif, güçlü yeni kreatif, maliyeti artan kampanya, dönüşümsüz harcama. Betiklerin bunları bulduğunu, sakin hesaplarda yanlış alarm vermediğini ve uydurma bir sayıyı reddettiğini kontrol eder.

## Sınırlar

- Skill'ler henüz platformlardan indirilmiş gerçek dosyalarla ya da canlı bir API bağlantısıyla denenmedi. İlk raporda her platformun toplam harcama, tıklama ve dönüşümünü kendi arayüzüyle karşılaştır.
- TikTok API sorgularındaki yaş, yerleşim ve erişim alanlarının adları doğrulanamadı. Hata alırsan o kırılımı arayüzden indir.
- Platform kuralları Aralık 2026'da kontrol edildi. "Reported" işaretli bilgiler basın kaynaklıdır, kullanmadan önce doğrula.
- Platformların bildirdiği dönüşümler iddiadır. Reklamın gerçekten ek satış getirdiğini yalnız bir artış testi gösterir.

## Gizlilik

İndirilen raporlar ve çıktılar gerçek hesap verisi içerir. `.gitignore` yukarıdaki klasör ve dosya adlarını dışarıda bırakır; yine de her commit'ten önce `git status` ile kontrol et. Raporu paylaşırken içinde harcama ve maliyet bilgisi olduğunu unutma.

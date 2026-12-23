# Reklam hesabı denetim skill'leri

Google Ads, Meta Ads ve TikTok Ads hesaplarını denetleyen üç Claude skill'i. Neyin yanlış olduğunu, kaça mal olduğunu ve önce ne yapılması gerektiğini bulur.

Hesapları Python betikleri yapar, yorumu Claude yapar. Skill'ler salt okumadır: hesapta hiçbir şeyi değiştirmez, onaylanacak bir plan üretir.

| Skill | Kontrol | Öne çıkan analizler |
|---|---|---|
| `google-ads-audit` | 53 | Boşa giden aramalar, marka ve marka dışı ayrımı, Performance Max, çift sayılan dönüşümler |
| `meta-ads-audit` | 45 | Yıpranan reklamlar, fazla bölünmüş reklam setleri, satış hunisindeki kırılmalar |
| `tiktok-ads-audit` | 49 | Videoların yıpranma hızı, GMV Max'in gerçekten ek satış getirip getirmediği |

## Kurulum

`skills/` içindeki klasörleri şu yerlerden birine kopyala:

- Tek proje için: `.claude/skills/`
- Tüm projeler için: `~/.claude/skills/`
- Bir plugin için: plugin'in kendi `skills/` klasörü

```bash
mkdir -p ~/.claude/skills
cp -R skills/* ~/.claude/skills/
```

Python 3.9 veya üstü yeterli. Ek paket gerekmez.

## Kullanım

Claude'a normal cümleyle sor:

- "Google Ads hesabımı denetle"
- "Meta'da EBM neden arttı?"
- "Hangi reklamı kapatayım?"
- "GMV Max gerçekten satıyor mu?"
- "Bu raporlardan sunum hazırla"

Betikleri doğrudan da çalıştırabilirsin:

```bash
python3 skills/google-ads-audit/scripts/audit.py veriler/ --target-cpa 250 --brand "marka" --backend siparisler.csv --out audit_out
```

## Sunum

Üç skill de rapor dosyalarından Türkçe bir sunum hazırlar. Her rapor bir slayt olur: başlıkta bulgu, altında grafikler ve üç soru: veri ne diyor, neyi kaçırıyoruz, ne yapmalı?

```bash
S=skills/google-ads-audit/scripts/deck.py          # Meta ve TikTok için kendi klasörlerindeki deck.py
python3 $S veriler/ --platform google --target-cpa 250 --brand "marka" --rivals "rakip" --out audit_out --template
# audit_out/sunum_yorum.json doldurulur (Claude bunu yapar), sonra:
python3 $S veriler/ --platform google --target-cpa 250 --brand "marka" --rivals "rakip" --out audit_out
```

Sonuç tek dosyalık `sunum.html`: tarayıcıda açılır, ok tuşlarıyla ilerler, yazdırınca her slayt bir PDF sayfası olur. Haftalık toplamlar yeterlidir; gün kırılımı varsa trend ve yorulma slaytları da eklenir. Metindeki bir sayı veride yoksa sunum yazılmaz. Event ve funnel bölümü isteğe bağlıdır: `--funnel`.

Hangi dosyanın hangi slaytı ürettiği `references/sunum.md` içinde.

## Gereken veri

- **Google Ads:** gün bazında kampanya raporu, 60-90 gün. Arama terimleri raporu da önerilir.
- **Meta ve TikTok:** gün bazında, reklam düzeyinde rapor, 60-90 gün.
- **Hepsi için:** hedef EBM ya da kâr marjı ve mağazanın gerçek sipariş sayıları.

CSV, Excel ve API'den gelen JSON okunur. Türkçe başlıklar ve 1.234,56 sayı biçimi desteklenir. Ayrıntılar her skill'in `references/data-access.md` dosyasında, hazır API sorguları `assets/` klasöründe.

Aylık fiyat, marj ve iptal oranından izin verilen EBM'yi hesaplamak için:

```bash
python3 skills/google-ads-audit/scripts/economics.py subscription --arpu 199 --margin 0.60 --churn 0.09 --trial-to-paid 0.45
```

## Test

```bash
python3 skills/google-ads-audit/scripts/selftest.py
python3 skills/meta-ads-audit/scripts/selftest.py
python3 skills/tiktok-ads-audit/scripts/selftest.py
```

Test, içine bilinen sorunlar yerleştirilmiş sahte hesaplar üretir ve denetimin bunları bulduğunu, sağlıklı hesaplarda ise sessiz kaldığını kontrol eder.

## Sınırlar

- Şimdiye kadar yalnız sahte hesaplarla test edildi. İlk gerçek denetimin toplamlarını platformun kendi arayüzüyle karşılaştır.
- Platform kuralları Aralık 2026'da kontrol edildi. "Reported" işaretli bilgiler basın kaynaklıdır, kullanmadan önce doğrula.
- Platformların bildirdiği dönüşümler iddiadır. Reklamın gerçekten ek satış getirdiğini yalnız bir artış testi gösterir.

## Gizlilik

Denetim çıktıları (`audit_out/`) ve indirilen raporlar gerçek hesap verisi içerir. `.gitignore` bunları dışarıda bırakır; yine de her commit'ten önce `git status` ile kontrol et.

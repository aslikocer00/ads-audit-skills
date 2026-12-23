"""Turkish background knowledge for the presentation: what each report cannot show, and the usual next step.
Defaults only. The reviewer replaces them with what is true for this account."""
MISS = {
 'split': 'Türlerin aynı dönüşümü sayıp saymadığı bu tabloda görünmez. Kurulum, sepet ve satın alma karışıksa maliyetler karşılaştırılamaz. Üst huni türlerinin marka aramasına katkısı da burada yok.',
 'camps': 'Marka ve yeniden hedefleme kampanyaları ucuz görünür, çünkü o insanlar zaten size geliyordu. Diğer kampanyaların bu talebe katkısını son tık göstermez.',
 'scatter': 'Dikey eksen logaritmiktir: küçük görünen mesafe büyük para farkı olabilir. Erişim amaçlı kampanyalar satış maliyetiyle yargılanmamalı.',
 'trend': 'Günlük oynamaların çoğu şanstır. Son günlerin dönüşümleri hâlâ geliyor olabilir. Site değişiklikleri ve kampanya dönemleri grafikte işaretli değil.',
 'adgroups': 'Stok, kampanya dönemi ve sezon talebi yönlendirir ama raporda görünmez. Az harcayan grupların maliyeti henüz kanıtlanmış değildir.',
 'keywords': 'Kelimenin kendisi değil, eşleştiği aramalar önemlidir. Geniş eşlemenin pahalılığı kısmen niyet farkından gelir.',
 'terms': 'Google bazı aramaları gizlilik nedeniyle göstermez. Dönüşümsüz harcamanın bir bölümü şanstır; hepsi israf değildir.',
 'ads': 'Hangi mesajın sattığı, tek reklam çalışan gruplarda öğrenilemez. Reklam gücü performans değil, doluluk ölçüsüdür.',
 'landing': 'Sayfa bazında hız ve satın alma oranı bu raporda yoktur. Aynı sayfanın farklı niyetteki trafiği farklı dönüştürmesi normaldir.',
 'assets': 'Varlık dönüşümleri kampanyalar arasında tekrar sayılır, toplanamaz. Görselin kendisini görmeden neden kazandığı söylenemez.',
 'audiences': 'Mevcut müşterilerin hariç tutulup tutulmadığı bu raporda belli değildir. Gözlem modu veri toplar, teslimatı değiştirmez.',
 'auction': 'Gösterim payı aralık olarak gelirse gerçek pay bilinmez. Bütçe ve sıralama kaynaklı kayıp için kampanya kırılımı gerekir.',
 'agegender': 'Fark yaştan mı, o yaşa giden kampanyadan mı geliyor ayrılmıyor. "Bilinmeyen" kitlenin kim olduğu görünmez.',
 'devices': 'Kullanıcı telefonda görüp bilgisayarda satın alabilir. Uygulama kurulumu ile web satışı aynı sütundaysa mobil olduğundan ucuz görünür.',
 'dayhour': 'Gösterim yoğunluğu satış yoğunluğu değildir. Saat kırılımında dönüşüm yoksa zamanlama kararı verilemez.',
 'optscore': 'Skor kârlılığı değil, önerilere uyumu ölçer. Önerilerin bir bölümü harcamayı artırmaya yöneliktir.',
 'placements': 'Maliyet ve dönüşüm sütunu yoksa bir yerleşimin verimsiz olduğu kanıtlanamaz, yalnız yoğunluk görülür.',
 'placecost': 'Ortalama maliyet, oraya konacak ek paranın maliyeti değildir. Otomatik dağıtım her yerde önce ucuz fırsatı alır; pahalı görünen yeri kesmek toplamı artırabilir.',
 'region': 'Bölge farkı çoğu zaman teslimat, fiyat ya da nüfus yapısından gelir. Az harcanan illerin maliyeti kanıtlanmış değildir.',
 'ev_struct': 'Hangi kaynağın doğru olduğunu bu liste söylemez. Ödeme sistemindeki gerçek satışla karşılaştırma gerekir.',
 'ev_mix': 'Kurulumdan ya da kayıttan gelire giden yol reklam hesabına taşınmıyorsa ucuz dönüşümün kaliteli olup olmadığı bilinmez.',
 'adsets': 'Öğrenmede olmak ceza değildir. Asıl soru, birleştirilen setlerin aynı hedefe ve teklife hizmet edip etmediğidir.',
 'topads': 'Reklamların kendisi bu tabloda görünmez. Az harcamayla ucuz görünen reklam, büyütülünce pahalanabilir.',
 'wear': 'Hedef kitlesi ya da yerleşimi değişen reklam da yorulmuş gibi görünebilir. Yorumlar ve olumsuz geri bildirim burada yok.',
 'video': 'İzlenme oranı satışın kendisi değildir. Az izlenen ama çok satan videolar vardır.',
 'concepts': 'Fikirler yalnız reklam adından çıkarıldı. Aynı fikrin farklı adlarla yüklenmiş olması mümkündür.',
 'attribution': 'Platformun saydığı dönüşüm, reklamın yarattığı ek satış değildir. Bunu yalnız artış testi gösterir.',
 'segments': 'Müşteri listesi güncel değilse mevcut müşteri yeni gibi görünür.',
 'frequency': 'Sıklık tek başına sorun değildir. Erişim büyümeyi bıraktığında ve maliyet arttığında sorundur.',
 'steps': 'Adımlar arasında kimin neden vazgeçtiği görünmez. Olay tanımı değiştiyse kırılma gerçek olmayabilir.',
 'identity': 'Üretici gönderileri ile kendi yüklemeleriniz farklı fikirler taşıyorsa fark hesaptan değil, videodan gelir.',
 'gmv': 'GMV Max, çalıştığı sürece ürünlerin organik siparişlerini de sayar. ROI reklamın getirisi değildir.',
 'channels': 'Video ve görüntülü reklam sonraki aramalara yardım ediyor olabilir. Bu tablo yalnız doğrudan sonucu gösterir.',
}
ACT = {
 'split': 'Kampanya ve dönüşüm eylemi kırılımını alın, türleri aynı satış tanımıyla karşılaştırın. Üst huniye ayrı ölçüt verin.',
 'camps': 'Kırmızı kampanyalarda önce sorgu, reklam ve sayfayı inceleyin. Sonra hedefi ya da bütçeyi %10-20\'lik adımlarla değiştirin.',
 'scatter': 'Her kampanyaya tek bir ana ölçüt atayın. Harcamayan açık kampanyaları kapatın.',
 'trend': 'Kırılma günlerini site sürümleri ve değişiklik geçmişiyle eşleştirin.',
 'adgroups': 'Kanıtlanmış pahalı grupları durdurun. Aktif reklamı olmayan grupları temizleyin.',
 'keywords': 'Satan aramaları tam eşlemeye alın. Geniş eşlemeyi yalnız hedef maliyeti olan kampanyalarda bırakın.',
 'terms': 'Alakasız temaları kampanya düzeyinde engelleyin. Alakalı ama satmayan aramaların sayfasını düzeltin.',
 'ads': 'Ana gruplarda en az iki farklı mesaj çalıştırın: fayda, fiyat, kanıt.',
 'landing': 'En çok para alan ilk beş sayfayı telefonda açıp deneyin. Marka trafiğini satın alma sayfasına gönderen bir test kurun.',
 'assets': 'Kazanan mesajı arama reklamlarına taşıyın. Zayıf varlıkları yenisiyle değiştirin.',
 'audiences': 'Mevcut müşteri listesini yükleyip kazanım kampanyalarından hariç tutun.',
 'auction': 'Kampanya bazında kayıp gösterim payı raporu alın. Rakibin geçtiği marka kelimelerinde kaliteyi ve teklifi gözden geçirin.',
 'agegender': 'Yaş kırılımını kampanya türüyle birlikte inceleyin. Tek başına yaşa bakarak kesinti yapmayın.',
 'devices': 'Cihaz maliyetini dönüşüm eylemine göre ayırın. TV ekranına ayrı ölçüt verin.',
 'dayhour': 'Saat bazında dönüşüm raporu alın, kararı ondan sonra verin.',
 'optscore': 'Önerileri tek tek okuyun, otomatik uygulamayı kapatın.',
 'placements': 'Yoğun ve alakasız yerleşimleri hariç tutan bir test kurun, toplam sonucu karşılaştırın.',
 'placecost': 'Yerleşim kesmeyin. İş gerekçesi varsa test ederek hariç tutun.',
 'region': 'Teslimat yapılmayan yerleri çıkarın. Diğer farkları izleyin.',
 'ev_struct': 'Her platformda tek ana satın alma eylemi bırakın, diğerlerini ikincil yapın. İşlem numarasıyla tekilleştirin.',
 'ev_mix': 'Satın almayı ana hedef yapın. Kurulum, sepet ve yenilemeyi ikincil sinyale çevirin.',
 'adsets': 'Aynı ülke, hedef ve teklife sahip setleri birleştirin.',
 'topads': 'Kanıtlanmış pahalı reklamları, yerine geçecek reklam hazır olunca kapatın.',
 'wear': 'Yeni açılış ve yeni yüzle yedekleri şimdi üretin. Çalışan reklamı düzenlemeyin.',
 'video': 'Her videonun insan kaybettiği noktayı yeniden çekin, gerisini koruyun.',
 'concepts': 'Yeni renk değil, yeni satın alma nedeni sipariş edin.',
 'attribution': 'Dönüşüm artışı ya da bölge testi kurun. Kararı ve eşiği testten önce yazın.',
 'segments': 'Listeyi haftalık yenileyin, yeni müşteri başına maliyeti ayrı raporlayın.',
 'frequency': 'Erişim durduysa bütçeyi değil, fikir sayısını artırın.',
 'steps': 'En çok kayıp olan adımı telefonda, uygulama içinden kendiniz deneyin.',
 'identity': 'Aynı videoyu iki hesaptan yayımlayıp karşılaştırın.',
 'gmv': 'Toplam mağaza satışının reklam harcamasıyla nasıl değiştiğine bakın. Ürün grubu ayırarak iki haftalık test yapın.',
 'channels': 'PMax\'e hedef koyun, zayıf kanalları kısın, marka aramalarını izleyin.',
}
EVENTS = {   # step -> event name per platform
 'google': dict(visit='page_view', view='view_item', install='first_open', signup='sign_up', cart='add_to_cart', checkout='begin_checkout', payinfo='add_payment_info', trial='start_trial (özel)', purchase='purchase', activation='first_use (özel)', renew='renew (çevrimdışı)', churn='cancel (kitle)', lead='generate_lead', qualified='qualify_lead', crm='çevrimdışı dönüşüm'),
 'meta': dict(visit='PageView', view='ViewContent', install='Uygulama yükleme', signup='CompleteRegistration', cart='AddToCart', checkout='InitiateCheckout', payinfo='AddPaymentInfo', trial='StartTrial', purchase='Purchase / Subscribe', activation='Özel olay', renew='Subscribe (yenileme ayrı)', churn='Özel kitle', lead='Lead', qualified='Conversions API aşaması', crm='Conversions API'),
 'tiktok': dict(visit='Pageview', view='ViewContent', install='Uygulama yükleme', signup='CompleteRegistration', cart='AddToCart', checkout='InitiateCheckout', payinfo='AddPaymentInfo', trial='StartTrial', purchase='Purchase / Subscribe', activation='Özel olay', renew='Events API (ayrı)', churn='Özel kitle', lead='Lead / SubmitForm', qualified='Events API aşaması', crm='Events API')}
STEP = dict(aware='Farkındalık', visit='Sayfa / ekran görüntüleme', view='İçerik / paket görüntüleme', install='Kurulum / ilk açılış', signup='Kayıt / giriş', cart='Paket seçimi · sepete ekle', checkout='Ödeme başlatma', payinfo='Ödeme bilgisi', trial='Deneme başlangıcı', purchase='Satın alma', activation='İlk kullanım (aktivasyon)', renew='Yenileme', churn='İptal / kayıp', lead='Form / lead', qualified='Nitelikli lead', crm='Çevrimdışı / CRM değeri')
MODEL = dict(abonelik=['visit', 'view', 'install', 'signup', 'cart', 'checkout', 'payinfo', 'trial', 'purchase', 'activation', 'renew', 'churn', 'crm'], magaza=['visit', 'view', 'signup', 'cart', 'checkout', 'payinfo', 'purchase', 'churn', 'crm'], lead=['visit', 'view', 'lead', 'qualified', 'purchase', 'crm'])
GROUPS = [('Farkındalık', ['aware']), ('Ziyaret · Kurulum', ['visit', 'view', 'install']), ('Kayıt · Niyet', ['signup', 'cart', 'lead']), ('Ödeme', ['checkout', 'payinfo']), ('Satın alma', ['trial', 'purchase', 'qualified']), ('Aktivasyon · Elde tutma', ['activation', 'renew', 'churn', 'crm'])]
IDEAL = dict(aware=('Raporlama', 'Marka arama hacmi, izleme'), visit=('Raporlama', 'Bot trafiğini ayıkla'), view=('Kitle', 'Yeniden hedefleme havuzu'), install=('İkincil', 'Uygulama kampanyasının ilk sinyali'), signup=('İkincil', 'Hacim azsa geçici ana hedef'), cart=('Kitle', 'Sepeti bırakanlar'), checkout=('İkincil', 'Ödeme kaybını ölç'), payinfo=('İkincil', 'Ödeme sorununu ayır'), trial=('İkincil', 'Hacim azsa ana hedef; ücretliye geçişle doğrula'), purchase=('Birincil', 'Tüm satış kampanyalarının ana hedefi: değer, işlem no, plan, yeni müşteri'), activation=('Kalite', 'Kullanmayan aboneyi ayıkla'), renew=('Değer', 'Kazanım hedefinden ayrı tut'), churn=('Kitle', 'Hariç tut ya da geri kazan'), lead=('İkincil', 'Ucuz lead tuzağına dikkat'), qualified=('Birincil', 'Asıl hedef: nitelikli lead'), crm=('Değer', '30. gün hâlâ müşteri mi?'))
BIDMAP = {
 'google': [('Arama · marka', 'Satın alma (web)', 'Hedef gösterim payı ya da sıkı hedef EBM'), ('Arama · marka dışı', 'Satın alma (değerli)', 'Hedef EBM; değer güvenilir olunca hedef ROAS'), ('Performance Max', 'Satın alma + yeni müşteri', 'Hedefli çalıştır, markayı hariç tut'), ('Uygulama', 'Uygulama içi satın alma', 'Hacim yetmezse kayıt ile başla'), ('Demand Gen · Video', 'Etkileşimli görüntüleme', 'Ölçüt: marka araması ve yeni ziyaret')],
 'meta': [('Satış · yeni müşteri', 'Satın alma / abonelik', 'En yüksek hacim ya da maliyet hedefi; mevcut müşteri hariç'), ('Satış · yeniden hedefleme', 'Satın alma', 'Küçük bütçe, artış testiyle doğrula'), ('Lead', 'Nitelikli lead', 'CRM aşaması Conversions API ile dönsün'), ('Uygulama', 'Uygulama içi olay', 'Hacim yetmezse kayıt'), ('Bilinirlik', 'Erişim / izleme', 'Ölçüt: marka araması artışı')],
 'tiktok': [('Web satış · Smart+', 'Satın alma / abonelik', 'Azami dağıtım; hacim oturunca maliyet sınırı'), ('Uygulama', 'Uygulama içi olay', 'Hacim yetmezse kayıt'), ('Arama reklamları', 'Satın alma', 'Marka ve kategori aramaları'), ('TikTok Shop · GMV Max', 'Mağaza satışı', 'ROI hedefi ek satıştan hesaplanır'), ('Video izlenme', '6 saniye izleme', 'Ölçüt: marka araması ve anket')]}
PARAMS = {'google': ['transaction_id', 'value (net)', 'currency', 'plan / ürün', 'new_customer', 'gclid · gbraid · wbraid'], 'meta': ['event_id', 'value (net)', 'currency', 'content_ids', 'e-posta ve telefon (hash)', 'fbc · fbp', 'external_id'], 'tiktok': ['event_id', 'value (net)', 'currency', 'content_id', 'e-posta ve telefon (hash)', 'ttclid · _ttp', 'external_id']}
INFRA = {'google': ['<b>Gelişmiş dönüşümler</b>: hash\'lenmiş e-posta ve telefonla eşleşme', '<b>Sunucudan satın alma</b>: ödeme sisteminden, işlem numarasıyla', '<b>Onay modu</b>: banttaki seçim reklam etiketine ulaşmalı', '<b>Çevrimdışı aktarım</b>: 30. gün hâlâ abone olanlar'], 'meta': ['<b>Piksel + Conversions API</b>: aynı olay kimliğiyle', '<b>Eşleştirme verisi</b>: e-posta, telefon, tıklama kimliği', '<b>Mevcut müşteri tanımı</b>: haftalık yenilenen liste', '<b>Artış testi</b>: yılda en az bir kez'], 'tiktok': ['<b>Piksel + Events API</b>: aynı olay kimliğiyle', '<b>ttclid</b>: ödeme sayfasına kadar taşınmalı', '<b>Olay sayımı</b>: abonelik ve kayıtta "bir kez"', '<b>Satın alma sonrası soru</b>: "Bizi nereden duydunuz?"']}
# (slide keys that already cover it, report to ask for)
NEED = {'google': [('', 'Kampanya × dönüşüm eylemi kırılımı'), ('islost', 'Bütçe ve sıralama kaynaklı kayıp gösterim payı'), ('trend', 'Son 60-90 gün, gün gün kampanya raporu'), ('terms', 'Arama terimleri raporu'), ('landing', 'Açılış sayfası raporu, dönüşümle birlikte'), ('devices', 'Cihaz kırılımı'), ('agegender', 'Yaş ve cinsiyet kırılımı'), ('auction', 'Açık artırma analizi'), ('hourcost', 'Saat bazında maliyet ve dönüşüm')],
        'meta': [('trend', 'Reklam düzeyinde, gün gün rapor (60-90 gün)'), ('segments', 'Kitle segmenti kırılımı (yeni / mevcut)'), ('placecost', 'Yerleşim kırılımı'), ('agegender', 'Yaş ve cinsiyet kırılımı'), ('frequency', 'Reklam seti bazında erişim ve sıklık'), ('', 'Events Manager eşleştirme ve tekilleştirme ekranı'), ('', 'Reklamların görselleri ya da önizleme bağlantıları')],
        'tiktok': [('trend', 'Reklam düzeyinde, gün gün rapor (60-90 gün)'), ('placecost', 'Yerleşim kırılımı'), ('agegender', 'Yaş ve cinsiyet kırılımı'), ('identity', 'Spark Ads ve marka hesabı kırılımı'), ('', 'Events Manager tanılama ekranı'), ('', 'Videoların kendisi ya da bağlantıları')]}
ASK = ['Hedef maliyet, kâr marjı ya da müşteri başına gelir', 'Aynı dönemin gerçek satış ve yeni müşteri sayısı', 'Dönem içinde site, fiyat ya da kampanya değişikliği oldu mu?']

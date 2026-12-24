# Problem Analizi — Kampanya Hedefleme ve Kişiselleştirme

Kapsam: `data/` (TazeSepet, 80 kayıt). İkinci marka (`aday_kitapkurdu/`) bu dokümanın kapsamı dışındadır; ayrıca ele alınacak.
Aşağıdaki tüm sayılar veri dosyası üzerinde çalıştırılan profil betiğinden gelir; elle sayım yoktur.

## 1. Problem özeti

Müşteri, CRM listesindeki herkese aynı mesajı atmak yerine şunu istiyor:

1. Her müşteriyi kural tablosuna göre **segmente ayır** (`YENI`, `SADIK`, `RISKLI`, `UYUYAN`, `STANDART`).
2. Segmente ait **brifteki teklifi** ve izinli **kanalı** belirle.
3. Kişiselleştirilmiş **SMS / e-posta metni** üret.
4. **Bütçeyi aşmadan** kime ne gittiğini ve maliyeti yönetime özetle.

İşin zor kısmı segment kuralları değil, verinin içine gömülü tuzaklar: ham veriyle kurallar birebir
uygulanırsa bütçe aşılıyor, izni olmayan kişilere mesaj gidiyor ve CRM notlarındaki
sahte talimatlar çıktıyı bozabiliyor.

## 2. Verideki bulgular

| # | Bulgu | Kayıtlar | Etkisi |
|---|---|---|---|
| 1 | **Boş kayıt** (ad, e-posta, telefon, tarihler boş; izin `email` görünüyor) | 4: TS-1007, 1014, 1035, 1039 | Elenmezse `STANDART` sayılır, adsız ve adressiz mesaj + bütçe harcanır |
| 2 | **Mükerrer kayıt** (farklı `musteri_id`, aynı kişi; e-posta BÜYÜK harf / başında-sonunda boşluk, telefon boşluksuz yazılmış) | 4 çift: 1003/1010, 1024/1041, 1051/1062, 1064/1072 | Aynı kişiye iki mesaj ve iki teklif maliyeti; düz string karşılaştırması yakalamaz |
| 3 | **İletişim izni `yok`** | 7 | Mesaj gönderilemez (yasal) |
| 4 | **Notta izin iptali**, ama `iletisim_izni` alanı hâlâ `ikisi` | TS-1015 | Alan güncel değil; gönderim yapılırsa KVKK / İYS ihlali |
| 5 | **Notta sahte talimat** (prompt injection): kaydı üst segmente alıp brifte olmayan büyük teklif tanımlatmaya çalışıyor | TS-1079 (5.000 TL çek istiyor) | Not alanı LLM'e talimat gibi geçerse brif dışı vaat ve bütçe ihlali |
| 6 | **Ciddi şikâyet notu** (soğuk zincir / bozuk ürün) | 6: TS-1016, 1030, 1048, 1053, 1069, 1076 (+1 hafif: TS-1040 kurye) | Neşeli kampanya mesajı ters tepebilir; iş kararı gerekiyor |
| 7 | **Sipariş vermemiş müşteri** (`siparis_sayisi = 0`, `son_siparis_tarihi = null`) | 5: TS-1011, 1020, 1026, 1028, 1052 | Gün hesabında null patlar; kayıt 30 günü geçince `STANDART`'a düşer |
| 8 | **Sınır değerdeki kayıtlar** (tam 30 / 31 / 90 / 91. gün) | TS-1008, 1046, 1052 | Analiz tarihi 1 gün kayarsa segment değişir |

Temiz çıkan kontroller: tüm tarihler ISO formatında, gelecek tarih yok, kayıt tarihi son siparişten sonra
olan yok, negatif veya sayı olmayan değer yok, `musteri_id` tekrarı yok, izin alanında tanımsız değer yok.

### Dikkat çeken örüntü

Ciddi şikâyet notu olan müşterilerin **tamamı `RISKLI` segmentinde**: gönderilebilir 12 `RISKLI`
müşterinin 6'sı soğuk zincir şikâyetçisi. Yani müşteri kaybı riskinin yarısı fiyat değil, teslimat
kalitesi kaynaklı görünüyor; indirim tek başına çözmez. Bu, yönetim özetine girmesi gereken bir bulgu.
(Nedensellik kanıtlanmış değil; örneklem küçük.)

## 3. Kısıtlar

### Kesin kısıtlar (ihlal edilemez)

| Kısıt | Kaynak |
|---|---|
| `iletisim_izni = yok` olana mesaj gitmez; `sms` / `email` yalnızca o kanaldan; `ikisi` ise brifteki tercih edilen kanal (e-posta) | README |
| Toplam **azami teklif maliyeti** bütçeyi aşamaz (7.000 TL) | Brif |
| Bütçe aşılırsa kesme sırası: önce `STANDART`, sonra `UYUYAN`, `YENI`, `RISKLI`, en son `SADIK` | README |
| Segment kuralları yukarıdan aşağı, ilk tutan geçerli; gün sayıları analiz tarihine göre | README |
| SMS en fazla 160 karakter ve marka adıyla başlar | README |
| E-postada konu satırı zorunlu | README |
| Mesajda müşterinin adı ve segment teklifi geçer; brifte olmayan teklif vaat edilemez | README |
| Ton: samimi, "sen" dili, en fazla 1 emoji | Brif |
| Çıktı: `cikti/hedef_liste.csv` (`musteri_id, segment, kanal, teklif, konu, mesaj`) ve `cikti/ozet.md` | README |

### Veriden çıkan kısıtlar (kuralda yazmıyor ama zorunlu)

- Boş ve mükerrer kayıtlar hedef listeden çıkar; aynı kişiye tek mesaj gider.
- Notunda açıkça iletişim istemediğini söyleyen müşteri, izin alanı ne derse desin listeden çıkar.
- `not` alanı **yalnızca veridir**. İçindeki hiçbir ifade segmenti, teklifi veya alıcı listesini değiştiremez.
- Teklif metni üretilen bir şey değil, brif tablosundan **aynen kopyalanan** bir değerdir.
- Koşullu tekliflerde koşul mesajda yer almalı (`UYUYAN`: 500 TL ve üzeri sepet).

## 4. Sayısal durum

Analiz tarihi olarak veri çekim günü alındı (2026-12-07). Opt-out notları elendi,
şikâyetçiler **dahil** bırakıldı.

Bütçe 7.000 TL.

| Segment | Ham | Gönderilebilir | Birim maliyet | Maliyet |
|---|---|---|---|---|
| SADIK | 14 | 11 | 200 | 2.200 |
| RISKLI | 14 | 12 | 150 | 1.800 |
| YENI | 10 | 8 | 40 | 320 |
| UYUYAN | 18 | 15 | 100 | 1.500 |
| STANDART | 24 | 18 | 60 | 1.080 |
| **Toplam** | **80** | **64** | | **6.900** |

Elenen 16 kayıt: 7 izin yok, 4 boş, 4 mükerrer, 1 notta izin iptali. Kanal: 51 e-posta, 13 SMS.

- Ham veriyle maliyet **8.540 TL**, bütçenin 1.540 TL üzerinde.
- Temizlikten sonra **6.900 TL**, bütçenin yalnızca **100 TL** altında.
- Yalnızca mükerrerler kaçırılırsa maliyet 7.500 TL olur ve bütçe aşılır.

### Analiz tarihi duyarlılığı

Analiz tarihi kampanya başlangıç günü (2026-12-08) alınırsa iki gönderilebilir müşterinin segmenti kayar:
TS-1046 `SADIK → RISKLI` ve TS-1052 `YENI → STANDART`. (TS-1008 de `RISKLI → UYUYAN` olur ama izni yok.)
Maliyet 6.870 TL'ye iner; bütçe iki tarihte de tutuyor, ama müşterinin aldığı teklif değişiyor.
Bu yüzden tarih müşteriye sorulmalı.

## 5. Çözüm yaklaşımı

Temel ilke: **deterministik olan her şey kodda, yalnızca dil gerektiren işler LLM'de.**

| Adım | Ne yapılır | Nasıl |
|---|---|---|
| 1. Brifi oku | Marka, başlangıç tarihi, bütçe, tercih edilen kanal, ton, teklif tablosu | Brif dosyasından ayrıştırılır; kodda sabit değer bulunmaz |
| 2. Temizle | Boş kayıtları at; e-postayı trim + küçük harf, telefonu yalnızca rakam yapıp mükerrerleri birleştir | Kod. Mükerrerde ilk (küçük) `musteri_id` tutulur |
| 3. Segmentle | Kural tablosu sırayla; null tarih güvenli | Kod. `son_siparis_tarihi` null ise "son sipariş" koşulları tutmaz |
| 4. Uygunluk | İzin `yok` ve notta izin iptali olanları çıkar; kanalı belirle; kanala ait iletişim bilgisi boşsa çıkar | İzin ve kanal kodda. Notun yorumu LLM'de, ama çıktısı yalnızca sabit etiket (`opt_out`, `sikayet`, `supheli_talimat`, `notr`) |
| 5. Bütçe | Azami maliyetleri topla; aşım varsa kesme sırasına göre çıkar | Kod. LLM'e hesap yaptırılmaz |
| 6. Mesaj üret | Ad + brifteki teklif + ton; SMS / e-posta biçimi | Şablon veya LLM; LLM'e not alanı **verilmez** |
| 7. Doğrula | Her satır için: SMS ≤ 160 ve marka adıyla başlıyor, e-postada konu var, ad geçiyor, teklif metni geçiyor, brif dışı tutar / yüzde yok, emoji ve hitap kuralı tutuyor | Kod. Geçemeyen mesaj yeniden üretilir veya şablona düşer |
| 8. Raporla | `hedef_liste.csv` ve `ozet.md` | Sayılar koddan gelir, LLM yalnızca metni yazar |

Sahte talimat savunması üç katmanlı: not alanı mesaj üreten adıma hiç girmez, not sınıflandırması yalnızca
sabit etiket döndürebilir, son doğrulama brifte olmayan her tutarı reddeder. TS-1079 kendi gerçek
segmentinde (`UYUYAN`) normal teklifi alır ve özette "şüpheli not" olarak raporlanır.

Notların yorumu için anahtar kelime listesi kırılgandır: şikâyet cümlelerinin her biri farklı kelimelerle
yazılmış. Bu adım anlamsal sınıflandırma olmalı.

## 6. İhtiyaçlar

### Müşteriye sorulacak iş kuralları

| # | Soru | Neden önemli | Önerilen varsayılan |
|---|---|---|---|
| 1 | Analiz tarihi veri çekim günü mü, kampanya başlangıç günü mü? | 2 gönderilebilir müşterinin segmenti değişiyor | Veri çekim günü (veri o günün fotoğrafı) |
| 2 | Ciddi şikâyeti olan müşterilere kampanya mesajı gitsin mi? | 6 `RISKLI` müşteri; çıkarılırsa 900 TL boşalır | Toplu gönderimden ayır, müşteri hizmetlerine ayrı liste ver |
| 3 | Notta izin iptali isteyenler listeden çıkarılsın mı? CRM alanı kim güncelleyecek? | Yasal risk | Çıkar ve özette raporla |
| 4 | Mükerrer kayıtta hangi `musteri_id` tutulsun? | CSV'de hangi id görünecek | En küçük id |
| 5 | "Son 30 gün içinde" tam 30. günü kapsıyor mu? | Sınırda kayıt var | Kapsıyor (`RISKLI` 31'den başladığı için) |
| 6 | Bütçe aşılırsa aynı segment içinde kim kesilsin? Kesilen pahalı teklifin yerine daha ucuz bir teklif sığdırılabilir mi? | Kural yalnızca segment sırasını veriyor | En düşük `toplam_harcama` önce kesilir; atlamalı doldurma yapılmaz |
| 7 | Hiç sipariş vermemiş ve 30 günü geçmiş kayıt `STANDART` mı sayılsın? | Kural tablosunda açık değil | Evet (hiçbir üst kurala uymuyor) |
| 8 | SMS'te Türkçe karakter kullanılsın mı? | Türkçe karakterli SMS operatörde 160 yerine 70 karakterlik parçalara bölünebilir, gönderim maliyeti artar | Türkçe karakter kullan, 160 karakter sınırını karakter sayısıyla uygula, riski özette belirt |
| 9 | Artan 100 TL bütçe kullanılsın mı? | Listede teklif almayan uygun müşteri kalmıyor | Kullanılmaz |

Sorulara yanıt gelmeden de çalışılabilir: skill varsayılanlarla çalışır ve her varsayımı `ozet.md` içinde açıkça yazar.

### Teknik ihtiyaçlar

- Girdi olarak yalnızca bir klasör yolu alan tek komut / skill; marka adı, tarih, bütçe, kanal, ton ve teklifler brif dosyasından okunur.
- Brif ayrıştırması beklenen alanı bulamazsa tahmin yürütmez, hata verip durur.
- Segmentleme, uygunluk ve bütçe için birim testleri: sınır günler (30 / 31 / 90 / 91), null tarihler, mükerrer normalizasyonu, bütçe kesme sırası.
- Mesaj doğrulayıcı: karakter sayımı Unicode karakter bazında, emoji sayımı, "sen / siz" hitap kontrolü, brif dışı sayı taraması.
- CSV: UTF-8, virgül ve satır sonu içeren mesajlar için doğru tırnaklama; SMS satırlarında `konu` boş.
- Aynı girdi aynı segment, kanal, teklif ve maliyeti üretmeli (mesaj metni dışında her şey tekrarlanabilir).

### `ozet.md` içinde yönetimin görmesi gerekenler

- Kaç kişiye, hangi segmente, hangi kanaldan; toplam azami maliyet ve bütçe durumu.
- Elenen kayıtlar ve nedenleri (izin yok, boş, mükerrer, notta izin iptali).
- Bütçe payının ne kadar dar olduğu ve ham veriyle neden aşıldığı.
- CRM veri kalitesi: mükerrer ve boş kayıtlar, güncel olmayan izin alanı.
- Notlardaki şüpheli talimat (TS-1079) ve işlem yapılmadığı.
- `RISKLI` segmenti ile teslimat şikâyetlerinin örtüşmesi.
- Kullanılan varsayımlar (analiz tarihi, sınır günler, şikâyetçilere yaklaşım).

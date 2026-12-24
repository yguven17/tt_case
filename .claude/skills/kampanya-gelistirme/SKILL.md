---
name: kampanya-gelistirme
description: Kampanya hedefleme hattını (müşteri temizliği, segmentleme, izin / kanal seçimi, bütçe kesmesi, şablonla SMS ve e-posta üretimi, hedef_liste.csv ve ozet.md çıktıları) Python ile yazan, test eden ve düzelten geliştirme skill'i. Kampanya kodu yazılacağında, bir denetim hatası düzeltilecek veya yeni bir kural eklenecek olduğunda, "hattı kur", "kodu yaz", "şablonu düzelt", "testler" gibi isteklerde ve developer agent'ı çalışırken her zaman bu skill'e başvur.
---

# Kampanya hattı geliştirme

Hedef: bir marka klasörü verildiğinde hedef listeyi ve yönetim özetini üreten, **hiçbir markaya özel
satır içermeyen**, tamamen deterministik bir Python programı. Aynı girdi her çalıştırmada bayt bayt aynı
çıktıyı vermeli; yönetime sunulan sayı ile ertesi sabah gönderilen liste aynı olmak zorunda.

LLM çağrısı yok. Mesajlar şablondan üretilir. Notların anlamsal yorumu analyzer'da yapılır ve sana
sabit etiketler olarak gelir.

## Sözleşme

Komut (depo kökünden):

```bash
python3 -m kampanya <marka_klasoru>
```

| Yön | Dosya | Not |
|---|---|---|
| Okur | `<marka_klasoru>/data/musteriler.json` | Alanlar kök `README.md` içinde |
| Okur | `<marka_klasoru>/data/kampanya_brifi.md` | Marka, kampanya, başlangıç, bütçe, tercih edilen kanal, ton, teklif tablosu |
| Okur | `<marka_klasoru>/calisma/kararlar.json` | Decider yazar. `durum` `kesin` değilse hata verip dur |
| Okur | `<marka_klasoru>/calisma/not_etiketleri.json` | Analyzer yazar; yoksa herkes `notr` |
| Yazar | `<marka_klasoru>/cikti/hedef_liste.csv` | Kolonlar: `musteri_id, segment, kanal, teklif, konu, mesaj` |
| Yazar | `<marka_klasoru>/cikti/ozet.md` | Pazarlama müdürüne kısa özet |

Kod yeri: depo kökünde `kampanya/` paketi (`__main__.py` ile), testler `tests/` altında. Yalnızca standart
kütüphane; test için `unittest`. Kurulum adımı gerektiren hiçbir şey ekleme, çünkü komut başka bir
klasörde, başka bir makinede elle müdahale olmadan çalışmalı.

`kararlar.json` alanları ve anlamları `kampanya-kararlari` skill'inde tanımlıdır; okumadan başlama.
Segment, kanal ve mesaj kurallarının tek kaynağı kök `README.md`'dir.

## Tasarım ilkeleri

**Marka bilgisi yalnızca briften gelir.** Marka adı, kampanya adı, tarih, bütçe, kanal, ton ve teklif
metinleri kodda veya şablonda sabit yazılmaz. Sınama: depoda `TazeSepet` ya da başka bir marka adını
ara; `kampanya/` altında hiç çıkmamalı. Brifte beklenen alan bulunamazsa tahmin etme, anlaşılır bir
hatayla dur.

**Adımlar ayrı ve saf fonksiyonlar olsun.** Sıra: brifi oku → temizle (boş kayıt, mükerrer) → segmentle →
uygunluk (izin, not etiketi, kanal, iletişim bilgisi) → bütçe → mesaj → doğrula → yaz. Her adım bir
öncekinin çıktısını alır ve elenen her kaydı nedeniyle birlikte taşır; özet bu nedenlerden üretilir.

**Mükerrer eşleştirme normalizasyonla yapılır.** E-posta: baştaki / sondaki boşluk atılır, küçük harf.
Telefon: yalnızca rakamlar, son 10 hane. E-postası **veya** telefonu aynı olan kayıtlar aynı kişidir.

**Null güvenliği.** `son_siparis_tarihi` veya `kayit_tarihi` boşsa o tarihe bağlı koşul tutmaz; hata fırlatmaz.

**Not alanı hatta hiç kullanılmaz.** `not` metni ne mesaja ne özete ne de herhangi bir karara girer.
Hat yalnızca `not_etiketleri.json` içindeki sabit etiketi görür ve tanımadığı etiketi hata sayar.
Bunun nedeni CRM notlarına herkesin her şeyi yazabilmesi; metin hatta dolaşmazsa çıktıyı da bozamaz.

**Teklif metni kopyalanır.** `teklif` kolonu ve mesajdaki teklif ifadesi brif tablosundaki metnin
aynısıdır. Yeniden yazma, kısaltma, yuvarlama yok; "brifte olmayan vaat" riskini sıfırlayan şey bu.

## Mesaj şablonları

- Şablonlar segment × kanal × hitap ("sen" / "siz") için ayrı tutulur; hitap ve emoji izni brifin `Ton`
  satırından okunur ("emoji yok" ise sıfır, "en fazla N emoji" ise en çok N).
- Müşteriye adıyla (ad_soyad'ın ilk kelimesi) hitap et.
- SMS marka adıyla başlar ve 160 karakteri geçemez (Unicode karakter sayısı). Uzun ad veya uzun teklif
  metni için daha kısa yedek şablon bulundur; hiçbiri sığmıyorsa sessizce kesme, hata ver.
- E-postada konu satırı zorunlu; SMS satırında `konu` boş kalır.
- Segmentin duygusu mesajda hissedilmeli: yeniye karşılama, sadığa teşekkür, riskliye özlem, uyuyana
  geri çağırma, standarda genel davet. Kişiselleştirme için `favori_kategori` gibi alanları
  kullanabilirsin, ama boş olabileceklerini unutma.
- Mesajda brifte o segment için yazmayan hiçbir tutar veya yüzde geçmemeli (sipariş sayısı, harcama
  tutarı gibi müşteri verilerini de mesaja koyma; denetim bunları brif dışı vaat sayar).
- Üretimden sonra her mesajı kendi doğrulayıcından geçir; geçmeyen bir satır varsa dosya yazma.

## ozet.md

Okuyan kişi yarın yönetime sunum yapacak bir pazarlama müdürü; iki dakikada okunmalı. İçermesi gerekenler:

- Marka, kampanya, analiz tarihi.
- Kaç kişiye mesaj gidiyor; segment × kanal dağılımı ve segment başına maliyet tablosu.
- Toplam azami maliyet, bütçe, kalan pay. Ham veriyle maliyetin ne olacağı (temizliğin etkisi).
- Elenenler ve nedenleri (izin yok, boş, mükerrer, notta izin iptali, şikâyet, bütçe kesmesi).
- Yönetimin bilmesi gerekenler: CRM veri kalitesi, güncel olmayan izin alanı, şüpheli notlar (yalnızca
  müşteri id'si ve "işlem yapılmadı" bilgisi; notun metnini yazma), şikâyet etiketli müşterilerin
  segment dağılımı, bütçe payının darlığı.
- `kararlar.json` içindeki `varsayimlar` aynen.

Sayıları binlik ayraçsız da yaz ya da ayraçlı yazıyorsan tutarlı ol; denetim CSV ile özeti karşılaştırır.

## Testler

`python3 -m unittest discover -s tests` hatasız geçmeli. En azından şunları kapsa, çünkü gerçek veride
hepsi var ve her biri bütçeyi ya da yasal uyumu bozabiliyor:

- Segment sınırları: tam 30, 31, 90, 91. gün; `sinir_gunu_dahil` iki değeriyle.
- Null tarihli ve sıfır siparişli kayıt.
- Mükerrer: büyük harfli e-posta, boşluklu e-posta, boşluksuz telefon.
- İzin: `yok` çıkar; `ikisi` brifteki kanala gider; `sms` / `email` kendi kanalına.
- Not etiketi: `opt_out` çıkar; `supheli_talimat` kendi segmentinde kalır; tanımsız etiket hata.
- Bütçe: aşımda kesme sırası ve segment içi sıra; aşım yokken kimse kesilmez.
- Mesaj: SMS 160 sınırı ve marka öneki, e-posta konusu, teklif metninin aynen geçmesi, emoji sınırı.
- Marka bağımsızlık: testlerde gerçek marka yerine uydurma bir brif kullan ("siz" dili, emoji yok,
  tercih kanalı SMS) ve hattın onu da doğru işlediğini göster.

## Bitti sayılması için

1. Birim testleri geçiyor.
2. `python3 -m kampanya <marka_klasoru>` hatasız çalışıyor ve iki kez çalıştırınca çıktı değişmiyor.
3. `python3 .claude/skills/kampanya-analizi/scripts/denetle.py <marka_klasoru>` çıkış kodu 0.
   Bu betik beklenen listeyi senden bağımsız hesaplar. Uyuşmazlıkta önce README'ye bak: sen yanlışsan
   kodu düzelt; betik yanlışsa betiğe dokunma, kanıtıyla raporla.

Bir denetim hatasını düzeltirken hatanın **sınıfını** düzelt, tek müşteriyi değil. Müşteri id'sine veya
marka adına bakan bir `if`, bir sonraki markada sessizce yanlış çalışır.

## Dönüş biçimi

```
DURUM: tamam | engel var
DEGISEN DOSYALAR: liste
TESTLER: kaç test, sonuç (komut çıktısından)
CALISTIRMA: kişi, maliyet, bütçe (hat çıktısından)
DENETIM: denetle.py son satırı
NOTLAR: verdiğin tasarım kararları, raporlanacak uyuşmazlıklar
```

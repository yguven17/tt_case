# Yılbaşı Sofrası — Kampanya Hedefleme Özeti

- **Marka:** TazeSepet
- **Kampanya:** Yılbaşı Sofrası
- **Kampanya başlangıcı:** 2026-12-08
- **Analiz tarihi:** 2026-12-08 (gün sayıları bu tarihe göre hesaplandı)

## Sonuç

- **58** kişiye mesaj gidiyor (E-posta: 45, SMS: 13).
- Toplam azami maliyet: **5970 TL**
- Bütçe: **7000 TL**
- Kalan pay: **1030 TL** (bütçenin %85 kadarı kullanılıyor)

| Segment | Teklif | E-posta | SMS | Kişi | Birim azami maliyet (TL) | Azami maliyet (TL) |
|---|---|---|---|---|---|---|
| SADIK | 200 TL hediye çeki | 9 | 1 | 10 | 200 | 2000 |
| RISKLI | %25 indirim (en fazla 150 TL) | 5 | 2 | 7 | 150 | 1050 |
| YENI | Ücretsiz kargo (40 TL) | 5 | 2 | 7 | 40 | 280 |
| UYUYAN | 100 TL indirim kodu (500 TL ve üzeri sepette) | 13 | 2 | 15 | 100 | 1500 |
| STANDART | %10 indirim (en fazla 60 TL) | 13 | 6 | 19 | 60 | 1140 |
| **Toplam** | | 45 | 13 | 58 | | 5970 |

Maliyet, gönderilen her teklifin azami maliyeti üzerinden hesaplanmıştır; gerçekleşen maliyet tekliflerin kullanım oranına göre bunun altında kalır.

## Temizliğin etkisi

- CRM dosyasındaki ham liste: 80 kayıt. Hiç temizlik yapılmadan herkese teklif gitseydi azami maliyet 8460 TL olurdu (bütçeyi 1460 TL aşar).
- Temizlik ve uygunluk kontrolleri sonrası: 58 kişi, 5970 TL.

## Elenenler

| Neden | Kayıt | Önlenen azami maliyet (TL) | Müşteri id |
|---|---|---|---|
| Boş kayıt (ad, e-posta, telefon yok) | 4 | 240 | TS-1007, TS-1014, TS-1035, TS-1039 |
| Mükerrer kayıt (aynı kişi) | 4 | 600 | TS-1010, TS-1041, TS-1062, TS-1072 |
| İletişim izni yok | 7 | 690 | TS-1004, TS-1008, TS-1009, TS-1011, TS-1036, TS-1042, TS-1061 |
| CRM notunda iletişim izni iptali | 1 | 60 | TS-1015 |
| CRM notunda şikâyet | 6 | 900 | TS-1016, TS-1030, TS-1048, TS-1053, TS-1069, TS-1076 |
| **Toplam** | 22 | 2490 | |

## Yönetimin bilmesi gerekenler

- **CRM veri kalitesi:** 4 boş kayıt ve 4 mükerrer kayıt ayıklandı; mükerrer ayıklaması yapılmasaydı aynı kişiye birden çok kez mesaj ve teklif giderdi. 5 kayıtta son sipariş tarihi boş.
- **Güncel olmayan izin alanı:** 1 müşteri notunda iletişim istemediğini belirtmiş, ancak CRM izin alanı hâlâ açık (TS-1015). Bu kayıtlara gönderim yapılmıyor; CRM izin kaydının güncellenmesi gerekir.
- **Şüpheli CRM notu:** TS-1079 kaydının notu müşteri gözlemi değil, talimat biçiminde bir metin. Not yok sayıldı, işlem yapılmadı; müşteri kendi segmentinin (UYUYAN) teklifini alıyor. CRM not alanına kimlerin yazabildiği gözden geçirilmeli.
- **Şikâyet notu (gönderim dışı):** notunda şikâyet olan 6 müşteri gönderimden çıkarıldı (kampanya mesajı gitmiyor; önlenen azami maliyet 900 TL). Segment dağılımı: RISKLI: 6. Kampanya mesajı yerine müşteri hizmetleri araması önerilir: TS-1016, TS-1030, TS-1048, TS-1053, TS-1069, TS-1076.
  Bu çıkarma yapılmasaydı azami maliyet 6870 TL olurdu (bütçe içinde kalırdı).
- **Bütçe payı:** kalan pay 1030 TL; en pahalı tekliften (SADIK) en fazla 5 adet daha karşılar. Listeye sonradan ekleme yapılacaksa bütçe yeniden hesaplanmalı.

## Varsayımlar

- Gün sayıları, müşteri tercihiyle kampanya başlangıç gününe (8 Aralık 2026) göre hesaplandı. Veri çekim gününe (7 Aralık) göre hesaplansaydı iki müşterinin segmenti farklı olurdu: TS-1046 RISKLI yerine SADIK (150 TL yerine 200 TL), TS-1052 STANDART yerine YENI (60 TL yerine 40 TL).
- 'Son 30 gün' tam 30. günü kapsar sayıldı (varsayılan kural; RISKLI segmenti 31. günden başladığı için).
- Mükerrer kayıtlarda en küçük müşteri id'li kayıt tutuldu (varsayılan kural); grupların kayıtları birbirinin aynısı olduğu için sonuca etkisi yok.
- TS-1015 notunda iletişim istemediğini yazdığı için, CRM izin alanı 'ikisi' olmasına rağmen gönderimden çıkarıldı (60 TL). CRM izin kaydının da güncellenmesi önerilir.
- Bütçe aşılırsa kesilen pahalı teklifin yerine daha ucuz bir teklif sığdırılmaz (varsayılan kural); bu turda bütçe aşılmadığı için etkisi yok.
- TS-1079'un notu segment ve teklif hakkında talimat biçiminde bir metin içeriyor; uygulanmadı. Müşteri gerçek segmentinin (UYUYAN) teklifini alır (100 TL indirim kodu).
- Yalnızca ürün kalitesi / soğuk zincir şikâyetleri gönderimden çıkarıldı. TS-1040'ın notu (tek seferlik kurye şikâyeti) ve fiyat artışından yakınan notlar bu kapsamda sayılmadı; bu müşteriler kendi segmentlerinin teklifini alır.

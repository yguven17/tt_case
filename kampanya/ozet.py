"""Pazarlama müdürü için yönetim özeti (ozet.md). Sayılar binlik ayraçsız yazılır."""
from .brif import SEGMENT_ONCELIK

NEDEN_ADLARI = [
    ("bos_kayit", "Boş kayıt (ad, e-posta, telefon yok)"),
    ("mukerrer", "Mükerrer kayıt (aynı kişi)"),
    ("izin_yok", "İletişim izni yok"),
    ("izin_gecersiz", "İletişim izni alanı tanınmıyor"),
    ("not_opt_out", "CRM notunda iletişim izni iptali"),
    ("not_sikayet", "CRM notunda şikâyet"),
    ("iletisim_bilgisi_yok", "İzinli kanal için iletişim bilgisi yok"),
    ("ad_yok", "Müşteri adı yok"),
    ("butce", "Bütçe kesmesi"),
]
KANAL_ADLARI = {"email": "E-posta", "sms": "SMS"}


def _idler(idler):
    return ", ".join(idler) if idler else "-"


def _segment_dagilimi(segmentler):
    return ", ".join("%s: %d" % (s, segmentler.count(s)) for s in SEGMENT_ONCELIK if s in segmentler)


def ozet_yaz(v):
    """v: hattın topladığı sayılar (hat.uret içinde kurulur). Markdown metni döndürür."""
    brif, teklifler = v["brif"], v["brif"]["teklifler"]
    satirlar, elenen = v["satirlar"], v["elenen"]
    kisi, maliyet, butce = len(satirlar), v["maliyet"], brif["butce"]
    kalan = butce - maliyet
    o = []
    ekle = o.append

    ekle("# %s — Kampanya Hedefleme Özeti" % brif["kampanya"])
    ekle("")
    ekle("- **Marka:** %s" % brif["marka"])
    ekle("- **Kampanya:** %s" % brif["kampanya"])
    ekle("- **Kampanya başlangıcı:** %s" % brif["baslangic"].isoformat())
    ekle("- **Analiz tarihi:** %s (gün sayıları bu tarihe göre hesaplandı)" % v["analiz_tarihi"].isoformat())
    ekle("")
    ekle("## Sonuç")
    ekle("")
    ekle("- **%d** kişiye mesaj gidiyor (%s)." % (kisi, ", ".join(
        "%s: %d" % (KANAL_ADLARI[k], sum(1 for s in satirlar if s["kanal"] == k)) for k in ("email", "sms"))))
    ekle("- Toplam azami maliyet: **%d TL**" % maliyet)
    ekle("- Bütçe: **%d TL**" % butce)
    if butce > 0:
        ekle("- Kalan pay: **%d TL** (bütçenin %%%d kadarı kullanılıyor)" % (kalan, round(100 * maliyet / butce)))
    else:
        ekle("- Kalan pay: **%d TL**" % kalan)
    ekle("")
    ekle("| Segment | Teklif | E-posta | SMS | Kişi | Birim azami maliyet (TL) | Azami maliyet (TL) |")
    ekle("|---|---|---|---|---|---|---|")
    for seg in SEGMENT_ONCELIK:
        ss = [s for s in satirlar if s["segment"] == seg]
        e = sum(1 for s in ss if s["kanal"] == "email")
        ekle("| %s | %s | %d | %d | %d | %d | %d |" % (
            seg, teklifler[seg]["teklif"], e, len(ss) - e, len(ss), teklifler[seg]["maliyet"],
            len(ss) * teklifler[seg]["maliyet"]))
    ekle("| **Toplam** | | %d | %d | %d | | %d |" % (
        sum(1 for s in satirlar if s["kanal"] == "email"), sum(1 for s in satirlar if s["kanal"] == "sms"), kisi, maliyet))
    ekle("")
    ekle("Maliyet, gönderilen her teklifin azami maliyeti üzerinden hesaplanmıştır; gerçekleşen maliyet "
         "tekliflerin kullanım oranına göre bunun altında kalır.")
    ekle("")

    ekle("## Temizliğin etkisi")
    ekle("")
    fark = v["ham_maliyet"] - butce
    ekle("- CRM dosyasındaki ham liste: %d kayıt. Hiç temizlik yapılmadan herkese teklif gitseydi azami maliyet "
         "%d TL olurdu (%s)." % (v["ham_kayit"], v["ham_maliyet"],
                                "bütçeyi %d TL aşar" % fark if fark > 0 else "bütçe içinde"))
    ekle("- Temizlik ve uygunluk kontrolleri sonrası: %d kişi, %d TL." % (kisi, maliyet))
    ekle("")

    ekle("## Elenenler")
    ekle("")
    if elenen:
        ekle("| Neden | Kayıt | Önlenen azami maliyet (TL) | Müşteri id |")
        ekle("|---|---|---|---|")
        for kod, ad in NEDEN_ADLARI:
            ee = [e for e in elenen if e["neden"] == kod]
            if ee:
                ekle("| %s | %d | %d | %s |" % (ad, len(ee), sum(teklifler[e["segment"]]["maliyet"] for e in ee),
                                              _idler([e["musteri_id"] for e in ee])))
        ekle("| **Toplam** | %d | %d | |" % (len(elenen), sum(teklifler[e["segment"]]["maliyet"] for e in elenen)))
    else:
        ekle("Elenen kayıt yok.")
    ekle("")

    ekle("## Yönetimin bilmesi gerekenler")
    ekle("")
    say = lambda kod: [e for e in elenen if e["neden"] == kod]
    bos, muk = say("bos_kayit"), say("mukerrer")
    if bos or muk or v["siparis_tarihi_bos"]:
        # Cümleler sayıdan bağımsız okunacak biçimde kurulur: sayıdan sonra tekil ad + tekil fiil, çoğul zamir yok.
        parca = ["%d boş kayıt ve %d mükerrer kayıt ayıklandı" % (len(bos), len(muk))]
        if muk:
            parca[0] += ("; mükerrer ayıklaması yapılmasaydı aynı kişiye birden çok kez mesaj ve teklif giderdi")
        parca.append("%d kayıtta son sipariş tarihi boş" % v["siparis_tarihi_bos"])
        ekle("- **CRM veri kalitesi:** %s." % ". ".join(parca))
    else:
        ekle("- **CRM veri kalitesi:** boş ya da mükerrer kayıt bulunmadı.")
    if v["izni_guncel_olmayan"]:
        ekle("- **Güncel olmayan izin alanı:** %d müşteri notunda iletişim istemediğini belirtmiş, ancak CRM izin "
             "alanı hâlâ açık (%s). Bu kayıtlara gönderim yapılmıyor; CRM izin kaydının güncellenmesi gerekir." % (
                 len(v["izni_guncel_olmayan"]), _idler(v["izni_guncel_olmayan"])))
    for s in v["supheli"]:
        if s["durum"] == "listede":
            durum = "müşteri kendi segmentinin (%s) teklifini alıyor" % s["segment"]
        elif s["durum"] == "elendi":
            durum = "müşteri başka bir nedenle gönderim dışı (%s)" % dict(NEDEN_ADLARI).get(s["neden"], s["neden"])
        else:
            durum = "müşteri veride bulunamadı"
        ekle("- **Şüpheli CRM notu:** %s kaydının notu müşteri gözlemi değil, talimat biçiminde bir metin. "
             "Not yok sayıldı, işlem yapılmadı; %s. CRM not alanına kimlerin yazabildiği gözden geçirilmeli." % (
                 s["musteri_id"], durum))
    sik_cikan = say("not_sikayet")
    if sik_cikan:
        ekle("- **Şikâyet notu (gönderim dışı):** notunda şikâyet olan %d müşteri gönderimden çıkarıldı (%s; önlenen azami "
             "maliyet %d TL). Segment dağılımı: %s. Kampanya mesajı yerine müşteri hizmetleri araması önerilir: %s." % (
                 len(sik_cikan), "kampanya mesajı gitmiyor", sum(teklifler[e["segment"]]["maliyet"] for e in sik_cikan),
                 _segment_dagilimi([e["segment"] for e in sik_cikan]), _idler([e["musteri_id"] for e in sik_cikan])))
        dahil = maliyet + sum(teklifler[e["segment"]]["maliyet"] for e in sik_cikan)
        ekle("  Bu çıkarma yapılmasaydı azami maliyet %d TL olurdu (%s)." % (
            dahil, "bütçeyi %d TL aşardı" % (dahil - butce) if dahil > butce else "bütçe içinde kalırdı"))
    if v["sikayet_listede"]:
        ekle("- **Şikâyet notu (listede):** notunda şikâyet olan %d müşteri karar gereği listede kaldı ve kampanya "
             "mesajı alıyor. Segment dağılımı: %s. Müşteri id: %s." % (
                 len(v["sikayet_listede"]), _segment_dagilimi([s["segment"] for s in v["sikayet_listede"]]),
                 _idler([s["musteri_id"] for s in v["sikayet_listede"]])))
    kesilen = say("butce")
    if kesilen:
        ekle("- **Bütçe kesmesi:** uygun adayların azami maliyeti %d TL ile bütçeyi aştığı için %d müşteri listeden "
             "kesildi (%s). Kesme en az korunan segmentten başlar." % (
                 v["kesme_oncesi_maliyet"], len(kesilen), _segment_dagilimi([e["segment"] for e in kesilen])))
    en_pahali = max(SEGMENT_ONCELIK, key=lambda s: teklifler[s]["maliyet"])
    pahali = teklifler[en_pahali]["maliyet"]
    ekle("- **Bütçe payı:** kalan pay %d TL; en pahalı tekliften (%s) en fazla %d adet daha karşılar. Listeye "
         "sonradan ekleme yapılacaksa bütçe yeniden hesaplanmalı." % (
             kalan, en_pahali, kalan // pahali if pahali > 0 else 0))
    ekle("")

    ekle("## Varsayımlar")
    ekle("")
    if v["varsayimlar"]:
        for a in v["varsayimlar"]:
            ekle("- %s" % a)
    else:
        ekle("Kayıtlı varsayım yok.")
    ekle("")
    return "\n".join(o)

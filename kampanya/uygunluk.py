"""Gönderim uygunluğu: izin, not etiketi, kanal ve iletişim bilgisi."""
from .hatalar import HatHatasi
from .temizlik import email_norm, tel_norm

NOT_ETIKETLERI = ("opt_out", "sikayet", "supheli_talimat", "notr")
# Gönderimden çıkarabilen etiketler. supheli_talimat ve notr kimseyi çıkarmaz, kimseye ayrıcalık vermez.
CIKARILABILIR = ("opt_out", "sikayet")
HER_ZAMAN_CIKAN = ("opt_out",)
KANALLAR = ("sms", "email")


def etiketleri_coz(ham):
    """not_etiketleri.json içeriğini {musteri_id: etiket} yapar; tanımsız etiket hatadır.

    Yalnızca sabit etiket alınır; gerekçe gibi serbest metin alanları hatta taşınmaz.
    """
    if not isinstance(ham, dict):
        raise HatHatasi("not_etiketleri.json bir nesne olmalı ({musteri_id: {etiket: ...}})")
    etiketler = {}
    for mid, v in ham.items():
        e = v.get("etiket") if isinstance(v, dict) else v
        if e not in NOT_ETIKETLERI:
            raise HatHatasi("not_etiketleri.json: %s için tanımsız etiket %r (beklenen: %s)" % (mid, e, ", ".join(NOT_ETIKETLERI)))
        etiketler[mid] = e
    return etiketler


def cikarilacaklari_coz(liste):
    if not isinstance(liste, list):
        raise HatHatasi("kararlar.json: cikarilacak_etiketler bir liste olmalı")
    for e in liste:
        if e not in CIKARILABILIR:
            raise HatHatasi("kararlar.json: cikarilacak_etiketler içinde kullanılamayan etiket %r (izin verilen: %s)" % (e, ", ".join(CIKARILABILIR)))
    return [e for e in CIKARILABILIR if e in liste or e in HER_ZAMAN_CIKAN]


def kanal_sec(izin, ikisi_kanal):
    if izin == "ikisi":
        return ikisi_kanal
    return izin if izin in KANALLAR else None


def kisi_etiketi(kayit, etiketler, cikarilacak):
    """Kişinin etiketi. Mükerrer kayıtlardan herhangi biri çıkarılacak bir etiket taşıyorsa kişi o etiketi alır."""
    idler = kayit.get("grup") or [kayit["musteri_id"]]
    grup_etiketleri = {etiketler.get(i, "notr") for i in idler}
    for e in cikarilacak:
        if e in grup_etiketleri:
            return e
    return etiketler.get(kayit["musteri_id"], "notr")


def uygunlari_ayir(kayitlar, etiketler, cikarilacak, ikisi_kanal):
    uygun, elenen = [], []
    for r in kayitlar:
        kanal = kanal_sec(r.get("iletisim_izni"), ikisi_kanal)
        etiket = kisi_etiketi(r, etiketler, cikarilacak)
        if kanal is None:
            neden = "izin_yok" if r.get("iletisim_izni") == "yok" else "izin_gecersiz"
        elif etiket in cikarilacak:
            neden = "not_" + etiket
        elif kanal == "sms" and not tel_norm(r.get("telefon")):
            neden = "iletisim_bilgisi_yok"
        elif kanal == "email" and "@" not in email_norm(r.get("email")):
            neden = "iletisim_bilgisi_yok"
        elif not (r.get("ad_soyad") or "").split():
            neden = "ad_yok"
        else:
            uygun.append(dict(r, kanal=kanal, etiket=etiket))
            continue
        elenen.append({"musteri_id": r["musteri_id"], "neden": neden, "kayit": r})
    return uygun, elenen

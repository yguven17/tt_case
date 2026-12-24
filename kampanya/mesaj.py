"""Şablonla SMS ve e-posta üretimi. Marka, kampanya ve teklif metinleri briften aynen gelir."""
import re

from .hatalar import HatHatasi

SMS_SINIRI = 160
EMOJI = "\U0001F381"  # hediye paketi; yalnızca e-postada ve brif izin veriyorsa kullanılır

# SMS: segmente özel şablon, sığmazsa sırayla daha kısa yedekler denenir.
_SMS = {
    "sen": {
        "YENI": "{marka}: Hoş geldin {ad}! {kampanya} başladı, ilk siparişlerine özel karşılama teklifin: {teklif}.",
        "SADIK": "{marka}: {ad}, hep bizimle olduğun için teşekkürler! {kampanya} için sana özel hediyemiz: {teklif}.",
        "RISKLI": "{marka}: {ad}, seni özledik! {kampanya} başladı, dönüşüne özel teklifin: {teklif}.",
        "UYUYAN": "{marka}: {ad}, uzun zaman oldu! {kampanya} ile geri dön, sana özel teklifin: {teklif}.",
        "STANDART": "{marka}: Merhaba {ad}! {kampanya} başladı. Sana özel teklifin: {teklif}.",
        "_yedek": ["{marka}: {ad}, {kampanya} teklifin: {teklif}.", "{marka}: {ad}, {teklif}."],
    },
    "siz": {
        "YENI": "{marka}: Hoş geldiniz {ad}! {kampanya} başladı, ilk siparişlerinize özel karşılama teklifiniz: {teklif}.",
        "SADIK": "{marka}: {ad}, hep bizimle olduğunuz için teşekkür ederiz. {kampanya} için size özel hediyemiz: {teklif}.",
        "RISKLI": "{marka}: {ad}, sizi özledik. {kampanya} başladı, dönüşünüze özel teklifiniz: {teklif}.",
        "UYUYAN": "{marka}: {ad}, uzun zaman oldu. {kampanya} ile sizi yeniden bekliyoruz, size özel teklifiniz: {teklif}.",
        "STANDART": "{marka}: Merhaba {ad}. {kampanya} başladı. Size özel teklifiniz: {teklif}.",
        "_yedek": ["{marka}: {ad}, {kampanya} teklifiniz: {teklif}.", "{marka}: {ad}, {teklif}."],
    },
}

# E-posta: (konu, gövde). Gövde teklif metninden hemen önce biter; teklif cümlenin sonuna aynen eklenir.
_EPOSTA = {
    "sen": {
        "YENI": ("{ad}, aramıza hoş geldin!",
                 "{marka} ailesine hoş geldin! {kampanya} kampanyamız başladı ve ilk siparişlerin için bir karşılama hediyemiz var:"),
        "SADIK": ("{ad}, iyi ki varsın!",
                  "Uzun zamandır bizimle alışveriş yapıyorsun; bu sadakatin için çok teşekkür ederiz. {kampanya} kampanyamızda sana özel teşekkür hediyemiz:"),
        "RISKLI": ("{ad}, seni özledik",
                   "Bir süredir sipariş vermediğini fark ettik ve seni özledik. {kampanya} kampanyamız başladı; dönüşüne özel teklifimiz:"),
        "UYUYAN": ("{ad}, yeniden görüşelim mi?",
                   "Uzun zamandır görüşemiyoruz. {kampanya} kampanyamız başladı ve seni yeniden aramızda görmek isteriz. Geri dönüşüne özel teklifimiz:"),
        "STANDART": ("{ad}, {kampanya} başladı",
                     "{kampanya} kampanyamız başladı. Bu kampanyada sana özel teklifimiz:"),
        "_selam": "Merhaba {ad},",
        "_kategori": "{kategori} reyonundaki ürünlere de göz atmayı unutma.",
        "_kapanis": "Sevgiler,",
    },
    "siz": {
        "YENI": ("{ad}, aramıza hoş geldiniz",
                 "{marka} ailesine hoş geldiniz. {kampanya} kampanyamız başladı ve ilk siparişleriniz için bir karşılama hediyemiz var:"),
        "SADIK": ("{ad}, sadakatiniz için teşekkür ederiz",
                  "Uzun zamandır bizimle alışveriş yapıyorsunuz; sadakatiniz için çok teşekkür ederiz. {kampanya} kampanyamızda size özel teşekkür hediyemiz:"),
        "RISKLI": ("{ad}, sizi özledik",
                   "Bir süredir sipariş vermediğinizi fark ettik ve sizi özledik. {kampanya} kampanyamız başladı; dönüşünüze özel teklifimiz:"),
        "UYUYAN": ("{ad}, sizi yeniden aramızda görmek isteriz",
                   "Uzun zamandır görüşemiyoruz. {kampanya} kampanyamız başladı ve sizi yeniden aramızda görmek isteriz. Geri dönüşünüze özel teklifimiz:"),
        "STANDART": ("{ad}, {kampanya} başladı",
                     "{kampanya} kampanyamız başladı. Bu kampanyada size özel teklifimiz:"),
        "_selam": "Merhaba {ad},",
        "_kategori": "{kategori} reyonundaki ürünlere de göz atmayı unutmayın.",
        "_kapanis": "Saygılarımızla,",
    },
}

_GUVENLI_KATEGORI = re.compile(r"[^\W\d_]+(?:[ \-&][^\W\d_]+)*")


def _doldur(sablon, degerler):
    return re.sub(r"\{(\w+)\}", lambda m: degerler[m.group(1)], sablon)


def ilk_ad(ad_soyad):
    parcalar = (ad_soyad or "").split()
    return parcalar[0] if parcalar else ""


def _kategori(deger):
    """Kategori yalnızca harf ve ayraçlardan oluşan kısa bir etiketse kullanılır; değilse satır atlanır."""
    k = (deger or "").strip()
    return k if k and len(k) <= 30 and _GUVENLI_KATEGORI.fullmatch(k) else ""


def mesaj_uret(kayit, brif):
    """(konu, mesaj) döndürür. SMS'te konu boştur."""
    segment, kanal, hitap = kayit["segment"], kayit["kanal"], brif["hitap"]
    degerler = {
        "marka": brif["marka"],
        "kampanya": brif["kampanya"],
        "ad": ilk_ad(kayit.get("ad_soyad")),
        "teklif": brif["teklifler"][segment]["teklif"],
    }
    if kanal == "sms":
        for sablon in [_SMS[hitap][segment]] + _SMS[hitap]["_yedek"]:
            mesaj = _doldur(sablon, degerler)
            if len(mesaj) <= SMS_SINIRI:
                return "", mesaj
        raise HatHatasi("%s: SMS en kısa şablonla bile %d karakteri aşıyor (%d karakter)" % (
            kayit["musteri_id"], SMS_SINIRI, len(mesaj)))
    if kanal == "email":
        s = _EPOSTA[hitap]
        konu_sablonu, govde = s[segment]
        emoji = " " + EMOJI if brif["emoji_siniri"] >= 1 else ""
        paragraflar = [_doldur(s["_selam"], degerler), _doldur(govde, degerler) + " " + degerler["teklif"] + "." + emoji]
        kategori = _kategori(kayit.get("favori_kategori"))
        if kategori:
            paragraflar.append(_doldur(s["_kategori"], dict(degerler, kategori=kategori)))
        paragraflar.append(s["_kapanis"] + "\n" + degerler["marka"])
        return _doldur(konu_sablonu, degerler), "\n\n".join(paragraflar)
    raise HatHatasi("%s: tanınmayan kanal %r" % (kayit["musteri_id"], kanal))


def mesajlari_uret(kayitlar, brif):
    satirlar = []
    for r in kayitlar:
        konu, mesaj = mesaj_uret(r, brif)
        satirlar.append({
            "musteri_id": r["musteri_id"], "segment": r["segment"], "kanal": r["kanal"],
            "teklif": brif["teklifler"][r["segment"]]["teklif"], "konu": konu, "mesaj": mesaj,
        })
    return satirlar

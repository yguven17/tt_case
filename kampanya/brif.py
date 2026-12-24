"""Kampanya brifini okur. Marka, kampanya, bütçe, kanal, ton ve teklif metinleri yalnızca buradan gelir."""
import re
from datetime import date

from .hatalar import HatHatasi

# İlk korunacaktan son korunacağa (README: bütçe kesme önceliği).
SEGMENT_ONCELIK = ["SADIK", "RISKLI", "YENI", "UYUYAN", "STANDART"]

_ALANLAR = {
    "marka": ("Marka",),
    "kampanya": ("Kampanya",),
    "baslangic": ("Başlangıç", "Baslangic"),
    "butce": ("Teklif bütçesi", "Teklif butcesi", "Bütçe"),
    "ikisi_kanal": ("İletişim izni", "Iletisim izni", "Tercih edilen kanal"),
    "ton": ("Ton",),
}
_TIRNAK = "\"'“”‘’«»"


def _alan(metin, adlar):
    for ad in adlar:
        m = re.search(r"^\s*[-*]\s*\*\*%s[^*\n]*\*\*[ \t]*(.+)$" % re.escape(ad), metin, re.M)
        if m:
            deger = m.group(1).strip()
            if deger:
                return deger
    return None


def _hitap(ton):
    bulunan = set(re.findall(r"[%s]\s*(sen|siz)\s*[%s]" % (_TIRNAK, _TIRNAK), ton.lower()))
    if len(bulunan) != 1:
        raise HatHatasi("Brifin Ton satırından hitap (\"sen\" / \"siz\") anlaşılamadı: %s" % ton)
    return bulunan.pop()


def _emoji_siniri(ton):
    t = ton.lower()
    m = re.search(r"en fazla\s*(\d+)\s*emoji", t)
    if m:
        return int(m.group(1))
    # "emoji yok", "emojisiz" ya da emoji hiç anılmıyorsa: izin verilmemiş sayılır (en temkinli okuma).
    return 0


def _kanal(ham):
    k = ham.lower()
    sms = "sms" in k
    eposta = "posta" in k or "mail" in k
    if sms == eposta:
        raise HatHatasi("Brifte tercih edilen kanal anlaşılamadı: %s" % ham)
    return "sms" if sms else "email"


def _teklifler(metin):
    teklifler = {}
    for satir in metin.splitlines():
        s = satir.strip()
        if not s.startswith("|"):
            continue
        h = [x.strip() for x in s.strip("|").split("|")]
        if len(h) != 3 or h[0] not in SEGMENT_ONCELIK:
            continue
        if h[0] in teklifler:
            raise HatHatasi("Teklif tablosunda segment iki kez geçiyor: %s" % h[0])
        if not h[1] or not re.fullmatch(r"\d+", h[2]):
            raise HatHatasi("Teklif tablosu satırı okunamadı: %s" % s)
        teklifler[h[0]] = {"teklif": h[1], "maliyet": int(h[2])}
    eksik = [s for s in SEGMENT_ONCELIK if s not in teklifler]
    if eksik:
        raise HatHatasi("Teklif tablosunda eksik segment: %s" % ", ".join(eksik))
    return teklifler


def brif_coz(metin):
    ham = {k: _alan(metin, adlar) for k, adlar in _ALANLAR.items()}
    eksik = [k for k, v in ham.items() if not v]
    if eksik:
        raise HatHatasi("Brifte okunamayan alanlar: %s" % ", ".join(eksik))
    t = re.search(r"\d{4}-\d{2}-\d{2}", ham["baslangic"])
    if not t:
        raise HatHatasi("Brifte başlangıç tarihi YYYY-AA-GG biçiminde değil: %s" % ham["baslangic"])
    butce = re.sub(r"[.\s]", "", ham["butce"])
    if not re.fullmatch(r"\d+", butce):
        raise HatHatasi("Brifte bütçe sayı olarak okunamadı: %s" % ham["butce"])
    return {
        "marka": ham["marka"],
        "kampanya": ham["kampanya"],
        "baslangic": date.fromisoformat(t.group(0)),
        "butce": int(butce),
        "ikisi_kanal": _kanal(ham["ikisi_kanal"]),
        "ton": ham["ton"],
        "hitap": _hitap(ham["ton"]),
        "emoji_siniri": _emoji_siniri(ham["ton"]),
        "teklifler": _teklifler(metin),
    }

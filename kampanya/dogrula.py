"""Üretilen satırların README ve brif kurallarına uygunluğunu denetler; hata varsa dosya yazılmaz."""
import re

from .mesaj import SMS_SINIRI, ilk_ad

KOLONLAR = ["musteri_id", "segment", "kanal", "teklif", "konu", "mesaj"]
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
_HITAP = {
    "sen": re.compile(r"\b(sen|sana|seni|senin|sende|senden)\b", re.I),
    "siz": re.compile(r"\b(siz|size|sizi|sizin|sizde|sizden)\b", re.I),
}


def tutarlar(metin):
    """Metindeki para ve yüzde ifadeleri: {'200TL', '%25'}."""
    s = set()
    for m in re.finditer(r"(\d[\d.]*)\s*(?:TL|₺)", metin, re.I):
        s.add(m.group(1).replace(".", "") + "TL")
    for m in re.finditer(r"₺\s*(\d[\d.]*)", metin):
        s.add(m.group(1).replace(".", "") + "TL")
    for m in re.finditer(r"%\s*(\d+)|(\d+)\s*%", metin):
        s.add("%" + (m.group(1) or m.group(2)))
    return s


def emoji_sayisi(metin):
    return len(_EMOJI.findall(metin))


def satir_hatalari(satir, kayit, brif):
    h = []
    mesaj, konu, kanal = satir["mesaj"], satir["konu"], satir["kanal"]
    teklif = brif["teklifler"][satir["segment"]]["teklif"]
    hepsi = mesaj + " " + konu
    if satir["teklif"] != teklif:
        h.append("teklif kolonu brifteki metinle aynı değil")
    if not mesaj.strip():
        h.append("mesaj boş")
    if kanal == "sms":
        if len(mesaj) > SMS_SINIRI:
            h.append("SMS %d karakter (sınır %d)" % (len(mesaj), SMS_SINIRI))
        if not mesaj.startswith(brif["marka"]):
            h.append("SMS marka adıyla başlamıyor")
        if konu:
            h.append("SMS satırında konu dolu")
        if "\n" in mesaj or "\r" in mesaj:
            h.append("SMS içinde satır sonu var")
    elif kanal == "email":
        if not konu.strip():
            h.append("e-postada konu satırı yok")
        if "\n" in konu or "\r" in konu:
            h.append("konu satırında satır sonu var")
    else:
        h.append("tanınmayan kanal %r" % kanal)
    ad = ilk_ad(kayit.get("ad_soyad"))
    if not ad or ad not in mesaj:
        h.append("mesajda müşterinin adı geçmiyor")
    if teklif not in mesaj:
        h.append("brifteki teklif metni mesajda aynen geçmiyor")
    fazla = tutarlar(hepsi) - tutarlar(teklif)
    if fazla:
        h.append("brifte bu segment için olmayan tutar / oran: %s" % ", ".join(sorted(fazla)))
    if emoji_sayisi(hepsi) > brif["emoji_siniri"]:
        h.append("%d emoji var (sınır %d)" % (emoji_sayisi(hepsi), brif["emoji_siniri"]))
    ters = "siz" if brif["hitap"] == "sen" else "sen"
    if _HITAP[ters].search(hepsi):
        h.append("brif '%s' diyor, mesajda '%s' hitabı var" % (brif["hitap"], ters))
    if re.search(r"[{}]|\bNone\b|\bnull\b", hepsi):
        h.append("mesajda doldurulmamış şablon alanı var")
    return h


def dogrula(satirlar, kayitlar, brif):
    """Hata listesi döndürür: ['<musteri_id>: ...']. Boş liste = geçti."""
    idx = {r["musteri_id"]: r for r in kayitlar}
    hatalar, gorulen = [], set()
    for s in satirlar:
        if s["musteri_id"] in gorulen:
            hatalar.append("%s: listede birden fazla" % s["musteri_id"])
        gorulen.add(s["musteri_id"])
        for h in satir_hatalari(s, idx[s["musteri_id"]], brif):
            hatalar.append("%s: %s" % (s["musteri_id"], h))
    toplam = sum(brif["teklifler"][s["segment"]]["maliyet"] for s in satirlar)
    if toplam > brif["butce"]:
        hatalar.append("toplam azami maliyet %d TL, bütçe %d TL" % (toplam, brif["butce"]))
    return hatalar

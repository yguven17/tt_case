"""Analyzer betiklerinin ortak yardımcıları: brif okuma, normalizasyon, segment kuralı.

Bu dosya developer'ın yazdığı kampanya hattından bilerek bağımsızdır; aynı kuralların
ikinci bir uygulaması olduğu için hattaki hataları yakalayabilir.
"""
import json
import re
from datetime import date, timedelta
from pathlib import Path

SEGMENT_ONCELIK = ["SADIK", "RISKLI", "YENI", "UYUYAN", "STANDART"]  # ilk korunacaktan son korunacağa
IZINLER = {"sms", "email", "ikisi", "yok"}
NOT_ETIKETLERI = {"opt_out", "sikayet", "supheli_talimat", "notr"}


class BrifHatasi(Exception):
    pass


def _alan(metin, anahtar_regex):
    m = re.search(r"^\s*-\s*\*\*(%s)[^*]*\*\*\s*(.+)$" % anahtar_regex, metin, re.M | re.I)
    return m.group(2).strip() if m else None


def brif_oku(klasor):
    yol = Path(klasor) / "data" / "kampanya_brifi.md"
    if not yol.exists():
        raise BrifHatasi("Brif bulunamadı: %s" % yol)
    metin = yol.read_text(encoding="utf-8")
    ham = {
        "marka": _alan(metin, "Marka"),
        "kampanya": _alan(metin, "Kampanya"),
        "baslangic": _alan(metin, "Başlangıç"),
        "butce": _alan(metin, "Teklif bütçesi"),
        "ikisi_kanal": _alan(metin, "İletişim izni"),
        "ton": _alan(metin, "Ton"),
    }
    eksik = [k for k, v in ham.items() if not v]
    if eksik:
        raise BrifHatasi("Brifte okunamayan alanlar: %s" % ", ".join(eksik))
    t = re.search(r"\d{4}-\d{2}-\d{2}", ham["baslangic"])
    if not t:
        raise BrifHatasi("Başlangıç tarihi ISO biçiminde değil: %s" % ham["baslangic"])
    kanal_ham = ham["ikisi_kanal"].lower()
    if "sms" in kanal_ham:
        kanal = "sms"
    elif "posta" in kanal_ham or "mail" in kanal_ham:
        kanal = "email"
    else:
        raise BrifHatasi("Tercih edilen kanal anlaşılamadı: %s" % ham["ikisi_kanal"])
    teklifler = {}
    for satir in metin.splitlines():
        h = [x.strip() for x in satir.strip().strip("|").split("|")]
        if len(h) == 3 and h[0] in SEGMENT_ONCELIK:
            teklifler[h[0]] = {"teklif": h[1], "maliyet": int(re.sub(r"\D", "", h[2]))}
    eksik = [s for s in SEGMENT_ONCELIK if s not in teklifler]
    if eksik:
        raise BrifHatasi("Teklif tablosunda eksik segment: %s" % ", ".join(eksik))
    baslangic = date.fromisoformat(t.group(0))
    return {
        "marka": ham["marka"],
        "kampanya": ham["kampanya"],
        "baslangic": baslangic,
        "veri_cekim": baslangic - timedelta(days=1),
        "butce": int(re.sub(r"\D", "", ham["butce"])),
        "ikisi_kanal": kanal,
        "ton": ham["ton"],
        "teklifler": teklifler,
    }


def musteriler_oku(klasor):
    return json.loads((Path(klasor) / "data" / "musteriler.json").read_text(encoding="utf-8"))


def email_norm(v):
    return (v or "").strip().lower()


def tel_norm(v):
    return re.sub(r"\D", "", v or "")[-10:]


def bos_kayit(r):
    return not (r.get("ad_soyad") or "").strip() and not email_norm(r.get("email")) and not tel_norm(r.get("telefon"))


def kisi_anahtarlari(r):
    """Aynı kişiyi yakalamak için kullanılan anahtarlar (e-posta ve telefon)."""
    a = []
    if email_norm(r.get("email")):
        a.append("e:" + email_norm(r["email"]))
    if tel_norm(r.get("telefon")):
        a.append("t:" + tel_norm(r["telefon"]))
    return a


def mukerrer_gruplari(kayitlar):
    """E-posta veya telefonu ortak olan kayıtları gruplar; yalnızca 2+ üyeli grupları döndürür."""
    ebeveyn = {}

    def bul(x):
        while ebeveyn.setdefault(x, x) != x:
            ebeveyn[x] = ebeveyn[ebeveyn[x]]
            x = ebeveyn[x]
        return x

    for r in kayitlar:
        if bos_kayit(r):
            continue
        dugum = "id:" + r["musteri_id"]
        for a in kisi_anahtarlari(r):
            ebeveyn[bul(dugum)] = bul(a)
    gruplar = {}
    for r in kayitlar:
        if bos_kayit(r):
            continue
        gruplar.setdefault(bul("id:" + r["musteri_id"]), []).append(r["musteri_id"])
    return [sorted(g) for g in gruplar.values() if len(g) > 1]


def _gun(ad, v):
    return (ad - date.fromisoformat(v)).days if v else None


def segment(r, analiz_tarihi, sinir_dahil=True):
    """README kural tablosu; ilk tutan kural geçerli. Null tarih, tarihe bağlı koşulu tutmaz."""
    n = r.get("siparis_sayisi") or 0
    dk = _gun(analiz_tarihi, r.get("kayit_tarihi"))
    ds = _gun(analiz_tarihi, r.get("son_siparis_tarihi"))
    son30 = (lambda g: g is not None and (g <= 30 if sinir_dahil else g < 30))
    if son30(dk) and n <= 1:
        return "YENI"
    if n >= 10 and son30(ds):
        return "SADIK"
    if n >= 5 and ds is not None and not son30(ds) and ds <= 90:
        return "RISKLI"
    if ds is not None and ds > 90:
        return "UYUYAN"
    return "STANDART"


def kanal_sec(izin, ikisi_kanal):
    if izin == "ikisi":
        return ikisi_kanal
    return izin if izin in ("sms", "email") else None


def json_yaz(yol, veri):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")

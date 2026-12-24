"""Kayıt temizliği: alan süzme, boş kayıt, mükerrer kayıt."""
import re

from .hatalar import HatHatasi

# Hattın gördüğü alanlar. Serbest metin not alanı bilerek yok: yükleme anında atılır,
# böylece hiçbir adım onu okuyamaz.
ALANLAR = (
    "musteri_id", "ad_soyad", "email", "telefon", "sehir", "kayit_tarihi", "son_siparis_tarihi",
    "siparis_sayisi", "toplam_harcama", "favori_kategori", "iletisim_izni",
)
MUKERRER_SECENEKLERI = ("en_kucuk_id", "en_buyuk_id")


def alanlari_suz(ham_kayitlar):
    kayitlar = []
    for i, r in enumerate(ham_kayitlar):
        if not isinstance(r, dict) or not str(r.get("musteri_id") or "").strip():
            raise HatHatasi("Müşteri verisinde %d. kayıtta musteri_id yok" % (i + 1))
        kayitlar.append({a: r.get(a) for a in ALANLAR})
    return kayitlar


def email_norm(v):
    return (v or "").strip().lower()


def tel_norm(v):
    return re.sub(r"\D", "", v or "")[-10:]


def bos_kayit(r):
    return not (r.get("ad_soyad") or "").strip() and not email_norm(r.get("email")) and not tel_norm(r.get("telefon"))


def bos_kayitlari_ayir(kayitlar):
    kalan, elenen = [], []
    for r in kayitlar:
        (elenen if bos_kayit(r) else kalan).append(r)
    return kalan, [{"musteri_id": r["musteri_id"], "neden": "bos_kayit", "kayit": r} for r in elenen]


def mukerrerleri_ayir(kayitlar, tutulan="en_kucuk_id"):
    """E-postası veya telefonu (ya da müşteri id'si) aynı olan kayıtları tek kişiye indirir.

    Tutulan kayda 'grup' alanı eklenir: aynı kişiye ait bütün müşteri id'leri.
    """
    if tutulan not in MUKERRER_SECENEKLERI:
        raise HatHatasi("mukerrer_tutulan tanınmıyor: %r (beklenen: %s)" % (tutulan, ", ".join(MUKERRER_SECENEKLERI)))
    ebeveyn = list(range(len(kayitlar)))

    def bul(x):
        while ebeveyn[x] != x:
            ebeveyn[x] = ebeveyn[ebeveyn[x]]
            x = ebeveyn[x]
        return x

    ilk = {}
    for i, r in enumerate(kayitlar):
        anahtarlar = ["id:" + r["musteri_id"]]
        if email_norm(r.get("email")):
            anahtarlar.append("e:" + email_norm(r["email"]))
        if tel_norm(r.get("telefon")):
            anahtarlar.append("t:" + tel_norm(r["telefon"]))
        for a in anahtarlar:
            if a in ilk:
                ebeveyn[bul(i)] = bul(ilk[a])
            else:
                ilk[a] = i
    gruplar = {}
    for i in range(len(kayitlar)):
        gruplar.setdefault(bul(i), []).append(i)
    tutulanlar, elenen = {}, []
    for uyeler in gruplar.values():
        sirali = sorted(uyeler, key=lambda i: (kayitlar[i]["musteri_id"], i))
        sec = sirali[0] if tutulan == "en_kucuk_id" else sirali[-1]
        idler = sorted({kayitlar[i]["musteri_id"] for i in uyeler})
        tutulanlar[sec] = dict(kayitlar[sec], grup=idler)
        for i in sirali:
            if i != sec:
                elenen.append({"musteri_id": kayitlar[i]["musteri_id"], "neden": "mukerrer", "kayit": kayitlar[i],
                               "tutulan": kayitlar[sec]["musteri_id"], "sira": i})
    elenen.sort(key=lambda e: e.pop("sira"))
    return [tutulanlar[i] for i in sorted(tutulanlar)], elenen

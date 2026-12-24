"""README segment kuralları. Kurallar yukarıdan aşağı uygulanır; ilk tutan geçerlidir."""
from datetime import date

from .hatalar import HatHatasi


def gun_farki(analiz_tarihi, deger):
    """Analiz tarihinden geriye gün sayısı; tarih boşsa None (o tarihe bağlı koşul tutmaz)."""
    if deger is None or not str(deger).strip():
        return None
    try:
        return (analiz_tarihi - date.fromisoformat(str(deger).strip())).days
    except ValueError:
        raise HatHatasi("Tarih YYYY-AA-GG biçiminde değil: %r" % deger)


def segment_bul(kayit, analiz_tarihi, sinir_gunu_dahil=True):
    n = kayit.get("siparis_sayisi") or 0
    kayit_gun = gun_farki(analiz_tarihi, kayit.get("kayit_tarihi"))
    siparis_gun = gun_farki(analiz_tarihi, kayit.get("son_siparis_tarihi"))

    def son_30_gun(g):
        if g is None:
            return False
        return g <= 30 if sinir_gunu_dahil else g < 30

    if son_30_gun(kayit_gun) and n <= 1:
        return "YENI"
    if n >= 10 and son_30_gun(siparis_gun):
        return "SADIK"
    if n >= 5 and siparis_gun is not None and 31 <= siparis_gun <= 90:
        return "RISKLI"
    if siparis_gun is not None and siparis_gun > 90:
        return "UYUYAN"
    return "STANDART"


def segmentle(kayitlar, analiz_tarihi, sinir_gunu_dahil=True):
    return [dict(r, segment=segment_bul(r, analiz_tarihi, sinir_gunu_dahil)) for r in kayitlar]

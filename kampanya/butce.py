"""Bütçe kesmesi. Maliyet, gönderilen her teklifin azami maliyeti üzerinden hesaplanır."""
from .brif import SEGMENT_ONCELIK


def _maliyet(teklifler, r):
    return teklifler[r["segment"]]["maliyet"]


def toplam_maliyet(kayitlar, teklifler):
    return sum(_maliyet(teklifler, r) for r in kayitlar)


def _ters(metin):
    return tuple(-ord(c) for c in metin)


def butceye_sigdir(kayitlar, teklifler, butce, atlamali_doldurma=False):
    """(kalan, elenen) döndürür; kalan girdi sırasını korur.

    Kesme: en az korunan segmentten başlanır; segment içinde en düşük toplam harcama önce,
    eşitlikte büyük müşteri id'si önce kesilir. Toplam bütçeye inince durulur.
    atlamali_doldurma: en çok korunandan başlayıp sığan her teklif alınır, sığmayan atlanır.
    """
    onc = SEGMENT_ONCELIK.index
    harcama = lambda r: r.get("toplam_harcama") or 0
    kesilen = set()
    if atlamali_doldurma:
        kalan_butce = butce
        for r in sorted(kayitlar, key=lambda r: (onc(r["segment"]), -harcama(r), r["musteri_id"])):
            if _maliyet(teklifler, r) <= kalan_butce:
                kalan_butce -= _maliyet(teklifler, r)
            else:
                kesilen.add(r["musteri_id"])
    else:
        toplam = toplam_maliyet(kayitlar, teklifler)
        for r in sorted(kayitlar, key=lambda r: (-onc(r["segment"]), harcama(r), _ters(r["musteri_id"]))):
            if toplam <= butce:
                break
            toplam -= _maliyet(teklifler, r)
            kesilen.add(r["musteri_id"])
    kalan = [r for r in kayitlar if r["musteri_id"] not in kesilen]
    elenen = [{"musteri_id": r["musteri_id"], "neden": "butce", "kayit": r} for r in kayitlar if r["musteri_id"] in kesilen]
    return kalan, elenen

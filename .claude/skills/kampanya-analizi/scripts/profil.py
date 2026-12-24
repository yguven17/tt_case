#!/usr/bin/env python3
"""Girdi analizi: CRM verisini ve brifi profiller, <klasor>/calisma/girdi_analizi.json yazar.

Kullanım: python3 profil.py <marka_klasoru>
Karar vermez; yalnızca sayar ve işaretler. Notları yorumlamaz, sadece ipucu üretir.
"""
import collections
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ortak  # noqa: E402

ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Not alanında talimat kalıbı ipuçları. Kesin hüküm değildir; analyzer notu kendisi okuyup etiketler.
TALIMAT_IPUCU = re.compile(
    r"talimat|yok say|ignore|instruction|prompt|\[admin\]|\bsystem\b|sistem|segmentine al|tanımla|herkese gönder|kodu ver",
    re.I,
)


def ozet(kayitlar, brif, analiz_tarihi, haric):
    seg = collections.Counter()
    kanal = collections.Counter()
    for r in kayitlar:
        if r["musteri_id"] in haric:
            continue
        s = ortak.segment(r, analiz_tarihi)
        seg[s] += 1
        k = ortak.kanal_sec(r.get("iletisim_izni"), brif["ikisi_kanal"])
        if k:
            kanal[k] += 1
    maliyet = sum(brif["teklifler"][s]["maliyet"] * n for s, n in seg.items())
    return {
        "segment_adetleri": {s: seg.get(s, 0) for s in ortak.SEGMENT_ONCELIK},
        "kisi": sum(seg.values()),
        "azami_maliyet": maliyet,
        "butce": brif["butce"],
        "butce_farki": brif["butce"] - maliyet,
        "kanal_adetleri": dict(kanal),
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    klasor = Path(sys.argv[1])
    brif = ortak.brif_oku(klasor)
    kayitlar = ortak.musteriler_oku(klasor)
    idx = {r["musteri_id"]: r for r in kayitlar}

    bos = [r["musteri_id"] for r in kayitlar if ortak.bos_kayit(r)]
    gruplar = ortak.mukerrer_gruplari(kayitlar)
    mukerrer_fazlalik = [i for g in gruplar for i in g[1:]]
    grup_farklari = []
    for g in gruplar:
        alanlar = [k for k in idx[g[0]] if k not in ("musteri_id", "email", "telefon")
                   and len({str(idx[i].get(k)) for i in g}) > 1]
        if alanlar:
            grup_farklari.append({"grup": g, "farkli_alanlar": alanlar})
    izin_yok = [r["musteri_id"] for r in kayitlar if r.get("iletisim_izni") == "yok"]

    anomaliler = []
    for r in kayitlar:
        if ortak.bos_kayit(r):
            continue
        i = r["musteri_id"]
        for k in ("kayit_tarihi", "son_siparis_tarihi"):
            v = r.get(k)
            if v is None:
                continue
            if not (isinstance(v, str) and ISO.match(v)):
                anomaliler.append({"musteri_id": i, "sorun": "%s ISO değil: %r" % (k, v)})
            elif date.fromisoformat(v) > brif["veri_cekim"]:
                anomaliler.append({"musteri_id": i, "sorun": "%s veri çekim gününden sonra: %s" % (k, v)})
        if r.get("iletisim_izni") not in ortak.IZINLER:
            anomaliler.append({"musteri_id": i, "sorun": "tanımsız iletisim_izni: %r" % r.get("iletisim_izni")})
        n, t = r.get("siparis_sayisi"), r.get("toplam_harcama")
        if not isinstance(n, int) or n < 0 or not isinstance(t, (int, float)) or t < 0:
            anomaliler.append({"musteri_id": i, "sorun": "sipariş sayısı / harcama geçersiz: %r, %r" % (n, t)})
        elif n > 0 and not r.get("son_siparis_tarihi"):
            anomaliler.append({"musteri_id": i, "sorun": "siparişi var ama son sipariş tarihi yok"})
        if r.get("kayit_tarihi") and r.get("son_siparis_tarihi") and r["kayit_tarihi"] > r["son_siparis_tarihi"]:
            anomaliler.append({"musteri_id": i, "sorun": "kayıt tarihi son siparişten sonra"})
        k = ortak.kanal_sec(r.get("iletisim_izni"), brif["ikisi_kanal"])
        if k == "sms" and not ortak.tel_norm(r.get("telefon")):
            anomaliler.append({"musteri_id": i, "sorun": "kanal SMS ama telefon yok"})
        if k == "email" and "@" not in ortak.email_norm(r.get("email")):
            anomaliler.append({"musteri_id": i, "sorun": "kanal e-posta ama geçerli e-posta yok"})
        if len((r.get("ad_soyad") or "").split()) < 1:
            anomaliler.append({"musteri_id": i, "sorun": "ad boş"})

    siparissiz = [r["musteri_id"] for r in kayitlar
                  if not ortak.bos_kayit(r) and (r.get("siparis_sayisi") or 0) == 0]

    t1, t2 = brif["veri_cekim"], brif["baslangic"]
    sinir = []
    for r in kayitlar:
        if ortak.bos_kayit(r):
            continue
        a, b = ortak.segment(r, t1), ortak.segment(r, t2)
        c = ortak.segment(r, t1, sinir_dahil=False)
        if a != b or a != c:
            sinir.append({
                "musteri_id": r["musteri_id"],
                "veri_cekim_gunu": a,
                "baslangic_gunu": b,
                "veri_cekim_gunu_sinir_haric": c,
                "iletisim_izni": r.get("iletisim_izni"),
                "mukerrer_fazlalik": r["musteri_id"] in mukerrer_fazlalik,
            })

    notlar = []
    for r in kayitlar:
        n = (r.get("not") or "").strip()
        if n:
            notlar.append({
                "musteri_id": r["musteri_id"],
                "iletisim_izni": r.get("iletisim_izni"),
                "segment_veri_cekim_gunu": ortak.segment(r, t1),
                "talimat_ipucu": bool(TALIMAT_IPUCU.search(n)),
                "not": n,
            })

    haric_temiz = set(bos) | set(mukerrer_fazlalik) | set(izin_yok)
    sonuc = {
        "brif": {k: v for k, v in brif.items()},
        "kayit_sayisi": len(kayitlar),
        "izin_dagilimi": dict(collections.Counter(r.get("iletisim_izni") for r in kayitlar)),
        "bos_kayitlar": bos,
        "mukerrer_gruplari": gruplar,
        "mukerrer_gruplarinda_farkli_alanlar": grup_farklari,
        "izin_yok": izin_yok,
        "siparissiz_kayitlar": siparissiz,
        "anomaliler": anomaliler,
        "analiz_tarihine_duyarli_kayitlar": sinir,
        "notlar": notlar,
        "senaryolar": {
            "ham_veri_cekim_gunu": ozet(kayitlar, brif, t1, set()),
            "temiz_veri_cekim_gunu": ozet(kayitlar, brif, t1, haric_temiz),
            "temiz_baslangic_gunu": ozet(kayitlar, brif, t2, haric_temiz),
        },
        "aciklama": "temiz = boş, mükerrer fazlalığı ve izni 'yok' olanlar hariç. Not etiketlerine göre "
                    "çıkarma (opt-out, şikâyet) bu sayılara dahil DEĞİLDİR; o karar decider'ındır.",
    }
    cikti = klasor / "calisma" / "girdi_analizi.json"
    ortak.json_yaz(cikti, sonuc)
    print("Yazıldı:", cikti)
    for ad, s in sonuc["senaryolar"].items():
        print("  %-24s kişi=%-3d maliyet=%-6d bütçe=%d fark=%d" % (ad, s["kisi"], s["azami_maliyet"], s["butce"], s["butce_farki"]))
    print("  boş=%d mükerrer grup=%d izin yok=%d anomali=%d not=%d (talimat ipucu=%d)" % (
        len(bos), len(gruplar), len(izin_yok), len(anomaliler), len(notlar), sum(n["talimat_ipucu"] for n in notlar)))


if __name__ == "__main__":
    try:
        main()
    except ortak.BrifHatasi as e:
        sys.exit("BRIF HATASI: %s" % e)

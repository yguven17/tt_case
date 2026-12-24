"""Hattın uçtan uca akışı: brifi oku → temizle → segmentle → uygunluk → bütçe → mesaj → doğrula → yaz."""
import csv
import io
import json
from datetime import date
from pathlib import Path

from . import brif as brif_mod
from .butce import butceye_sigdir, toplam_maliyet
from .dogrula import KOLONLAR, dogrula
from .hatalar import HatHatasi
from .mesaj import mesajlari_uret
from .ozet import NEDEN_ADLARI, ozet_yaz
from .segment import segment_bul, segmentle
from .temizlik import alanlari_suz, bos_kayitlari_ayir, mukerrerleri_ayir
from .uygunluk import cikarilacaklari_coz, etiketleri_coz, uygunlari_ayir

KARAR_ALANLARI = ("analiz_tarihi", "sinir_gunu_dahil", "mukerrer_tutulan", "cikarilacak_etiketler", "atlamali_doldurma")


def kararlari_coz(karar):
    if not isinstance(karar, dict):
        raise HatHatasi("kararlar.json bir nesne olmalı")
    if karar.get("durum") != "kesin":
        raise HatHatasi("kararlar.json durumu 'kesin' değil (%r); hat yalnızca kesin kararlarla çalışır" % karar.get("durum"))
    eksik = [a for a in KARAR_ALANLARI if a not in karar]
    if eksik:
        raise HatHatasi("kararlar.json içinde eksik karar: %s" % ", ".join(eksik))
    try:
        analiz = date.fromisoformat(str(karar["analiz_tarihi"]))
    except ValueError:
        raise HatHatasi("kararlar.json: analiz_tarihi YYYY-AA-GG biçiminde değil: %r" % karar["analiz_tarihi"])
    for a in ("sinir_gunu_dahil", "atlamali_doldurma"):
        if not isinstance(karar[a], bool):
            raise HatHatasi("kararlar.json: %s true / false olmalı" % a)
    varsayimlar = karar.get("varsayimlar") or []
    if not isinstance(varsayimlar, list):
        raise HatHatasi("kararlar.json: varsayimlar bir liste olmalı")
    return {
        "analiz_tarihi": analiz,
        "sinir_gunu_dahil": karar["sinir_gunu_dahil"],
        "mukerrer_tutulan": karar["mukerrer_tutulan"],
        "cikarilacak": cikarilacaklari_coz(karar["cikarilacak_etiketler"]),
        "atlamali_doldurma": karar["atlamali_doldurma"],
        "varsayimlar": [str(a) for a in varsayimlar],
    }


def csv_metni(satirlar):
    tampon = io.StringIO()
    yazici = csv.DictWriter(tampon, fieldnames=KOLONLAR, lineterminator="\n")
    yazici.writeheader()
    yazici.writerows(satirlar)
    return tampon.getvalue()


def uret(brif_metni, ham_kayitlar, ham_karar, ham_etiketler=None):
    """Saf hat: girdilerin içeriğini alır, yazılacak metinleri ve sayıları döndürür. Dosyaya dokunmaz."""
    brif = brif_mod.brif_coz(brif_metni)
    karar = kararlari_coz(ham_karar)
    etiketler = etiketleri_coz(ham_etiketler or {})
    if not isinstance(ham_kayitlar, list):
        raise HatHatasi("musteriler.json bir kayıt listesi olmalı")
    kayitlar = alanlari_suz(ham_kayitlar)
    bilinen = {r["musteri_id"] for r in kayitlar}
    yabanci = sorted(set(etiketler) - bilinen)
    if yabanci:
        raise HatHatasi("not_etiketleri.json müşteri verisinde olmayan id içeriyor (yanlış marka dosyası olabilir): %s" % ", ".join(yabanci[:5]))

    seg = lambda r: segment_bul(r, karar["analiz_tarihi"], karar["sinir_gunu_dahil"])
    elenen = []
    dolu, e = bos_kayitlari_ayir(kayitlar)
    elenen += e
    tekil, e = mukerrerleri_ayir(dolu, karar["mukerrer_tutulan"])
    elenen += e
    segmentli = segmentle(tekil, karar["analiz_tarihi"], karar["sinir_gunu_dahil"])
    uygun, e = uygunlari_ayir(segmentli, etiketler, karar["cikarilacak"], brif["ikisi_kanal"])
    elenen += e
    kesme_oncesi = toplam_maliyet(uygun, brif["teklifler"])
    hedef, e = butceye_sigdir(uygun, brif["teklifler"], brif["butce"], karar["atlamali_doldurma"])
    elenen += e
    satirlar = mesajlari_uret(hedef, brif)
    hatalar = dogrula(satirlar, hedef, brif)
    if hatalar:
        raise HatHatasi("Üretilen çıktı doğrulamadan geçmedi, dosya yazılmadı:\n  " + "\n  ".join(hatalar[:20]))

    for x in elenen:
        x["segment"] = x["kayit"].get("segment") or seg(x["kayit"])
    hedef_idx = {r["musteri_id"]: r for r in hedef}
    elenen_idx = {}
    for x in elenen:
        elenen_idx.setdefault(x["musteri_id"], x)
    supheli = []
    for mid in sorted(m for m, et in etiketler.items() if et == "supheli_talimat"):
        if mid in hedef_idx:
            supheli.append({"musteri_id": mid, "durum": "listede", "segment": hedef_idx[mid]["segment"]})
        else:
            supheli.append({"musteri_id": mid, "durum": "elendi", "neden": elenen_idx[mid]["neden"]})
    maliyet = toplam_maliyet(hedef, brif["teklifler"])
    veri = {
        "brif": brif,
        "analiz_tarihi": karar["analiz_tarihi"],
        "satirlar": satirlar,
        "elenen": elenen,
        "maliyet": maliyet,
        "ham_kayit": len(kayitlar),
        "ham_maliyet": sum(brif["teklifler"][seg(r)]["maliyet"] for r in kayitlar),
        "kesme_oncesi_maliyet": kesme_oncesi,
        "siparis_tarihi_bos": sum(1 for r in dolu if not r.get("son_siparis_tarihi")),
        "izni_guncel_olmayan": [x["musteri_id"] for x in elenen if x["neden"] == "not_opt_out"],
        "supheli": supheli,
        "sikayet_listede": [{"musteri_id": r["musteri_id"], "segment": r["segment"]} for r in hedef if r["etiket"] == "sikayet"],
        "varsayimlar": karar["varsayimlar"],
    }
    adetler = [(kod, sum(1 for x in elenen if x["neden"] == kod)) for kod, _ in NEDEN_ADLARI]
    return {
        "csv": csv_metni(satirlar),
        "ozet": ozet_yaz(veri),
        "satirlar": satirlar,
        "elenen": [{"musteri_id": x["musteri_id"], "neden": x["neden"], "segment": x["segment"]} for x in elenen],
        "kisi": len(satirlar),
        "maliyet": maliyet,
        "butce": brif["butce"],
        "kalan": brif["butce"] - maliyet,
        "elenen_adetleri": [(k, n) for k, n in adetler if n],
    }


def _oku(yol, ad):
    if not yol.exists():
        raise HatHatasi("%s bulunamadı: %s" % (ad, yol))
    return yol.read_text(encoding="utf-8-sig")


def _json(yol, ad):
    try:
        return json.loads(_oku(yol, ad))
    except json.JSONDecodeError as e:
        raise HatHatasi("%s geçerli JSON değil: %s" % (ad, e))


def calistir(marka_klasoru):
    kok = Path(marka_klasoru)
    brif_metni = _oku(kok / "data" / "kampanya_brifi.md", "Brif")
    kayitlar = _json(kok / "data" / "musteriler.json", "Müşteri verisi")
    karar = _json(kok / "calisma" / "kararlar.json", "kararlar.json")
    etiket_yolu = kok / "calisma" / "not_etiketleri.json"
    etiketler = _json(etiket_yolu, "not_etiketleri.json") if etiket_yolu.exists() else {}
    sonuc = uret(brif_metni, kayitlar, karar, etiketler)
    cikti = kok / "cikti"
    cikti.mkdir(parents=True, exist_ok=True)
    csv_yolu, ozet_yolu = cikti / "hedef_liste.csv", cikti / "ozet.md"
    csv_yolu.write_bytes(sonuc["csv"].encode("utf-8"))
    ozet_yolu.write_bytes(sonuc["ozet"].encode("utf-8"))
    return dict(sonuc, csv_yolu=str(csv_yolu), ozet_yolu=str(ozet_yolu))

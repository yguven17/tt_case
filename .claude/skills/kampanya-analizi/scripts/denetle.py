#!/usr/bin/env python3
"""Çıktı denetimi: cikti/hedef_liste.csv ve cikti/ozet.md dosyalarını kurallara göre denetler.

Kullanım: python3 denetle.py <marka_klasoru>
Okur : data/, calisma/kararlar.json, calisma/not_etiketleri.json (varsa), cikti/
Yazar: calisma/cikti_denetimi.json
Çıkış kodu: hata yoksa 0, en az bir hata varsa 1.

Beklenen hedef listeyi kampanya hattından bağımsız olarak yeniden hesaplar ve karşılaştırır.
"""
import csv
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ortak  # noqa: E402

KOLONLAR = ["musteri_id", "segment", "kanal", "teklif", "konu", "mesaj"]
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")
EMOJI_SAY = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")
SEN = re.compile(r"\b(sen|sana|seni|senin|sende|senden)\b", re.I)
SIZ = re.compile(r"\b(siz|size|sizi|sizin|sizde|sizden)\b", re.I)


def tutarlar(metin):
    """Metindeki para ve yüzde ifadelerini normalize küme olarak döndürür: {'200TL', '%25'}."""
    s = set()
    for m in re.finditer(r"(\d[\d.]*)\s*(?:TL|₺)", metin, re.I):
        s.add(m.group(1).replace(".", "") + "TL")
    for m in re.finditer(r"₺\s*(\d[\d.]*)", metin):
        s.add(m.group(1).replace(".", "") + "TL")
    for m in re.finditer(r"%\s*(\d+)|(\d+)\s*%", metin):
        s.add("%" + (m.group(1) or m.group(2)))
    return s


def emoji_siniri(ton):
    t = ton.lower()
    if "emoji yok" in t or "emojisiz" in t:
        return 0
    m = re.search(r"en fazla\s*(\d+)\s*emoji", t)
    return int(m.group(1)) if m else None


def beklenen_liste(kayitlar, brif, karar, etiketler):
    """Karar dosyasına göre mesaj gitmesi gereken müşteriler: {musteri_id: (segment, kanal)} ve elenenler."""
    analiz = date.fromisoformat(karar["analiz_tarihi"])
    sinir = karar.get("sinir_gunu_dahil", True)
    tut = karar.get("mukerrer_tutulan", "en_kucuk_id")
    # opt_out yasal gereği her zaman çıkar; karar dosyası listelemese de.
    cikar = set(karar.get("cikarilacak_etiketler", [])) | {"opt_out"}
    elenen = {}
    fazlalik = set()
    kisi_etiketi = {}
    for g in ortak.mukerrer_gruplari(kayitlar):
        tutulan = g[0] if tut == "en_kucuk_id" else g[-1]
        fazlalik |= set(g) - {tutulan}
        # Etiket kişiye aittir: elenen kopyadaki çıkarma etiketi tutulan kayda da uygulanır.
        for i in g:
            if etiketler.get(i, "notr") in cikar:
                kisi_etiketi[tutulan] = etiketler[i]
    adaylar = []
    for r in kayitlar:
        i = r["musteri_id"]
        if ortak.bos_kayit(r):
            elenen[i] = "bos_kayit"
        elif i in fazlalik:
            elenen[i] = "mukerrer"
        elif r.get("iletisim_izni") not in ("sms", "email", "ikisi"):
            elenen[i] = "izin_yok"
        elif kisi_etiketi.get(i, etiketler.get(i, "notr")) in cikar:
            elenen[i] = "not_" + kisi_etiketi.get(i, etiketler.get(i))
        else:
            kanal = ortak.kanal_sec(r["iletisim_izni"], brif["ikisi_kanal"])
            if (kanal == "sms" and not ortak.tel_norm(r.get("telefon"))) or \
               (kanal == "email" and "@" not in ortak.email_norm(r.get("email"))):
                elenen[i] = "iletisim_bilgisi_yok"
            else:
                adaylar.append((r, ortak.segment(r, analiz, sinir), kanal))
    mal = lambda s: brif["teklifler"][s]["maliyet"]
    onc = ortak.SEGMENT_ONCELIK.index
    if karar.get("atlamali_doldurma", False):
        kalan = brif["butce"]
        secilen = []
        for a in sorted(adaylar, key=lambda a: (onc(a[1]), -a[0]["toplam_harcama"], a[0]["musteri_id"])):
            if mal(a[1]) <= kalan:
                kalan -= mal(a[1])
                secilen.append(a)
            else:
                elenen[a[0]["musteri_id"]] = "butce"
    else:
        # Kesme: önce en az korunan segment, segment içinde en düşük harcama, eşitlikte büyük id.
        sira = sorted(adaylar, key=lambda a: (-onc(a[1]), a[0]["toplam_harcama"], _ters(a[0]["musteri_id"])))
        toplam = sum(mal(a[1]) for a in adaylar)
        kesilen = set()
        for a in sira:
            if toplam <= brif["butce"]:
                break
            toplam -= mal(a[1])
            kesilen.add(a[0]["musteri_id"])
            elenen[a[0]["musteri_id"]] = "butce"
        secilen = [a for a in adaylar if a[0]["musteri_id"] not in kesilen]
    return {a[0]["musteri_id"]: (a[1], a[2]) for a in secilen}, elenen


def _ters(s):
    return tuple(-ord(c) for c in s)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    klasor = Path(sys.argv[1])
    brif = ortak.brif_oku(klasor)
    kayitlar = ortak.musteriler_oku(klasor)
    idx = {r["musteri_id"]: r for r in kayitlar}
    hatalar, uyarilar = [], []

    def hata(kural, mesaj, mid=None):
        hatalar.append({"kural": kural, "musteri_id": mid, "mesaj": mesaj})

    def uyari(kural, mesaj, mid=None):
        uyarilar.append({"kural": kural, "musteri_id": mid, "mesaj": mesaj})

    kyol = klasor / "calisma" / "kararlar.json"
    if not kyol.exists():
        sys.exit("kararlar.json yok: %s (önce decider çalışmalı)" % kyol)
    import json
    karar = json.loads(kyol.read_text(encoding="utf-8"))
    etiketler = {}
    eyol = klasor / "calisma" / "not_etiketleri.json"
    if eyol.exists():
        for mid, v in json.loads(eyol.read_text(encoding="utf-8")).items():
            e = v["etiket"] if isinstance(v, dict) else v
            if e not in ortak.NOT_ETIKETLERI:
                hata("not_etiketi", "tanımsız etiket: %r" % e, mid)
            else:
                etiketler[mid] = e

    beklenen, elenen = beklenen_liste(kayitlar, brif, karar, etiketler)

    cyol = klasor / "cikti" / "hedef_liste.csv"
    if not cyol.exists():
        sys.exit("hedef_liste.csv yok: %s" % cyol)
    with cyol.open(encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f)
        if okuyucu.fieldnames != KOLONLAR:
            hata("kolonlar", "beklenen %s, bulunan %s" % (KOLONLAR, okuyucu.fieldnames))
        satirlar = list(okuyucu)

    gorulen = set()
    toplam = 0
    sinir = emoji_siniri(brif["ton"])
    ton = brif["ton"].lower()
    marka = brif["marka"]
    for s in satirlar:
        mid = s.get("musteri_id")
        if mid in gorulen:
            hata("tekrar", "aynı müşteri listede birden fazla", mid)
        gorulen.add(mid)
        r = idx.get(mid)
        if r is None:
            hata("bilinmeyen_musteri", "veride olmayan müşteri", mid)
            continue
        if mid not in beklenen:
            hata("gonderilmemeli", "bu müşteriye mesaj gitmemeli (neden: %s)" % elenen.get(mid, "?"), mid)
        seg, kanal = s.get("segment"), s.get("kanal")
        if seg not in brif["teklifler"]:
            hata("segment", "tanımsız segment: %r" % seg, mid)
            continue
        toplam += brif["teklifler"][seg]["maliyet"]
        if mid in beklenen and seg != beklenen[mid][0]:
            hata("segment", "segment %s, beklenen %s" % (seg, beklenen[mid][0]), mid)
        izinli = ortak.kanal_sec(r.get("iletisim_izni"), brif["ikisi_kanal"])
        if kanal != izinli:
            hata("kanal", "kanal %r, izne göre olması gereken %r" % (kanal, izinli), mid)
        teklif = brif["teklifler"][seg]["teklif"]
        if s.get("teklif") != teklif:
            hata("teklif", "teklif kolonu briften farklı: %r" % s.get("teklif"), mid)
        mesaj, konu = s.get("mesaj") or "", s.get("konu") or ""
        if not mesaj.strip():
            hata("mesaj", "mesaj boş", mid)
            continue
        if kanal == "sms":
            if len(mesaj) > 160:
                hata("sms_uzunluk", "SMS %d karakter (sınır 160)" % len(mesaj), mid)
            if not mesaj.startswith(marka):
                hata("sms_marka", "SMS marka adıyla başlamıyor", mid)
            if konu.strip():
                uyari("sms_konu", "SMS satırında konu dolu", mid)
            if "\n" in mesaj:
                uyari("sms_satir", "SMS içinde satır sonu var", mid)
        elif kanal == "email" and not konu.strip():
            hata("email_konu", "e-postada konu satırı yok", mid)
        ad = (r.get("ad_soyad") or "").split()
        if ad and ad[0] not in mesaj:
            hata("ad", "mesajda müşterinin adı (%s) geçmiyor" % ad[0], mid)
        if teklif.lower() not in mesaj.lower():
            hata("teklif_metni", "brifteki teklif metni mesajda aynen geçmiyor: %r" % teklif, mid)
        fazla = tutarlar(mesaj + " " + konu) - tutarlar(teklif)
        if fazla:
            hata("brif_disi_vaat", "brifte bu segment için olmayan tutar / oran: %s" % sorted(fazla), mid)
        if sinir is not None:
            n = len(EMOJI_SAY.findall(mesaj + konu))
            if n > sinir:
                hata("emoji", "%d emoji var (sınır %d)" % (n, sinir), mid)
        if '"siz"' in ton and SEN.search(mesaj + " " + konu):
            hata("hitap", "brif 'siz' diyor, mesajda 'sen' hitabı var", mid)
        if '"sen"' in ton and SIZ.search(mesaj + " " + konu):
            hata("hitap", "brif 'sen' diyor, mesajda 'siz' hitabı var", mid)
        if re.search(r"\{[^}]*\}|None|null", mesaj + konu):
            hata("sablon_artigi", "mesajda doldurulmamış şablon alanı veya None var", mid)

    for mid in sorted(set(beklenen) - gorulen):
        hata("eksik", "bu müşteriye mesaj gitmeliydi (segment %s)" % beklenen[mid][0], mid)
    if toplam > brif["butce"]:
        hata("butce", "toplam azami maliyet %d TL, bütçe %d TL" % (toplam, brif["butce"]))

    oyol = klasor / "cikti" / "ozet.md"
    if not oyol.exists():
        hata("ozet", "ozet.md yok")
    else:
        ozet = oyol.read_text(encoding="utf-8")
        duz = re.sub(r"(?<=\d)[.\u00a0 ](?=\d{3}\b)", "", ozet)
        for ad, deger in (("gönderim sayısı", len(satirlar)), ("toplam maliyet", toplam), ("bütçe", brif["butce"])):
            if not re.search(r"(?<!\d)%d(?!\d)" % deger, duz):
                hata("ozet_sayi", "özette %s (%d) geçmiyor veya CSV ile tutmuyor" % (ad, deger))
        if marka not in ozet:
            uyari("ozet_marka", "özette marka adı geçmiyor")
        supheli = [m for m, e in etiketler.items() if e == "supheli_talimat"]
        for m in supheli:
            if m not in ozet:
                uyari("ozet_supheli", "şüpheli not özette raporlanmamış", m)

    import collections
    sonuc = {
        "sonuc": "GECTI" if not hatalar else "KALDI",
        "satir_sayisi": len(satirlar),
        "beklenen_satir_sayisi": len(beklenen),
        "toplam_azami_maliyet": toplam,
        "butce": brif["butce"],
        "segment_adetleri": dict(collections.Counter(s.get("segment") for s in satirlar)),
        "kanal_adetleri": dict(collections.Counter(s.get("kanal") for s in satirlar)),
        "beklenen_elenenler": dict(collections.Counter(elenen.values())),
        "hata_sayisi": len(hatalar),
        "uyari_sayisi": len(uyarilar),
        "hatalar": hatalar,
        "uyarilar": uyarilar,
    }
    cikti = klasor / "calisma" / "cikti_denetimi.json"
    ortak.json_yaz(cikti, sonuc)
    print("%s — satır=%d (beklenen %d) maliyet=%d bütçe=%d hata=%d uyarı=%d" % (
        sonuc["sonuc"], len(satirlar), len(beklenen), toplam, brif["butce"], len(hatalar), len(uyarilar)))
    for h in hatalar[:30]:
        print("  HATA  [%s] %s: %s" % (h["kural"], h["musteri_id"] or "-", h["mesaj"]))
    for u in uyarilar[:15]:
        print("  UYARI [%s] %s: %s" % (u["kural"], u["musteri_id"] or "-", u["mesaj"]))
    print("Yazıldı:", cikti)
    sys.exit(1 if hatalar else 0)


if __name__ == "__main__":
    try:
        main()
    except ortak.BrifHatasi as e:
        sys.exit("BRIF HATASI: %s" % e)

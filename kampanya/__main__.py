import sys

from .hat import HatHatasi, calistir


def main(argv):
    if len(argv) != 2:
        print("Kullanım: python3 -m kampanya <marka_klasoru>", file=sys.stderr)
        return 2
    try:
        sonuc = calistir(argv[1])
    except HatHatasi as e:
        print("HATA: %s" % e, file=sys.stderr)
        return 1
    print("Gönderim: %(kisi)d kişi | azami maliyet: %(maliyet)d TL | bütçe: %(butce)d TL | kalan: %(kalan)d TL" % sonuc)
    print("Elenenler: %s" % (", ".join("%s=%d" % kv for kv in sonuc["elenen_adetleri"]) or "yok"))
    print("Yazıldı: %s" % sonuc["csv_yolu"])
    print("Yazıldı: %s" % sonuc["ozet_yolu"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Akciğer gizleme sonuçlarını özetler. Bu dosya sonuçlar görülmeden önce yazıldı.

AUC iki tür hasta-sağlıklı çifti üzerinden hesaplanır (yalnızca RSNA grupları):
  aynı yön              : çiftin iki görüntüsü de AP ya da ikisi de PA
  aynı yön, benzer kutu : ayrıca akciğer kutusuna göre zatürre puanları aynı dilimde. ANA ÖLÇÜ;
                          kutunun boyu ve yeri hastalığı ele veremez.

Kermany yok: akciğer orada görüntüyü neredeyse doldurduğu için gizleyince geriye bir şey kalmaz.
Onun kontrolü 09_boyut_kontrolu.py'dedir.

Kullanım: python 10_gizleme_ozeti.py SONUC_KLASORU
"""
import csv
import importlib.util
import sys
from pathlib import Path

import numpy as np

GRUPLAR = ("rsna_yetiskin", "rsna_13_17", "rsna_0_12")
MODELLER = ("yetiskin", "cocuk")
DURUMLAR = {"tam": "tahminler", "akciger_gizli": "tahminler_akciger_gizli", "yalniz_akciger": "tahminler_yalniz_akciger"}
DILIM = 10


def boyut_kodu():
    tanim = importlib.util.spec_from_file_location("boyut", Path(__file__).with_name("09_boyut_kontrolu.py"))
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def oku(yol):
    with open(yol, encoding="utf-8-sig", newline="") as dosya:
        return list(csv.DictReader(dosya))


def dilimle(puan, yon):
    """Etikete bakmadan, her çekim yönünün içinde eşit sayıda görüntülü dilimler."""
    dilim = np.empty(len(puan), int)
    for y in np.unique(yon):
        m = yon == y
        dilim[m] = np.searchsorted(np.quantile(puan[m], np.linspace(0, 1, DILIM + 1)[1:-1]), puan[m], side="right")
    return dilim


def ayni(deger, sinif):
    return deger[sinif == 1][:, None] == deger[sinif == 0]


def main():
    sonuc, boyut = Path(sys.argv[1]), boyut_kodu()
    temel = {s["dosya"]: s for s in oku(sonuc / "tahminler" / "cocuk_t1.csv")}
    kutu = oku(sonuc / "kutu_puani.csv")

    satirlar = []
    for grup in GRUPLAR:
        secim = [s for s in kutu if s["grup"] == grup]
        dosyalar = [s["dosya"] for s in secim]
        kutu_puani = np.array([float(s["kutu_puani"]) for s in secim])
        hasta, yon = (np.array([temel[d][a] for d in dosyalar]) for a in ("hasta", "yon"))
        sinif = np.array([int(temel[d]["sinif"]) for d in dosyalar])
        ayni_yon = ayni(yon, sinif)
        ciftler = {"aynı yön": ayni_yon, "aynı yön, benzer kutu": ayni_yon & ayni(dilimle(kutu_puani, yon), sinif)}
        tahminciler = {("yalnızca kutu", "-"): [kutu_puani]}
        tahminciler.update({(m, d): boyut.model_puanlari(sonuc / klasor, m, dosyalar)
                            for m in MODELLER for d, klasor in DURUMLAR.items()})
        for (model, durum), puanlar in tahminciler.items():
            kazanma = boyut.cift_kazanma(sinif, puanlar)
            for cift_adi, gecerli in ciftler.items():
                deger, alt, ust = boyut.auc_ve_aralik(kazanma, gecerli.astype(float), sinif, hasta)
                satirlar.append({"grup": grup, "model": model, "durum": durum, "karsilastirma": cift_adi,
                                 "cift_sayisi": int(gecerli.sum()), "auc": deger, "ga_alt": alt, "ga_ust": ust})
    with open(sonuc / "gizleme_ozeti.csv", "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows(satirlar)
    for s in satirlar:
        print(f"{s['grup']:<15}{s['model']:<15}{s['durum']:<16}{s['karsilastirma']:<24}{s['auc']:>7.3f}  [{s['ga_alt']:.3f}, {s['ga_ust']:.3f}]")


if __name__ == "__main__":
    main()

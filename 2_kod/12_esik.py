"""Eşik denemesi: model gerçekten kullanılsaydı kaç zatürreyi kaçırır, kaç yanlış alarm verirdi?

Bu dosya sonuçlar görülmeden önce yazıldı; aşağıdaki kural sonuca göre seçilmedi.

AUC yalnızca sıralamayı ölçer. Kullanımda ise tek bir eşik seçilir ve üstü "hasta" sayılır.
  1. Eşik, her eğitim için modelin KENDİ doğrulama grubunda seçilir: zatürreli görüntülerin en az
     %90'ını yakalayan en yüksek puan.
  2. Aynı eşik hiç değiştirilmeden bütün test gruplarına uygulanır.

  duyarlılık = yakalanan zatürreli görüntü oranı      özgüllük = doğru "sağlıklı" denen oran

ANA ÖLÇÜ "tüm görüntüler"dir, çünkü kullanımda eşik AP ve PA çekimlerine birlikte uygulanır.
"AP-PA ortalaması" ise gruplardaki çekim yönü payının sonucu bozup bozmadığını gösterir.
Güven aralığı hastalar yeniden örneklenerek hesaplanır, seçilmiş eşik sabit tutulur.

Kullanım: python 12_esik.py SONUC_KLASORU
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np

from ortak import kod_yukle

HEDEF_DUYARLILIK = 0.90
TEKRAR, TOHUM = 2000, 2026
KARSILASTIRMALAR = {"tüm görüntüler": False, "AP-PA ortalaması": True}


def esik_sec(sinif, puan):
    """Zatürreli görüntülerin en az HEDEF_DUYARLILIK kadarını yakalayan en yüksek eşik (puan >= eşik: hasta)."""
    hasta_puanlari = np.sort(puan[sinif == 1])[::-1]
    if len(hasta_puanlari) == 0:
        raise ValueError("Eşik seçmek için doğrulama grubunda hasta görüntüsü olmalı")
    return float(hasta_puanlari[math.ceil(HEDEF_DUYARLILIK * len(hasta_puanlari)) - 1])


def esikleri_sec(klasor, model):
    esikler = []
    for yol in sorted(klasor.glob(f"{model}_t*.csv")):
        with open(yol, encoding="utf-8", newline="") as dosya:
            satirlar = list(csv.DictReader(dosya))
        esikler.append(esik_sec(np.array([int(s["sinif"]) for s in satirlar]),
                                np.array([float(s["olasilik"]) for s in satirlar])))
    return esikler


def oranlar(g, model, esikler, hasta_agirliklari, yone_gore):
    """{ölçü: [tekrar]}; hasta_agirliklari [tekrar x hasta], her satır bir bootstrap örneğidir."""
    isaretlenen = np.mean([p >= e for p, e in zip(g["puan"][model], esikler, strict=True)], axis=0)
    agirlik = hasta_agirliklari[:, g["hasta"]]
    yonler = [g["yon"] == y for y in np.unique(g["yon"])] if yone_gore else [np.ones(len(isaretlenen), bool)]

    def oran(sinif, dogru):
        return np.mean([agirlik[:, m] @ dogru[m] / agirlik[:, m].sum(1)
                        for m in (y & (g["sinif"] == sinif) for y in yonler)], axis=0)

    return {"duyarlılık": oran(1, isaretlenen), "özgüllük": oran(0, 1 - isaretlenen)}


def main():
    sonuc, degerlendir = Path(sys.argv[1]), kod_yukle("06_degerlendir.py")
    veri = degerlendir.tahminleri_oku(sonuc / "tahminler")
    zar, agirliklar = np.random.default_rng(TOHUM), {}
    for grup, g in veri.items():
        n = int(g["hasta"].max()) + 1
        cekilis = np.stack([np.bincount(zar.integers(0, n, n), minlength=n) for _ in range(TEKRAR)])
        agirliklar[grup] = np.vstack([np.ones(n), cekilis])       # ilk satır: bütün hastalar birer kez

    satirlar = []
    for model in degerlendir.MODELLER:
        esikler = esikleri_sec(sonuc / "tahminler_dogrulama", model)
        for ad, yone_gore in KARSILASTIRMALAR.items():
            gruplar = [g for g in degerlendir.GRUPLAR if not (yone_gore and g == degerlendir.KERMANY)]
            oran = {g: oranlar(veri[g], model, esikler, agirliklar[g], yone_gore) for g in gruplar}
            degerler = {(olcu, g): d for g in gruplar for olcu, d in oran[g].items()}
            degerler.update({(f"{olcu} farkı", g): d - oran[degerlendir.YETISKIN][olcu]
                             for g in degerlendir.COCUK_GRUPLARI for olcu, d in oran[g].items()})
            for (olcu, grup), d in degerler.items():
                alt, ust = np.nanpercentile(d[1:], [2.5, 97.5])
                satirlar.append({"olcu": olcu, "model": model, "grup": grup, "karsilastirma": ad,
                                 "deger": round(float(d[0]), 4), "ga_alt": round(float(alt), 4),
                                 "ga_ust": round(float(ust), 4)})

    with open(sonuc / "esik_sonuc.csv", "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows(satirlar)
    for s in satirlar:
        print(f"{s['olcu']:<18}{s['model']:<10}{s['grup']:<15}{s['karsilastirma']:<18}"
              f"{s['deger']:>7.3f}  [{s['ga_alt']:.3f}, {s['ga_ust']:.3f}]")


if __name__ == "__main__":
    main()

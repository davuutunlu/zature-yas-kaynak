"""Ana tabloyu üretir: iki model x üç yaş grubu, güven aralıklarıyla.

Bu dosya sonuçlar görülmeden önce yazıldı; ölçüler sonuca göre seçilmedi.

Ölçü: AUC (0,5 = yazı tura, 1 = kusursuz). RSNA gruplarında AUC, AP ve PA çekimleri için ayrı
hesaplanıp ortalanır; yoksa model hastalığı değil çekim yönünü tanıyarak puan alabilir.
Kermany'de çekim yönü bilgisi olmadığı için düz AUC verilir.

  yaş farkı       = çocuk grubu AUC - yetişkin AUC (aynı model, aynı hastane)
  yabancılık payı = yetişkin modelinin yaş farkı - çocuk modelinin yaş farkı
                    (eksi ise düşüş, çocuk röntgeninin zorluğundan değil modelin o yaşı
                     tanımamasından geliyor demektir)

Güven aralığı: hastalar yeniden örneklenir (bootstrap); 5 eğitimin ortalama AUC'si kullanılır.

Kullanım: python 06_degerlendir.py TAHMIN_KLASORU CIKTI_CSV
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

MODELLER = ("yetiskin", "cocuk")
YETISKIN, COCUK_GRUPLARI, KERMANY = "rsna_yetiskin", ("rsna_13_17", "rsna_0_12"), "kermany_1_5"
GRUPLAR = (YETISKIN, *COCUK_GRUPLARI, KERMANY)
YONLER = ("AP", "PA")
TEKRAR = 2000
TOHUM = 2026


def auc(sinif, puan, agirlik):
    """Ağırlıklı AUC; ağırlık, hastanın bootstrap örneğinde kaç kez seçildiğidir."""
    _, sira = np.unique(puan, return_inverse=True)
    pozitif = np.bincount(sira, agirlik * sinif)
    negatif = np.bincount(sira, agirlik * (1 - sinif))
    if pozitif.sum() == 0 or negatif.sum() == 0:
        return np.nan
    altta = np.cumsum(negatif) - negatif
    return float((pozitif * (altta + negatif / 2)).sum() / (pozitif.sum() * negatif.sum()))


def tahminleri_oku(klasor):
    """{grup: {hasta, sinif, yon, puan: {model: [eğitim x görüntü]}}}"""
    ham = {m: [list(csv.DictReader(open(y, encoding="utf-8", newline="")))
               for y in sorted(klasor.glob(f"{m}_t*.csv"))] for m in MODELLER}
    if not all(ham.values()):
        raise FileNotFoundError(f"{klasor} içinde iki modelin de tahmini olmalı")
    temel = ham[MODELLER[0]][0]
    dosyalar = [s["dosya"] for s in temel]
    if any([s["dosya"] for s in kosu] != dosyalar for kosular in ham.values() for kosu in kosular):
        raise ValueError("Tahmin dosyalarının satırları birbirini tutmuyor")
    veri = {}
    for grup in GRUPLAR:
        secim = [i for i, s in enumerate(temel) if s["grup"] == grup]
        _, hasta = np.unique([temel[i]["hasta"] for i in secim], return_inverse=True)
        veri[grup] = {
            "hasta": hasta,
            "sinif": np.array([int(temel[i]["sinif"]) for i in secim]),
            "yon": np.array([temel[i]["yon"] for i in secim]),
            "puan": {m: np.array([[float(k[i]["olasilik"]) for i in secim] for k in ham[m]]) for m in MODELLER},
        }
    return veri


def grup_auc(g, model, hasta_agirligi):
    """Her eğitim için AUC; çekim yönü varsa AP ve PA ortalaması."""
    agirlik = hasta_agirligi[g["hasta"]]
    maskeler = [g["yon"] == y for y in YONLER] if g["yon"][0] in YONLER else [np.ones(len(agirlik), bool)]
    return np.array([np.mean([auc(g["sinif"][m], puan[m], agirlik[m]) for m in maskeler])
                     for puan in g["puan"][model]])


def olculer(veri, agirliklar):
    a = {(m, g): grup_auc(veri[g], m, agirliklar[g]).mean() for m in MODELLER for g in GRUPLAR}
    fark = {(m, g): a[m, g] - a[m, YETISKIN] for m in MODELLER for g in COCUK_GRUPLARI}
    return {
        **{("AUC", m, g): v for (m, g), v in a.items()},
        **{("yaş farkı", m, g): v for (m, g), v in fark.items()},
        **{("yabancılık payı", "yetiskin-cocuk", g): fark["yetiskin", g] - fark["cocuk", g]
           for g in COCUK_GRUPLARI},
        ("kaynak farkı (yaklaşık)", "cocuk", "rsna_0_12"): a["cocuk", "rsna_0_12"] - a["cocuk", KERMANY],
    }


def main():
    veri, cikti = tahminleri_oku(Path(sys.argv[1])), Path(sys.argv[2])
    hasta_sayisi = {g: int(veri[g]["hasta"].max()) + 1 for g in GRUPLAR}
    nokta = olculer(veri, {g: np.ones(n) for g, n in hasta_sayisi.items()})

    zar, ornekler = np.random.default_rng(TOHUM), defaultdict(list)
    for _ in range(TEKRAR):
        agirlik = {g: np.bincount(zar.integers(0, n, n), minlength=n).astype(float)
                   for g, n in hasta_sayisi.items()}
        for anahtar, deger in olculer(veri, agirlik).items():
            ornekler[anahtar].append(deger)

    satirlar = []
    for (olcu, model, grup), deger in nokta.items():
        alt, ust = np.nanpercentile(ornekler[olcu, model, grup], [2.5, 97.5])
        yayilim = (grup_auc(veri[grup], model, np.ones(hasta_sayisi[grup])).std(ddof=1)
                   if olcu == "AUC" and len(veri[grup]["puan"][model]) > 1 else np.nan)
        satirlar.append({"olcu": olcu, "model": model, "grup": grup, "deger": round(deger, 4),
                         "ga_alt": round(alt, 4), "ga_ust": round(ust, 4),
                         "egitimler_arasi_ss": "" if np.isnan(yayilim) else round(float(yayilim), 4)})

    cikti.parent.mkdir(parents=True, exist_ok=True)
    with open(cikti, "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows(satirlar)
    for s in satirlar:
        print(f"{s['olcu']:<24}{s['model']:<16}{s['grup']:<15}{s['deger']:>8.3f}"
              f"  [{s['ga_alt']:.3f}, {s['ga_ust']:.3f}]  {s['egitimler_arasi_ss']}")


if __name__ == "__main__":
    main()

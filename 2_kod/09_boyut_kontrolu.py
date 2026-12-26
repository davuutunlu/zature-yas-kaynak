"""Kermany'de görüntü boyutu ipucu: ne kadar güçlü ve modellerin başarısını açıklıyor mu?

1. Yalnızca en ve boyla zatürre tahmini. Röntgenin içine hiç bakılmaz; AUC yüksekse veri
   setinde hastalıkla ilgisiz bir ipucu vardır.
2. Eşit boyut karşılaştırması: test görüntüleri "boyuta göre zatürre puanı"na göre dilimlere
   ayrılır (etikete bakılmadan) ve hasta-sağlıklı çiftleri yalnızca aynı dilim içinde
   karşılaştırılır. Modelin AUC'si burada da yüksekse başarısı boyut ipucuna indirgenemez.

Modeller 256x256'ya getirilmiş görüntü gördü, yani en ve boyu doğrudan görmedi. Ama en-boy oranı
bozulma, asıl çözünürlük de keskinlik farkı olarak kalmış olabilir; yeniden boyutlandırma ipucunu
silmiş sayılmaz. RSNA görüntülerinin hepsi 1024x1024 olduğu için bu kontrol orada anlamsızdır.

Kullanım: python 09_boyut_kontrolu.py GRUPLAR_CSV VERI_KLASORU TAHMIN_KLASORU CIKTI_CSV
"""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.ensemble import HistGradientBoostingClassifier

TEKRAR, TOHUM, DILIM = 2000, 2026, 10
OZELLIKLER = {"en ve boy": [0, 1], "yalnızca en-boy oranı": [2]}
MODELLER = ("cocuk", "yetiskin")


def boyut_oku(yol):
    with Image.open(yol) as goruntu:
        en, boy = goruntu.size
    return en, boy, en / boy


def cift_kazanma(sinif, puanlar):
    """[zatürre x sağlıklı] matrisi: çiftte zatürreye yüksek puan verilme oranı (eğitimlerin ortalaması)."""
    return np.mean([(p[sinif == 1][:, None] > p[sinif == 0]) + 0.5 * (p[sinif == 1][:, None] == p[sinif == 0])
                    for p in puanlar], axis=0)


def auc_ve_aralik(kazanma, gecerli, sinif, hasta):
    """Geçerli çiftler üzerinden AUC ve hasta bazında bootstrap %95 aralığı."""
    _, kod = np.unique(hasta, return_inverse=True)
    n, zar = kod.max() + 1, np.random.default_rng(TOHUM)
    gecerli_kazanma = kazanma * gecerli

    def auc(agirlik):
        poz, neg = agirlik[sinif == 1], agirlik[sinif == 0]
        return (poz @ gecerli_kazanma @ neg) / (poz @ gecerli @ neg)

    ornekler = [auc(np.bincount(zar.integers(0, n, n), minlength=n)[kod].astype(float)) for _ in range(TEKRAR)]
    return [round(float(d), 4) for d in (auc(np.ones(len(sinif))), *np.percentile(ornekler, [2.5, 97.5]))]


def model_puanlari(klasor, model, dosyalar):
    puanlar = []
    for yol in sorted(klasor.glob(f"{model}_t*.csv")):
        with open(yol, encoding="utf-8", newline="") as dosya:
            tablo = {s["dosya"]: float(s["olasilik"]) for s in csv.DictReader(dosya)}
        puanlar.append(np.array([tablo[d] for d in dosyalar]))
    if not puanlar:
        raise FileNotFoundError(f"{klasor} içinde {model} tahmini yok")
    return puanlar


def main():
    gruplar, veri, tahminler, cikti = (Path(d) for d in sys.argv[1:5])
    with open(gruplar, encoding="utf-8", newline="") as dosya:
        satirlar = [s for s in csv.DictReader(dosya) if s["kaynak"] == "kermany"]
    with ThreadPoolExecutor(8) as havuz:
        x = np.array(list(havuz.map(boyut_oku, [veri / "kermany_goruntuler" / s["dosya"] for s in satirlar])))
    y = np.array([int(s["sinif"]) for s in satirlar])
    bolum, hasta, dosyalar = (np.array([s[a] for s in satirlar]) for a in ("bolum", "hasta", "dosya"))
    egitim, test = bolum == "egitim", bolum == "test"
    y_test, hasta_test = y[test], hasta[test]

    puanlar = {ad: [HistGradientBoostingClassifier(random_state=TOHUM).fit(x[egitim][:, k], y[egitim])
                    .predict_proba(x[test][:, k])[:, 1]] for ad, k in OZELLIKLER.items()}
    boyut_puani = puanlar["en ve boy"][0]
    puanlar.update({f"{m} modeli": model_puanlari(tahminler, m, dosyalar[test]) for m in MODELLER})

    dilim = np.searchsorted(np.quantile(boyut_puani, np.linspace(0, 1, DILIM + 1)[1:-1]), boyut_puani, side="right")
    ayni_dilim = (dilim[y_test == 1][:, None] == dilim[y_test == 0]).astype(float)
    ciftler = {"bütün çiftler": np.ones_like(ayni_dilim), "yalnızca benzer boyutlular": ayni_dilim}

    sonuclar = []
    for ad, p in puanlar.items():
        kazanma = cift_kazanma(y_test, p)
        for cift_adi, gecerli in ciftler.items():
            deger, alt, ust = auc_ve_aralik(kazanma, gecerli, y_test, hasta_test)
            sonuclar.append({"tahminci": ad, "karsilastirma": cift_adi, "cift_sayisi": int(gecerli.sum()),
                             "auc": deger, "ga_alt": alt, "ga_ust": ust})
    with open(cikti, "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(sonuclar[0]))
        yazici.writeheader()
        yazici.writerows(sonuclar)
    for s in sonuclar:
        print(f"{s['tahminci']:<24}{s['karsilastirma']:<28}{s['cift_sayisi']:>7}"
              f"{s['auc']:>8.3f}  [{s['ga_alt']:.3f}, {s['ga_ust']:.3f}]")


if __name__ == "__main__":
    main()

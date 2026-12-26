"""Eşik seçimi için: her modelin kendi doğrulama grubundaki tahminlerini kaydeder.

05_egit.py yalnızca test tahminlerini yazmıştı. Burada eğitilmiş ağırlıklar yüklenir, önce test
tahminlerinin birebir aynı çıktığı sınanır, sonra doğrulama grubu tahmin edilir.

Kullanım: python 11_dogrulama_tahmini.py GRUPLAR_CSV VERI_KLASORU SONUC_KLASORU
Çıktı: SONUC_KLASORU/tahminler_dogrulama/<model>_t<tohum>.csv
"""
import csv
import sys
from pathlib import Path

import numpy as np
import torch

from ortak import kod_yukle


def main():
    gruplar, veri, sonuc = (Path(d) for d in sys.argv[1:4])
    egit, gizle = kod_yukle("05_egit.py"), kod_yukle("08_akciger_gizle.py")
    with open(gruplar, encoding="utf-8", newline="") as dosya:
        satirlar = list(csv.DictReader(dosya))
    goruntuler = np.load(veri / "onbellek_256.npy", mmap_mode="r")
    if len(goruntuler) != len(satirlar):
        raise ValueError("Önbellek ile gruplar.csv uyuşmuyor; 04_onbellek.py'yi yeniden çalıştır")

    def sec(bolum, kaynak=None):
        return np.array([i for i, s in enumerate(satirlar)
                         if s["bolum"] == bolum and kaynak in (None, s["kaynak"])])

    cihaz, test = torch.device("cuda" if torch.cuda.is_available() else "cpu"), sec("test")
    agirliklar = sorted((veri / "modeller").glob("*_t*.pt"))
    beklenen = {y.stem for y in (sonuc / "tahminler").glob("*_t*.csv")}
    if not agirliklar or {y.stem for y in agirliklar} != beklenen:
        raise FileNotFoundError(f"{veri / 'modeller'} içindeki modeller, test tahminleri olan modellerle aynı değil; "
                                "bütün tohumlar için 05_egit.py'yi çalıştır")
    for yol in agirliklar:
        model = egit.model_kur().to(cihaz)
        model.load_state_dict(torch.load(yol, map_location=cihaz, weights_only=True))
        fark = gizle.saglama(sonuc / "tahminler" / f"{yol.stem}.csv", [satirlar[i] for i in test],
                             egit.tahmin_et(model, goruntuler, test, cihaz))
        dogrulama = sec("dogrulama", egit.EGITIM_KAYNAGI[yol.stem.split("_")[0]])
        gizle.tahmin_yaz(sonuc / "tahminler_dogrulama" / f"{yol.stem}.csv", [satirlar[i] for i in dogrulama],
                         egit.tahmin_et(model, goruntuler, dogrulama, cihaz))
        print(f"{yol.stem}: sağlama farkı {fark:.6f}, doğrulama {len(dogrulama)} görüntü", flush=True)


if __name__ == "__main__":
    main()

"""Tüm röntgenleri 256x256 gri tona çevirip tek dosyada toplar; eğitim böylece çok hızlanır.

Bütün görüntüler aynı işlemden geçer (gri ton + kareye yeniden boyutlandırma). NIH zaten kare
olarak yayımlandığı için Kermany de kareye getirilir; en-boy oranı ipucu olarak kalmasın.

Kullanım: python 04_onbellek.py GRUPLAR_CSV VERI_KLASORU
"""
import csv
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

BOYUT = 256
KLASORLER = {"kermany": "kermany_goruntuler", "rsna": "nih_goruntuler"}
ISCI_SAYISI = max(1, (os.cpu_count() or 2) - 2)      # bilgisayar kilitlenmesin


def goruntu_oku(yol):
    with Image.open(yol) as goruntu:
        return np.asarray(goruntu.convert("L").resize((BOYUT, BOYUT), Image.Resampling.BILINEAR,
                                                      reducing_gap=2.0), dtype=np.uint8)


def main():
    gruplar, veri = Path(sys.argv[1]), Path(sys.argv[2])
    with open(gruplar, encoding="utf-8", newline="") as dosya:
        yollar = [veri / KLASORLER[s["kaynak"]] / s["dosya"] for s in csv.DictReader(dosya)]

    hedef, gecici = veri / "onbellek_256.npy", veri / "onbellek_256.yarim.npy"
    dizi = np.lib.format.open_memmap(gecici, mode="w+", dtype=np.uint8, shape=(len(yollar), BOYUT, BOYUT))
    with ThreadPoolExecutor(ISCI_SAYISI) as havuz:
        for sira, goruntu in enumerate(havuz.map(goruntu_oku, yollar)):
            dizi[sira] = goruntu
    dizi.flush()
    bos = int((dizi.reshape(len(yollar), -1).std(axis=1) < 1).sum())
    del dizi
    gecici.replace(hedef)
    print(f"{len(yollar)} görüntü hazır: {hedef} ({hedef.stat().st_size / 1024**3:.2f} GB), düz/boş görüntü: {bos}")


if __name__ == "__main__":
    main()

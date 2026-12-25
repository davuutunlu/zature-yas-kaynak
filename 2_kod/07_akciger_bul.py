"""Test röntgenlerinde akciğerin yerini bulur; 08_akciger_gizle.py bu maskeleri kullanır.

Hazır model: torchxrayvision'ın ChestX-Det PSPNet'i (Apache 2.0). Sol ve sağ akciğer kanalları
birleştirilir. Maskeler, eğitimdeki 256x256 önbellekle aynı kare düzendedir.

Kullanım: python 07_akciger_bul.py GRUPLAR_CSV VERI_KLASORU [--ornek N]
  --ornek N : her gruptan N görüntü işler, süreyi ölçer; ayrı bir dosyaya yazar
İş durdurulursa aynı komut son ara kayıttan sürer.
"""
import argparse
import csv
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch import nn

KLASORLER = {"kermany": "kermany_goruntuler", "rsna": "nih_goruntuler"}
AGIRLIK_DOSYASI = "modeller/akciger/pspnet_chestxray_best_model_4.pth"
KANAL_SAYISI, AKCIGER_KANALLARI = 14, [4, 5]          # sol akciğer, sağ akciğer
GIRIS, CIKIS = 512, 256
ORTALAMA, SAPMA = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
PARTI = 4
ISCI_SAYISI = 4
ARA_KAYIT = 400           # bu kadar görüntüde bir ara kayıt; PARTI'nin katı olmalı


def model_yukle(veri, cihaz):
    sys.path.insert(0, str(veri / "ek_paketler_akciger"))
    from akciger_agi.pspnet import pspnet
    ham = torch.load(veri / AGIRLIK_DOSYASI, map_location="cpu", weights_only=True)
    model = pspnet(KANAL_SAYISI)
    model.load_state_dict({ad.removeprefix("module."): deger for ad, deger in ham.items()})
    return model.eval().to(cihaz)


def goruntu_oku(yol):
    with Image.open(yol) as goruntu:
        return np.asarray(goruntu.convert("L").resize((GIRIS, GIRIS), Image.Resampling.BILINEAR,
                                                      reducing_gap=2.0), dtype=np.uint8)


def maske_bul(model, parti, cihaz):
    """uint8 görüntülerden 256x256 akciğer maskesi (True = akciğer)."""
    x = torch.from_numpy(parti).to(cihaz).float().div_(255).unsqueeze(1).expand(-1, 3, -1, -1)
    ortalama, sapma = (torch.tensor(d, device=cihaz).view(1, 3, 1, 1) for d in (ORTALAMA, SAPMA))
    with torch.inference_mode():
        olasilik = torch.sigmoid(model((x - ortalama) / sapma)[:, AKCIGER_KANALLARI])
        olasilik = nn.functional.interpolate(olasilik, size=(CIKIS, CIKIS), mode="area")
    return (olasilik > 0.5).any(dim=1).cpu().numpy()


def siralari_sec(satirlar, ornek):
    test = [i for i, s in enumerate(satirlar) if s["bolum"] == "test"]
    if ornek is None:
        return test
    gruplar = sorted({satirlar[i]["grup"] for i in test})
    zar = np.random.default_rng(2026)
    return [int(i) for g in gruplar
            for i in zar.choice([i for i in test if satirlar[i]["grup"] == g], ornek, replace=False)]


def kaydet(yol, siralar, maskeler):
    """Önce geçici dosyaya yazar; yazarken durdurulursa eski kayıt bozulmaz."""
    maske, gecici = np.concatenate(maskeler), yol.with_name(f"{yol.stem}_yaziliyor.npz")
    np.savez(gecici, sira=np.array(siralar[:len(maske)]), maske=maske)
    gecici.replace(yol)


def ara_kayit_oku(yol, siralar):
    """Yarım kalan işin maskeleri; kayıt yoksa ya da başka görüntülere aitse boş liste."""
    if not yol.exists():
        return []
    with np.load(yol) as kayit:
        sira, maske = kayit["sira"], kayit["maske"]
    if not np.array_equal(sira, siralar[:len(sira)]):
        print("Ara kayıt bu görüntü listesine uymuyor, baştan başlanıyor", flush=True)
        return []
    print(f"Ara kayıttan sürüyor: {len(maske)}/{len(siralar)}", flush=True)
    return [maske]


def maskeleri_cikar(model, yollar, siralar, ara_yol, cihaz):
    """Bütün görüntülerin bit olarak paketlenmiş maskeleri."""
    maskeler = ara_kayit_oku(ara_yol, siralar)
    basla, bas = sum(len(m) for m in maskeler), time.perf_counter()
    with ThreadPoolExecutor(ISCI_SAYISI) as havuz:
        for k in range(basla, len(yollar), PARTI):
            if k > basla and k % ARA_KAYIT == 0:
                kaydet(ara_yol, siralar, maskeler)
                print(f"  {k}/{len(yollar)}, {time.perf_counter() - bas:.0f} sn", flush=True)
            parti = np.stack(list(havuz.map(goruntu_oku, yollar[k:k + PARTI])))
            maskeler.append(np.packbits(maske_bul(model, parti, cihaz), axis=-1))
    sure, yeni = time.perf_counter() - bas, len(yollar) - basla
    print(f"{yeni} görüntü işlendi, {sure:.0f} sn ({sure / yeni:.2f} sn/görüntü)", flush=True)
    return maskeler


def main():
    p = argparse.ArgumentParser()
    p.add_argument("gruplar", type=Path)
    p.add_argument("veri", type=Path)
    p.add_argument("--ornek", type=int)
    a = p.parse_args()

    with open(a.gruplar, encoding="utf-8", newline="") as dosya:
        satirlar = list(csv.DictReader(dosya))
    siralar = siralari_sec(satirlar, a.ornek)
    yollar = [a.veri / KLASORLER[satirlar[i]["kaynak"]] / satirlar[i]["dosya"] for i in siralar]

    cihaz = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = model_yukle(a.veri, cihaz)
    hedef = a.veri / ("akciger_maske.npz" if a.ornek is None else "akciger_maske_ornek.npz")
    ara_yol = hedef.with_name(f"{hedef.stem}_ara.npz")
    kaydet(hedef, siralar, maskeleri_cikar(model, yollar, siralar, ara_yol, cihaz))
    ara_yol.unlink(missing_ok=True)
    print(f"{len(siralar)} maske hazır: {hedef}")


if __name__ == "__main__":
    main()

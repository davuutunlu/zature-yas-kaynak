"""Bir zatürre modeli eğitir ve bütün test görüntüleri için tahminlerini kaydeder.

  yetiskin : RSNA yetişkinleriyle eğitilir
  cocuk    : Kermany çocuklarıyla eğitilir

İki model de aynı mimari, aynı ayar ve aynı sayıda görüntü kullanır. En iyi tur yalnızca
modelin kendi doğrulama grubuyla seçilir; test grubuna eğitim sırasında bakılmaz.
Yarım hassasiyet (AMP) kullanılmaz: GTX 1650 Ti'de ölçtük, tam hassasiyet ~4 kat hızlı.

Kullanım: python 05_egit.py {yetiskin|cocuk} TOHUM GRUPLAR_CSV VERI_KLASORU CIKTI_KLASORU [--deneme]
"""
import argparse
import csv
import random
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import roc_auc_score
from torch import nn
from torchvision.models import ResNet18_Weights, resnet18

EGITIM_KAYNAGI = {"yetiskin": "rsna", "cocuk": "kermany"}
GIRIS = 224
PARTI = 64
TUR_SAYISI = 8
OGRENME_HIZI = 1e-4
AGIRLIK_AZALTMA = 1e-4
EN_FAZLA_DONME = 10           # derece
EN_FAZLA_OLCEK = 0.10
EN_FAZLA_ISIK = 0.20
ORTALAMA, SAPMA = 0.449, 0.226   # ImageNet değerlerinin gri ton karşılığı
DENEME_ADIMI = 20


def tohumla(tohum):
    random.seed(tohum)
    np.random.seed(tohum)
    torch.manual_seed(tohum)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True


def model_kur():
    model = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1)
    model.fc = nn.Linear(model.fc.in_features, 1)
    return model


def hazirla(parti, cihaz):
    """uint8 gri görüntüleri modele uygun, ortası kırpılmış tensöre çevirir."""
    x = torch.from_numpy(parti).to(cihaz, non_blocking=True).float().div_(255).unsqueeze(1)
    pay = (x.shape[-1] - GIRIS) // 2
    return x[..., pay:pay + GIRIS, pay:pay + GIRIS]


def cesitlendir(x):
    """Küçük dönme, ölçek ve ışık değişimi. Yatay çevirme yok: kalp yanlış tarafa geçerdi."""
    n, cihaz = len(x), x.device
    aci = (torch.rand(n, device=cihaz) * 2 - 1) * EN_FAZLA_DONME * torch.pi / 180
    olcek = 1 + (torch.rand(n, device=cihaz) * 2 - 1) * EN_FAZLA_OLCEK
    cos, sin, sifir = torch.cos(aci) * olcek, torch.sin(aci) * olcek, torch.zeros(n, device=cihaz)
    matris = torch.stack([torch.stack([cos, -sin, sifir], 1), torch.stack([sin, cos, sifir], 1)], 1)
    izgara = nn.functional.affine_grid(matris, x.shape, align_corners=False)
    donmus = nn.functional.grid_sample(x, izgara, align_corners=False)
    kontrast = 1 + (torch.rand(n, 1, 1, 1, device=cihaz) * 2 - 1) * EN_FAZLA_ISIK
    parlaklik = (torch.rand(n, 1, 1, 1, device=cihaz) * 2 - 1) * EN_FAZLA_ISIK
    return ((donmus - 0.5) * kontrast + 0.5 + parlaklik).clamp(0, 1)


def normalle(x):
    return ((x - ORTALAMA) / SAPMA).expand(-1, 3, -1, -1)


def tahmin_et(model, goruntuler, siralar, cihaz):
    model.eval()
    sonuc = []
    with torch.inference_mode():
        for bas in range(0, len(siralar), PARTI * 2):
            x = normalle(hazirla(goruntuler[siralar[bas:bas + PARTI * 2]], cihaz))
            sonuc.append(torch.sigmoid(model(x).squeeze(1)).cpu().numpy())
    return np.concatenate(sonuc)


def bir_tur(model, goruntuler, etiketler, siralar, araclar, cihaz, en_fazla_adim=None):
    optimizer, plan = araclar
    model.train()
    kayip_fn, toplam, adim = nn.BCEWithLogitsLoss(), 0.0, 0
    karisik = np.random.permutation(siralar)
    for bas in range(0, len(karisik) - PARTI + 1, PARTI):
        secim = karisik[bas:bas + PARTI]
        x = normalle(cesitlendir(hazirla(goruntuler[secim], cihaz)))
        y = torch.from_numpy(etiketler[secim]).to(cihaz)
        optimizer.zero_grad(set_to_none=True)
        kayip = kayip_fn(model(x).squeeze(1), y)
        if not torch.isfinite(kayip):
            raise FloatingPointError("Kayıp bozuldu (NaN/sonsuz); eğitim durduruldu")
        kayip.backward()
        optimizer.step()
        plan.step()
        toplam, adim = toplam + kayip.item(), adim + 1
        if en_fazla_adim and adim >= en_fazla_adim:
            break
    return toplam / adim


def argumanlar():
    p = argparse.ArgumentParser()
    p.add_argument("model", choices=sorted(EGITIM_KAYNAGI))
    p.add_argument("tohum", type=int)
    p.add_argument("gruplar", type=Path)
    p.add_argument("veri", type=Path)
    p.add_argument("cikti", type=Path)
    p.add_argument("--deneme", action="store_true", help="birkaç adım çalışıp süreyi ölçer, kaydetmez")
    return p.parse_args()


def main():
    a = argumanlar()
    tohumla(a.tohum)
    cihaz = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    with open(a.gruplar, encoding="utf-8", newline="") as dosya:
        satirlar = list(csv.DictReader(dosya))
    goruntuler = np.load(a.veri / "onbellek_256.npy")
    if len(goruntuler) != len(satirlar):
        raise ValueError("Önbellek ile gruplar.csv uyuşmuyor; 04_onbellek.py'yi yeniden çalıştır")
    etiketler = np.array([int(s["sinif"]) for s in satirlar], dtype=np.float32)

    def sec(bolum, kaynak=None):
        return np.array([i for i, s in enumerate(satirlar)
                         if s["bolum"] == bolum and kaynak in (None, s["kaynak"])])

    kaynak = EGITIM_KAYNAGI[a.model]
    egitim, dogrulama, test = sec("egitim", kaynak), sec("dogrulama", kaynak), sec("test")
    print(f"{a.model} t{a.tohum}: eğitim {len(egitim)}, doğrulama {len(dogrulama)}, test {len(test)}, {cihaz}")

    model = model_kur().to(cihaz)
    optimizer = torch.optim.AdamW(model.parameters(), lr=OGRENME_HIZI, weight_decay=AGIRLIK_AZALTMA)
    adim_sayisi = TUR_SAYISI * (len(egitim) // PARTI)
    plan = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, adim_sayisi)
    araclar = (optimizer, plan)

    if a.deneme:
        bir_tur(model, goruntuler, etiketler, egitim, araclar, cihaz, 3)
        bas = time.perf_counter()
        bir_tur(model, goruntuler, etiketler, egitim, araclar, cihaz, DENEME_ADIMI)
        adim_sn = (time.perf_counter() - bas) / DENEME_ADIMI
        bas = time.perf_counter()
        tahmin_et(model, goruntuler, dogrulama, cihaz)
        tahmin_sn = (time.perf_counter() - bas) / len(dogrulama)
        tahmini = adim_sn * adim_sayisi + tahmin_sn * (TUR_SAYISI * len(dogrulama) + len(test))
        bellek = torch.cuda.max_memory_allocated() / 1024**3 if cihaz.type == "cuda" else 0
        print(f"Adım {adim_sn:.3f} sn, bellek {bellek:.2f} GB, bir model yaklaşık {tahmini / 60:.1f} dk")
        return

    en_iyi, en_iyi_durum = -1.0, None
    for tur in range(1, TUR_SAYISI + 1):
        bas = time.perf_counter()
        kayip = bir_tur(model, goruntuler, etiketler, egitim, araclar, cihaz)
        auc = roc_auc_score(etiketler[dogrulama], tahmin_et(model, goruntuler, dogrulama, cihaz))
        print(f"  tur {tur}: kayıp {kayip:.4f}, doğrulama AUC {auc:.4f}, {time.perf_counter() - bas:.0f} sn", flush=True)
        if auc > en_iyi:
            en_iyi = auc
            en_iyi_durum = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    model.load_state_dict(en_iyi_durum)
    olasiliklar = tahmin_et(model, goruntuler, test, cihaz)

    agirliklar = a.veri / "modeller"
    agirliklar.mkdir(parents=True, exist_ok=True)
    torch.save(en_iyi_durum, agirliklar / f"{a.model}_t{a.tohum}.pt")
    a.cikti.mkdir(parents=True, exist_ok=True)
    with open(a.cikti / f"{a.model}_t{a.tohum}.csv", "w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya)
        yazici.writerow(["dosya", "kaynak", "grup", "hasta", "yon", "sinif", "olasilik"])
        for i, olasilik in zip(test, olasiliklar, strict=True):
            s = satirlar[i]
            yazici.writerow([s["dosya"], s["kaynak"], s["grup"], s["hasta"], s["yon"], s["sinif"], f"{olasilik:.6f}"])
    print(f"Bitti. En iyi doğrulama AUC {en_iyi:.4f}")


if __name__ == "__main__":
    main()

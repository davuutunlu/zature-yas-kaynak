"""README'deki şekilleri sonuç tablolarından çizer (Türkçe ve İngilizce).

Kullanım: python 13_sekiller.py SONUC_KLASORU SEKIL_KLASORU [GRUPLAR_CSV VERI_KLASORU]
Son iki bilgi verilmezse röntgen örneği atlanır; öbür şekiller için görüntü gerekmez.
"""
import csv
import math
import sys
from pathlib import Path

import matplotlib
import numpy as np

from ortak import kod_yukle

matplotlib.use("Agg")
from matplotlib import pyplot as plt  # noqa: E402

RENK = {"yetiskin": "#257de0", "cocuk": "#f47230"}       # renk körlüğüne uygunluğu denetlenmiş çift
KOYU, SOLUK, IZGARA = "#191919", "#666666", "#e6e6e6"
KAYMA = {"yetiskin": -0.07, "cocuk": 0.07}               # iki modelin aralıkları üst üste binmesin
ORNEK = "00000744_007.png"                               # NIH ChestX-ray14, zatürre bulgulu yetişkin
RSNA, KERMANY = ("rsna_yetiskin", "rsna_13_17", "rsna_0_12"), ("kermany_1_5",)
METIN = {
    "tr": {
        "yetiskin": "Yetişkin modeli", "cocuk": "Çocuk modeli", "ondalik": ",",
        "gruplar": {"rsna_yetiskin": "Yetişkin\n18+", "rsna_13_17": "13-17 yaş", "rsna_0_12": "0-12 yaş",
                    "kermany_1_5": "1-5 yaş"},
        "rsna": "RSNA (aynı hastane)", "kermany": "Kermany\n(başka hastane)",
        "auc": "AUC (1 = kusursuz)", "auc_baslik": "İki model de küçük çocuklarda benzer miktarda düşüyor",
        "kacan": "Kaçırılan zatürreli görüntü (%)", "alarm": "Yanlış alarm (%)",
        "esik_baslik": "Aynı eşik başka yaşta ve başka hastanede tutmuyor",
        "durumlar": ("Değişmemiş", "Akciğer bölgesi gizli", "Yalnızca akciğer bölgesi"),
        "not": "Dikey çizgiler %95 güven aralığıdır.",
    },
    "en": {
        "yetiskin": "Adult model", "cocuk": "Child model", "ondalik": ".",
        "gruplar": {"rsna_yetiskin": "Adults\n18+", "rsna_13_17": "Ages 13-17", "rsna_0_12": "Ages 0-12",
                    "kermany_1_5": "Ages 1-5"},
        "rsna": "RSNA (same hospital)", "kermany": "Kermany\n(other hospital)",
        "auc": "AUC (1 = perfect)", "auc_baslik": "Both models drop by a similar amount in young children",
        "kacan": "Missed pneumonia images (%)", "alarm": "False alarms (%)",
        "esik_baslik": "One threshold does not carry over to other ages and hospitals",
        "durumlar": ("Original", "Lung region hidden", "Lung region only"),
        "not": "Vertical lines show 95% confidence intervals.",
    },
}


def tablo_oku(yol, **kosullar):
    with open(yol, encoding="utf-8-sig", newline="") as dosya:
        return [s for s in csv.DictReader(dosya) if all(s[a] == d for a, d in kosullar.items())]


def degerler(satirlar):
    """{(model, grup): (değer, alt, üst)}"""
    return {(s["model"], s["grup"]): tuple(float(s[a]) for a in ("deger", "ga_alt", "ga_ust")) for s in satirlar}


def hata_orani(satirlar):
    """Duyarlılık veya özgüllüğü yüzde hataya çevirir; aralığın uçları yer değiştirir."""
    return {k: (100 * (1 - d), 100 * (1 - ust), 100 * (1 - alt)) for k, (d, alt, ust) in degerler(satirlar).items()}


def tam_sayi(deger):
    """Yarımı yukarı yuvarlar; README tablosu da böyle yuvarlanır (Python'un round'u 10,5'i 10 yapar)."""
    return str(math.floor(round(deger, 4) + 0.5))


def eksen_hazirla(eksen, gruplar, metin, baslik):
    eksen.set_xticks(range(len(gruplar)), [metin["gruplar"][g] for g in gruplar])
    eksen.set_xlim(-0.5, len(gruplar) - 0.5)
    eksen.set_title(baslik, fontsize=9.5, color=SOLUK)
    eksen.grid(axis="y", color=IZGARA, linewidth=0.8)
    eksen.set_axisbelow(True)
    eksen.tick_params(length=0, colors=SOLUK, labelsize=9.5)
    for kenar in eksen.spines.values():
        kenar.set_visible(False)


def noktalar(eksen, veri, gruplar, yazi, etiketli):
    """Her model için nokta, güven aralığı ve seçilen grupların değeri; yaş sırası çizgiyle bağlanır."""
    artan = veri["yetiskin", gruplar[-1]][0] > veri["yetiskin", gruplar[0]][0]
    for model, renk in RENK.items():
        x = np.arange(len(gruplar)) + KAYMA[model]
        orta, alt, ust = np.array([veri[model, g] for g in gruplar]).T
        eksen.plot(x, orta, color=renk, linewidth=2, zorder=2)
        eksen.errorbar(x, orta, yerr=[orta - alt, ust - orta], fmt="none", ecolor=renk, elinewidth=1.5, zorder=2)
        eksen.scatter(x, orta, s=70, color=renk, edgecolors="white", linewidths=1.5, zorder=3)
        for i, g in enumerate(gruplar):
            if g not in etiketli:
                continue
            ustte = orta[i] == max(veri[m, g][0] for m in RENK)
            saga = ustte != artan                     # yazı, eğimin karşı köşesine konur; çizgiye değmez
            eksen.annotate(yazi(orta[i]), (x[i], orta[i]), xytext=(6 if saga else -6, 9 if ustte else -9),
                           textcoords="offset points", ha="left" if saga else "right", va="center",
                           fontsize=9.5, color=KOYU)


def cerceve(sekil, baslik, metin):
    sekil.suptitle(baslik, x=0.02, y=0.985, ha="left", fontsize=13, fontweight="bold", color=KOYU)
    isaretler = [plt.Line2D([], [], color=r, marker="o", markersize=8, linewidth=2) for r in RENK.values()]
    sekil.legend(isaretler, [metin[m] for m in RENK], loc="upper left", bbox_to_anchor=(0.012, 0.93), ncols=2,
                 frameon=False, fontsize=10, labelcolor=KOYU)
    sekil.text(0.98, 0.015, metin["not"], ha="right", fontsize=8.5, color=SOLUK)


def auc_sekli(sonuc, metin):
    veri = degerler(tablo_oku(sonuc / "ana_sonuc.csv", olcu="AUC"))
    sekil, eksenler = plt.subplots(1, 2, figsize=(8, 4.6), sharey=True, width_ratios=(3, 1.15))
    for eksen, gruplar, ad in zip(eksenler, (RSNA, KERMANY), ("rsna", "kermany"), strict=True):
        eksen_hazirla(eksen, gruplar, metin, metin[ad])
        noktalar(eksen, veri, gruplar, lambda d: f"{d:.2f}".replace(".", metin["ondalik"]), RSNA + KERMANY)
    eksenler[0].set_ylim(math.floor(20 * min(alt for _, alt, _ in veri.values())) / 20, 1.0)
    eksenler[0].yaxis.set_major_formatter(lambda d, _: f"{d:.2f}".replace(".", metin["ondalik"]))
    eksenler[0].set_ylabel(metin["auc"], color=SOLUK, fontsize=9.5)
    cerceve(sekil, metin["auc_baslik"], metin)
    sekil.subplots_adjust(left=0.09, right=0.98, top=0.76, bottom=0.15, wspace=0.06)
    return sekil


def esik_sekli(sonuc, metin):
    sekil, eksenler = plt.subplots(1, 5, figsize=(10, 4.8), sharey=True, width_ratios=(3, 1.2, 0.25, 3, 1.2))
    eksenler[2].set_visible(False)
    en_ust = 0
    for sira, (olcu, ad) in enumerate((("duyarlılık", "kacan"), ("özgüllük", "alarm"))):
        veri = hata_orani(tablo_oku(sonuc / "esik_sonuc.csv", olcu=olcu, karsilastirma="tüm görüntüler"))
        en_ust = max(en_ust, *(ust for _, _, ust in veri.values()))
        sol, sag = eksenler[3 * sira:3 * sira + 2]
        for eksen, gruplar, kaynak in ((sol, RSNA, "rsna"), (sag, KERMANY, "kermany")):
            eksen_hazirla(eksen, gruplar, metin, metin[kaynak])
            noktalar(eksen, veri, gruplar, tam_sayi, ("rsna_yetiskin", "rsna_0_12", "kermany_1_5"))
        sol.tick_params(labelleft=True)
        sol.text(0, 1.2, metin[ad], transform=sol.transAxes, fontsize=11, fontweight="bold", color=KOYU)
    eksenler[0].set_ylim(0, 5 * math.ceil(en_ust / 5))
    cerceve(sekil, metin["esik_baslik"], metin)
    sekil.subplots_adjust(left=0.035, right=0.985, top=0.68, bottom=0.14, wspace=0.12)
    return sekil


def ornek_sekli(sonuc, metin, durumlar):
    kosul = {"grup": "rsna_yetiskin", "model": "yetiskin", "karsilastirma": "aynı yön, benzer kutu"}
    auc = {s["durum"]: float(s["auc"]) for s in tablo_oku(sonuc / "gizleme_ozeti.csv", **kosul)}
    sekil, eksenler = plt.subplots(1, 3, figsize=(8, 3.4))
    for eksen, baslik, (durum, goruntu) in zip(eksenler, metin["durumlar"], durumlar.items(), strict=True):
        eksen.imshow(goruntu, cmap="gray", vmin=0, vmax=255)
        eksen.set_title(baslik, fontsize=11, color=KOYU)
        eksen.text(0.5, -0.05, f"AUC {auc[durum]:.2f}".replace(".", metin["ondalik"]), transform=eksen.transAxes,
                   ha="center", va="top", fontsize=13, fontweight="bold", color=KOYU)
        eksen.axis("off")
    sekil.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.11, wspace=0.04)
    return sekil


def ornek_goruntuler(gruplar, veri):
    """Örnek röntgenin üç hâli, 08'deki kutu ve boyama koduyla."""
    gizle, satirlar = kod_yukle("08_akciger_gizle.py"), tablo_oku(gruplar)
    test = np.array([i for i, s in enumerate(satirlar) if s["bolum"] == "test"])
    sira = next(i for i, s in enumerate(satirlar) if s["dosya"] == ORNEK)
    kutu = gizle.akciger_kutusu(gizle.maskeleri_oku(veri, test)[np.flatnonzero(test == sira)[0]])
    asil = np.load(veri / "onbellek_256.npy", mmap_mode="r")[sira]
    return {"tam": asil, "akciger_gizli": gizle.boya(asil, kutu, True), "yalniz_akciger": gizle.boya(asil, kutu, False)}


def main():
    sonuc, hedef = Path(sys.argv[1]), Path(sys.argv[2])
    ornek = ornek_goruntuler(Path(sys.argv[3]), Path(sys.argv[4])) if len(sys.argv) > 4 else None
    hedef.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.hashsalt": "zature"})
    for dil, metin in METIN.items():
        for ad, sekil in (("auc", auc_sekli(sonuc, metin)), ("esik", esik_sekli(sonuc, metin))):
            sekil.savefig(hedef / f"{ad}_{dil}.svg", metadata={"Date": None})
        if ornek:
            ornek_sekli(sonuc, metin, ornek).savefig(hedef / f"akciger_gizleme_{dil}.png", dpi=150)
        plt.close("all")
    print(f"Şekiller hazır: {', '.join(sorted(y.name for y in hedef.iterdir()))}")


if __name__ == "__main__":
    main()

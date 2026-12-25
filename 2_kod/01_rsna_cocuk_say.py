"""RSNA setindeki çocuk ve yetişkinleri etikete ve çekim yönüne (AP/PA) göre sayar.

Amaç: model eğitmeden önce "yaş etkisi" deneyine yetecek kadar çocuk var mı görmek.
Yalnızca standart kütüphane kullanır.

Kullanım: python -I 01_rsna_cocuk_say.py ETIKET_KLASORU CIKTI_CSV
"""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

COCUK_UST_YAS = 17
KERMANY_YAS = (1, 5)          # Kermany setindeki çocukların yaş aralığı
VARSAYILAN_AUC = 0.80         # güç hesabı için beklenen başarı
GUC_KATSAYISI = 2.8           # %5 anlamlılık (1,96) + %80 güç (0,84)
NIHAI_ETIKET_GRUBU = "Calculated"
YONLER = ("AP", "PA")

ESLESTIRME = "pneumonia-challenge-dataset-mappings_2018.json"
UZLASI = "pneumonia-challenge-annotations-adjudicated-kaggle_2018.json"
ILK_OKUMA = "pneumonia-challenge-annotations-original_2018.json"
NIH_TABLO = "Data_Entry_2017_v2020.csv"


def json_oku(yol):
    with open(yol, encoding="utf-8") as dosya:
        return json.load(dosya)


def goruntu_etiketleri(proje, grup_adi=None):
    """Her görüntü (SOPInstanceUID) için verilen etiket adlarının kümesi."""
    adlar = {
        etiket["id"]: etiket["name"].strip()
        for grup in proje["labelGroups"]
        if grup_adi is None or grup["name"] == grup_adi
        for etiket in grup["labels"]
    }
    sonuc = defaultdict(set)
    for veri_seti in proje["datasets"]:
        for kayit in veri_seti["annotations"]:
            sop, ad = kayit.get("SOPInstanceUID"), adlar.get(kayit["labelId"])
            if sop and ad:
                sonuc[sop].add(ad)
    return dict(sonuc)


def nih_tablosu(yol):
    with open(yol, encoding="utf-8", newline="") as dosya:
        return {
            satir["Image Index"]: {
                "hasta": satir["Patient ID"],
                "yas": int(satir["Patient Age"]),
                "yon": satir["View Position"],
                "nih": satir["Finding Labels"],
            }
            for satir in csv.DictReader(dosya)
        }


def nihai_sinif(etiketler):
    """1 = opasite, 0 = normal, None = kullanılmaz (normal değil ama opasite de yok)."""
    if "Lung Opacity" in etiketler:
        return 1
    return 0 if etiketler == {"Normal"} else None


def sukhanov_sinifi(etiketler, nih):
    """Sukhanov 2026 tanımı; yalnızca sayımımızı doğrulamak için."""
    if "Lung Opacity" in etiketler:
        return 1
    return 0 if nih == "No Finding" else None


def kayitlari_birlestir(klasor):
    nih = nih_tablosu(klasor / NIH_TABLO)
    uzlasi = goruntu_etiketleri(json_oku(klasor / UZLASI), NIHAI_ETIKET_GRUBU)
    ilk = goruntu_etiketleri(json_oku(klasor / ILK_OKUMA))
    return [
        {
            **nih[e["img_id"]],
            "goruntu": e["img_id"],
            "sinif": nihai_sinif(uzlasi.get(e["SOPInstanceUID"], set())),
            "sinif_sukhanov": (
                sukhanov_sinifi(ilk[e["SOPInstanceUID"]], nih[e["img_id"]]["nih"])
                if e["SOPInstanceUID"] in ilk else None
            ),
        }
        for e in json_oku(klasor / ESLESTIRME)
        if e["img_id"] in nih
    ]


def auc_varyansi(auc, pozitif, negatif):
    """Hanley-McNeil yaklaşımı."""
    q1, q2 = auc / (2 - auc), 2 * auc**2 / (1 + auc)
    pay = auc * (1 - auc) + (pozitif - 1) * (q1 - auc**2) + (negatif - 1) * (q2 - auc**2)
    return pay / (pozitif * negatif)


def yon_ici_varyans(sayim):
    """AP ve PA AUC'lerinin ortalamasının varyansı."""
    return sum(auc_varyansi(VARSAYILAN_AUC, sayim[y, 1], sayim[y, 0]) for y in YONLER) / len(YONLER) ** 2


def say(kayitlar, birim):
    """birim='goruntu' görüntü sayar; birim='hasta' tekrar eden hastayı bir kez sayar."""
    return Counter(anahtar[:2] for anahtar in {(k["yon"], k["sinif"], k[birim]) for k in kayitlar})


def main():
    klasor, cikti = Path(sys.argv[1]), Path(sys.argv[2])
    kayitlar = kayitlari_birlestir(klasor)
    print(f"Eşleşen görüntü: {len(kayitlar)}")

    dogrulama = Counter(k["sinif_sukhanov"] for k in kayitlar if k["yas"] <= COCUK_UST_YAS)
    print(f"Doğrulama (yayımlanan 379/298): {dogrulama[1]}/{dogrulama[0]}")

    kullanilan = [k for k in kayitlar if k["sinif"] is not None]
    gruplar = {
        "Çocuk 0-17": [k for k in kullanilan if k["yas"] <= COCUK_UST_YAS],
        "Çocuk 1-5": [k for k in kullanilan if KERMANY_YAS[0] <= k["yas"] <= KERMANY_YAS[1]],
        "Yetişkin 18+": [k for k in kullanilan if k["yas"] > COCUK_UST_YAS],
    }
    satirlar = [
        {"grup": ad, "birim": birim, "yon": yon, "opasite": sayim[yon, 1], "normal": sayim[yon, 0]}
        for ad, secilen in gruplar.items()
        for birim in ("goruntu", "hasta")
        for sayim in [say(secilen, birim)]
        for yon in YONLER
    ]
    for satir in satirlar:
        print(satir)

    for birim in ("goruntu", "hasta"):
        yetiskin = yon_ici_varyans(say(gruplar["Yetişkin 18+"], birim))
        for ad in ("Çocuk 0-17", "Çocuk 1-5"):
            cocuk = yon_ici_varyans(say(gruplar[ad], birim))
            print(f"{ad} [{birim}]: yakalanabilen en küçük yaş etkisi ~ "
                  f"{GUC_KATSAYISI * math.sqrt(cocuk + yetiskin):.3f} AUC")

    cikti.parent.mkdir(parents=True, exist_ok=True)
    with open(cikti, "w", encoding="utf-8-sig", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows(satirlar)


if __name__ == "__main__":
    main()

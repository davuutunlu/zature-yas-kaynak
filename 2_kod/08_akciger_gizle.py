"""Akciğer gizleme kontrolü: modeller akciğere mi bakıyor, kenardaki ipuçlarına mı?

Bu dosya sonuçlar görülmeden önce yazıldı. Eğitilmiş 10 model, yeniden eğitilmeden, aynı test
görüntülerinin değiştirilmiş hâllerinde çalıştırılır:

  tam            : değişiklik yok; eski tahminleri birebir vermeli (kodun sağlaması)
  akciger_gizli  : iki akciğeri çevreleyen kutu griye boyanır
  yalniz_akciger : tersi; kutunun dışı boyanır

Kutunun yeri ve boyu hastalıkla ilişkili olabilir (yoğunlaşmış akciğer maskeden taşar). Bu yüzden
"yalnızca kutuya bakan" bir tahminci de kurulur ve puanı kutu_puani.csv'ye yazılır;
10_gizleme_ozeti.py görüntüleri kutusu benzer olanlar arasında karşılaştırır.

Denenip elenen seçenek: gruptaki her görüntüde aynı sabit kutuyu boyamak. Akciğerlerin çoğunu
örtecek kutu görüntünün yalnızca %0-10'unu açıkta bıraktı, yani hiçbir şey ölçemezdi.
(Karar, gizleme sonuçlarına bakılmadan görünen paya göre verildi.)

Kullanım: python 08_akciger_gizle.py GRUPLAR_CSV VERI_KLASORU SONUC_KLASORU
Çıktı: SONUC_KLASORU/tahminler_<durum>/<model>_t<tohum>.csv  (06_degerlendir.py ile okunur)
       SONUC_KLASORU/kutu_ipucu.csv (grup özeti), SONUC_KLASORU/kutu_puani.csv (görüntü başına)
"""
import csv
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np
import torch
from scipy import ndimage
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, cross_val_predict

DOLGU = 114               # eğitimdeki ortalama gri (0,449 x 255); modele "boş" görünür
KENAR_PAYI = 0.05         # kutunun her yanına eklenen pay (görüntü kenarının oranı)
EN_AZ_PARCA = 0.01        # bundan küçük maske parçası leke sayılıp atılır (görüntü alanının oranı)
TEK_AKCIGER_ORANI = 0.75  # tek parça maskenin eni boyunun bu katından azsa öbür akciğer kaçmıştır
SABIT_YUZDELIK = 5        # yedek kutu, gruptaki kenarların %5 / %95'lik değerlerinden kurulur
KIRPMA = 16               # 05_egit.py 256'dan 224'e kırpar; görünen pay modelin gördüğü alanda ölçülür
DURUMLAR = ("tam", "akciger_gizli", "yalniz_akciger")
SAGLAMA_ESIGI = 1e-3
TOHUM = 2026
SINIFLAR = (("saglikli", 0), ("zaturre", 1))


def egitim_kodu():
    yol = Path(__file__).with_name("05_egit.py")
    tanim = importlib.util.spec_from_file_location("egit", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def akciger_kutusu(maske):
    """İki akciğeri çevreleyen paylı kutu (üst, sol, alt, sağ); güvenilmezse None."""
    parcalar, adet = ndimage.label(maske)
    buyukler = [p for p in range(1, adet + 1) if (parcalar == p).mean() >= EN_AZ_PARCA]
    if not buyukler:
        return None
    temiz = np.isin(parcalar, buyukler)
    satir, sutun = np.flatnonzero(temiz.any(1)), np.flatnonzero(temiz.any(0))
    ust, alt, sol, sag = satir[0], satir[-1] + 1, sutun[0], sutun[-1] + 1
    if len(buyukler) == 1 and (sag - sol) < TEK_AKCIGER_ORANI * (alt - ust):
        return None
    boy, en = maske.shape
    pay_d, pay_y = round(KENAR_PAYI * boy), round(KENAR_PAYI * en)
    return (max(0, int(ust) - pay_d), max(0, int(sol) - pay_y),
            min(boy, int(alt) + pay_d), min(en, int(sag) + pay_y))


def sabit_kutu(kutular):
    """Akciğeri güvenilir bulunamayan görüntüler için, gruptaki kutuların çoğunu örten yedek kutu."""
    dizi = np.array([k for k in kutular if k is not None])
    if len(dizi) == 0:
        raise ValueError("Grupta güvenilir akciğer kutusu yok")
    ust, sol = np.percentile(dizi[:, :2], SABIT_YUZDELIK, axis=0)
    alt, sag = np.percentile(dizi[:, 2:], 100 - SABIT_YUZDELIK, axis=0)
    return int(np.floor(ust)), int(np.floor(sol)), int(np.ceil(alt)), int(np.ceil(sag))


def boya(goruntu, kutu, icini):
    """Kutunun içi (icini=True) veya dışı griye boyanmış yeni kopya; asıl görüntü değişmez."""
    ust, sol, alt, sag = kutu
    yeni = goruntu.copy() if icini else np.full_like(goruntu, DOLGU)
    yeni[ust:alt, sol:sag] = DOLGU if icini else goruntu[ust:alt, sol:sag]
    return yeni


def gorunen_pay(kutu, boyut=256):
    """Kutu boyanınca modelin gördüğü 224x224 alanda açıkta kalan oran."""
    kapali = np.zeros((boyut, boyut), bool)
    kapali[kutu[0]:kutu[2], kutu[1]:kutu[3]] = True
    return 1 - kapali[KIRPMA:-KIRPMA, KIRPMA:-KIRPMA].mean()


def kutu_puanlari(kutular, sinif, hasta):
    """Yalnızca kutu koordinatlarıyla zatürre puanı (hasta bazında çapraz doğrulama)."""
    model = RandomForestClassifier(300, min_samples_leaf=10, random_state=TOHUM, n_jobs=4)
    return cross_val_predict(model, np.array(kutular), sinif, groups=hasta, cv=GroupKFold(5),
                             method="predict_proba")[:, 1]


def ipucu_hesapla(satirlar, kutular, bulundu):
    """(grup özeti, görüntü başına kutu puanı)"""
    grup, hasta = (np.array([s[a] for s in satirlar]) for a in ("grup", "hasta"))
    sinif = np.array([int(s["sinif"]) for s in satirlar])
    kutu, pay = np.array(kutular), np.array([gorunen_pay(k) for k in kutular])
    puan, ozet = np.empty(len(satirlar)), []
    for g in sorted(set(grup)):
        m = grup == g
        puan[m] = kutu_puanlari(kutu[m], sinif[m], hasta[m])
        ozet.append({"grup": g, "goruntu": int(m.sum()),
                     **{f"gorunen_pay_{ad}": round(float(pay[m & (sinif == s)].mean()), 3) for ad, s in SINIFLAR},
                     **{f"yedek_kutu_{ad}": int((~bulundu[m & (sinif == s)]).sum()) for ad, s in SINIFLAR}})
    return ozet, [{"dosya": s["dosya"], "grup": s["grup"], "gorunen_pay": round(float(v), 4), "kutu_puani": round(float(p), 6)}
                  for s, v, p in zip(satirlar, pay, puan, strict=True)]


def tablo_yaz(yol, satirlar, kodlama="utf-8-sig"):
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding=kodlama, newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows(satirlar)


def tahmin_yaz(yol, satirlar, olasiliklar):
    alanlar = ("dosya", "kaynak", "grup", "hasta", "yon", "sinif")
    tablo_yaz(yol, [{**{a: s[a] for a in alanlar}, "olasilik": f"{p:.6f}"}
                    for s, p in zip(satirlar, olasiliklar, strict=True)], kodlama="utf-8")


def saglama(eski_yol, satirlar, olasiliklar):
    """Değiştirilmemiş görüntüde eski tahminler çıkmalı; çıkmazsa sonraki sayılar güvenilmez."""
    with open(eski_yol, encoding="utf-8", newline="") as dosya:
        eski = list(csv.DictReader(dosya))
    if [s["dosya"] for s in eski] != [s["dosya"] for s in satirlar]:
        raise ValueError(f"{eski_yol.name}: satır sırası uyuşmuyor")
    fark = float(np.abs(np.array([float(s["olasilik"]) for s in eski]) - olasiliklar).max())
    if fark > SAGLAMA_ESIGI:
        raise ValueError(f"{eski_yol.name}: eski tahminden sapma {fark:.4f}")
    return fark


def maskeleri_oku(veri, test):
    kayit = np.load(veri / "akciger_maske.npz")
    if not np.array_equal(test, kayit["sira"]):
        raise ValueError("Maskeler test grubuyla uyuşmuyor; 07_akciger_bul.py'yi yeniden çalıştır")
    return np.unpackbits(kayit["maske"], axis=-1).astype(bool)


def modelleri_calistir(egit, veri, sonuc, satirlar, goruntuler):
    cihaz = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    hepsi, bas = np.arange(len(satirlar)), time.perf_counter()
    for yol in sorted((veri / "modeller").glob("*_t*.pt")):
        model = egit.model_kur().to(cihaz)
        model.load_state_dict(torch.load(yol, map_location=cihaz, weights_only=True))
        tahmin = {d: egit.tahmin_et(model, goruntuler[d], hepsi, cihaz) for d in DURUMLAR}
        fark = saglama(sonuc / "tahminler" / f"{yol.stem}.csv", satirlar, tahmin["tam"])
        for durum in DURUMLAR[1:]:
            tahmin_yaz(sonuc / f"tahminler_{durum}" / f"{yol.stem}.csv", satirlar, tahmin[durum])
        print(f"  {yol.stem}: sağlama farkı {fark:.6f}, {time.perf_counter() - bas:.0f} sn", flush=True)


def main():
    gruplar, veri, sonuc = (Path(d) for d in sys.argv[1:4])
    with open(gruplar, encoding="utf-8", newline="") as dosya:
        tum_satirlar = list(csv.DictReader(dosya))
    test = np.array([i for i, s in enumerate(tum_satirlar) if s["bolum"] == "test"])
    satirlar = [tum_satirlar[i] for i in test]

    ham = [akciger_kutusu(m) for m in maskeleri_oku(veri, test)]
    grup_adlari = [s["grup"] for s in satirlar]
    sabitler = {g: sabit_kutu([k for k, ad in zip(ham, grup_adlari) if ad == g]) for g in sorted(set(grup_adlari))}
    bulundu = np.array([k is not None for k in ham])
    kutular = [k if k is not None else sabitler[g] for k, g in zip(ham, grup_adlari)]
    ipucu, kutu_puani = ipucu_hesapla(satirlar, kutular, bulundu)
    tablo_yaz(sonuc / "kutu_ipucu.csv", ipucu)
    tablo_yaz(sonuc / "kutu_puani.csv", kutu_puani)
    for s in ipucu:
        print(s, flush=True)

    asil = np.load(veri / "onbellek_256.npy", mmap_mode="r")[test]
    goruntuler = {
        "tam": asil,
        "akciger_gizli": np.stack([boya(x, k, True) for x, k in zip(asil, kutular)]),
        "yalniz_akciger": np.stack([boya(x, k, False) for x, k in zip(asil, kutular)]),
    }
    modelleri_calistir(egitim_kodu(), veri, sonuc, satirlar, goruntuler)


if __name__ == "__main__":
    main()

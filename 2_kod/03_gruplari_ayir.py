"""Görüntüleri eğitim, doğrulama ve test gruplarına ayırır; sonucu tek bir CSV'ye yazar.

Kurallar:
  1. Aynı hasta iki farklı bölümde bulunamaz.
  2. Hem çocukken hem yetişkinken görüntüsü olan hastanın yetişkin görüntüleri kullanılmaz.
  3. Yetişkin modeli, çocuk modeliyle aynı sayıda ve aynı oranda görüntüyle eğitilir.
     Böylece aradaki fark "biri daha çok veri gördü" diye açıklanamaz.
  4. Eğitimdeki, testte de bulunan birebir aynı görüntüler atılır.

Kullanım: python 03_gruplari_ayir.py VERI_KLASORU CIKTI_CSV
"""
import csv
import hashlib
import importlib.util
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

TOHUM = 2026
DOGRULAMA_ORANI = 0.10
YETISKIN_PAYLARI = {"egitim": 0.62, "dogrulama": 0.10}    # kalan hastalar test
ERGEN_ALT_YAS = 13
ALANLAR = ["dosya", "kaynak", "bolum", "grup", "hasta", "sinif", "yas", "yon"]


def sayim_modulu():
    yol = Path(__file__).with_name("01_rsna_cocuk_say.py")
    tanim = importlib.util.spec_from_file_location("sayim", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


def kermany_hastasi(ad):
    """person123_bacteria_4.jpeg -> Z-person123 ; NORMAL2-IM-1427-0001.jpeg -> N-NORMAL2-IM-1427"""
    zaturre = re.match(r"(person\d+)_", ad)
    if zaturre:
        return f"Z-{zaturre.group(1)}"
    normal = re.match(r"((?:NORMAL2-)?IM-\d+)", ad)
    if normal:
        return f"N-{normal.group(1)}"
    raise ValueError(f"Hasta numarası okunamadı: {ad}")


def kermany_oku(parquet_klasoru, goruntu_klasoru):
    """Parquet içindeki görüntüleri dosyaya çıkarır ve kayıtlarını döndürür."""
    goruntu_klasoru.mkdir(parents=True, exist_ok=True)
    kayitlar = []
    for yol in sorted(parquet_klasoru.glob("*.parquet")):
        asil_bolum = yol.name.split("-")[0]
        for parti in pq.ParquetFile(yol).iter_batches(batch_size=64):
            for satir in parti.to_pylist():
                ad, veri = Path(satir["image"]["path"]).name, satir["image"]["bytes"]
                hedef = goruntu_klasoru / f"{asil_bolum}_{ad}"
                if not hedef.exists() or hedef.stat().st_size != len(veri):
                    hedef.write_bytes(veri)
                kayitlar.append({
                    "dosya": hedef.name, "kaynak": "kermany", "asil": asil_bolum, "grup": "kermany_1_5",
                    "hasta": f"{asil_bolum}-{kermany_hastasi(ad)}", "sinif": satir["label"],
                    "yas": "", "yon": "", "ozet": hashlib.sha256(veri).hexdigest(),
                })
    return kayitlar


def tekrarlari_at(kayitlar):
    """Birebir aynı görüntüden bir tane bırakır; test kopyası varsa testtekini tutar."""
    sirali = sorted(kayitlar, key=lambda k: (k["asil"] != "test", k["dosya"]))
    ilkler = {}
    for kayit in sirali:
        ilkler.setdefault(kayit["ozet"], kayit)
    return list(ilkler.values())


def hastalara_gore(kayitlar):
    gruplar = defaultdict(list)
    for kayit in kayitlar:
        gruplar[kayit["hasta"]].append(kayit)
    return dict(gruplar)


def karistir(ogeler, zar):
    return zar.sample(sorted(ogeler), len(ogeler))


def kermany_ayir(kayitlar, zar):
    test = [{**k, "bolum": "test"} for k in kayitlar if k["asil"] == "test"]
    kalan = [k for k in kayitlar if k["asil"] == "train"]
    dogrulama_hastalari = set()
    for sinif in (0, 1):
        hastalar = karistir({k["hasta"] for k in kalan if k["sinif"] == sinif}, zar)
        dogrulama_hastalari |= set(hastalar[:round(len(hastalar) * DOGRULAMA_ORANI)])
    return test + [
        {**k, "bolum": "dogrulama" if k["hasta"] in dogrulama_hastalari else "egitim"} for k in kalan
    ]


def yetiskin_ayir(kayitlar, hedefler, zar):
    """hedefler: {(bolum, sinif): görüntü sayısı}. Hastalar bölünür, sonra sayılar eşitlenir."""
    hastalar = hastalara_gore(kayitlar)
    sira = karistir(hastalar, zar)
    sinir1 = round(len(sira) * YETISKIN_PAYLARI["egitim"])
    sinir2 = sinir1 + round(len(sira) * YETISKIN_PAYLARI["dogrulama"])
    havuzlar = {"egitim": sira[:sinir1], "dogrulama": sira[sinir1:sinir2]}
    secilen = [{**k, "bolum": "test"} for h in sira[sinir2:] for k in hastalar[h]]
    for bolum, havuz in havuzlar.items():
        for sinif in (0, 1):
            adaylar = [k for h in havuz for k in hastalar[h] if k["sinif"] == sinif]
            hedef = hedefler[bolum, sinif]
            if len(adaylar) < hedef:
                raise ValueError(f"{bolum} için yeterli yetişkin yok: {len(adaylar)} < {hedef}")
            secilen = secilen + [{**k, "bolum": bolum} for k in zar.sample(adaylar, hedef)]
    return secilen


def rsna_oku(etiket_klasoru):
    def grup(yas):
        if yas > 17:
            return "rsna_yetiskin"
        return "rsna_13_17" if yas >= ERGEN_ALT_YAS else "rsna_0_12"

    return [
        {"dosya": k["goruntu"], "kaynak": "rsna", "grup": grup(k["yas"]), "hasta": k["hasta"],
         "sinif": k["sinif"], "yas": k["yas"], "yon": k["yon"]}
        for k in sayim_modulu().kayitlari_birlestir(etiket_klasoru) if k["sinif"] is not None
    ]


def denetle(kayitlar):
    """Kurallar bozulmuşsa durur."""
    bolumler = defaultdict(set)
    for k in kayitlar:
        bolumler[k["kaynak"], k["hasta"]].add(k["bolum"])
    cakisan = [h for h, b in bolumler.items() if len(b) > 1]
    if cakisan:
        raise AssertionError(f"{len(cakisan)} hasta birden çok bölümde: {cakisan[:5]}")
    sayim = Counter((k["bolum"], k["kaynak"], k["sinif"]) for k in kayitlar)
    for bolum in ("egitim", "dogrulama"):
        for sinif in (0, 1):
            if sayim[bolum, "kermany", sinif] != sayim[bolum, "rsna", sinif]:
                raise AssertionError(f"{bolum}/{sinif}: iki modelin veri sayısı eşit değil")
    if any(k["bolum"] != "test" for k in kayitlar if k["grup"] in ("rsna_13_17", "rsna_0_12")):
        raise AssertionError("RSNA çocukları yalnızca testte olmalı")
    if len({(k["kaynak"], k["dosya"]) for k in kayitlar}) != len(kayitlar):
        raise AssertionError("Aynı dosya iki kez yazılmış")


def main():
    veri, cikti = Path(sys.argv[1]), Path(sys.argv[2])
    zar = random.Random(TOHUM)

    ham = kermany_oku(veri / "kermany_parquet", veri / "kermany_goruntuler")
    temiz = tekrarlari_at(ham)
    print(f"Kermany: {len(ham)} görüntü, {len(ham) - len(temiz)} birebir tekrar atıldı")
    cocuk_modeli = kermany_ayir(temiz, zar)

    rsna = rsna_oku(veri / "etiketler")
    cocuklar = [{**k, "bolum": "test"} for k in rsna if k["grup"] != "rsna_yetiskin"]
    cocuk_hastalari = {k["hasta"] for k in cocuklar}
    yetiskinler = [k for k in rsna if k["grup"] == "rsna_yetiskin" and k["hasta"] not in cocuk_hastalari]
    hedefler = Counter((k["bolum"], k["sinif"]) for k in cocuk_modeli if k["bolum"] != "test")

    kayitlar = cocuk_modeli + cocuklar + yetiskin_ayir(yetiskinler, hedefler, zar)
    denetle(kayitlar)

    cikti.parent.mkdir(parents=True, exist_ok=True)
    with open(cikti, "w", encoding="utf-8", newline="") as dosya:
        yazici = csv.DictWriter(dosya, fieldnames=ALANLAR, extrasaction="ignore")
        yazici.writeheader()
        yazici.writerows(sorted(kayitlar, key=lambda k: (k["kaynak"], k["bolum"], k["dosya"])))

    print(f"{'bölüm':<10}{'grup':<15}{'görüntü':>8}{'hasta':>7}{'zatürre':>9}{'normal':>8}")
    for bolum, grup in sorted({(k["bolum"], k["grup"]) for k in kayitlar}):
        secilen = [k for k in kayitlar if (k["bolum"], k["grup"]) == (bolum, grup)]
        pozitif = sum(k["sinif"] for k in secilen)
        print(f"{bolum:<10}{grup:<15}{len(secilen):>8}{len({k['hasta'] for k in secilen}):>7}"
              f"{pozitif:>9}{len(secilen) - pozitif:>8}")
    print("Denetim geçti: hasta çakışması yok, eğitim sayıları eşit.")


if __name__ == "__main__":
    main()

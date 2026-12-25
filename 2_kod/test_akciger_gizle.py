"""08, 09 ve 10'daki hesapları sınar. Kullanım: python test_akciger_gizle.py"""
import importlib.util
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score


def _al(ad):
    tanim = importlib.util.spec_from_file_location(ad[:-3], Path(__file__).with_name(ad))
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


gizle, boyut, ozet = _al("08_akciger_gizle.py"), _al("09_boyut_kontrolu.py"), _al("10_gizleme_ozeti.py")


def _maske(*kutular):
    maske = np.zeros((256, 256), bool)
    for ust, sol, alt, sag in kutular:
        maske[ust:alt, sol:sag] = True
    return maske


def test_kutu_iki_akcigeri_payla_cevreler():
    assert gizle.akciger_kutusu(_maske((60, 50, 200, 110), (70, 140, 190, 210))) == (47, 37, 213, 223)


def test_kutu_goruntu_disina_tasmaz():
    assert gizle.akciger_kutusu(_maske((0, 5, 256, 250))) == (0, 0, 256, 256)


def test_kucuk_leke_kutuyu_buyutmez():
    assert gizle.akciger_kutusu(_maske((60, 50, 200, 110), (70, 140, 190, 210), (250, 0, 256, 6))) == (47, 37, 213, 223)


def test_tek_akciger_veya_bos_maske_guvenilmez():
    assert gizle.akciger_kutusu(_maske((60, 50, 200, 110))) is None
    assert gizle.akciger_kutusu(_maske()) is None


def test_sabit_kutu_bulunamayanlari_atlar():
    assert gizle.sabit_kutu([(10, 20, 200, 210), None, (10, 20, 200, 210)]) == (10, 20, 200, 210)


def test_boyama_dogru_yeri_kapatir_ve_asli_degistirmez():
    asil = np.random.default_rng(0).integers(0, 100, (256, 256), dtype=np.uint8)
    yedek, kutu, ic = asil.copy(), (40, 30, 200, 220), _maske((40, 30, 200, 220))
    gizli, yalniz = gizle.boya(asil, kutu, True), gizle.boya(asil, kutu, False)
    assert (gizli[ic] == gizle.DOLGU).all() and (gizli[~ic] == asil[~ic]).all()
    assert (yalniz[~ic] == gizle.DOLGU).all() and (yalniz[ic] == asil[ic]).all()
    assert (asil == yedek).all()


def test_gorunen_pay_modelin_gordugu_alanda_olculur():
    assert gizle.gorunen_pay((16, 16, 240, 240)) == 0
    assert gizle.gorunen_pay((16, 16, 128, 240)) == 0.5


def test_cift_auc_sklearn_ile_ayni():
    zar = np.random.default_rng(1)
    sinif, puan = zar.integers(0, 2, 200), zar.integers(0, 20, 200) / 20
    kazanma = boyut.cift_kazanma(sinif, [puan])
    deger, alt, ust = boyut.auc_ve_aralik(kazanma, np.ones_like(kazanma), sinif, np.arange(200))
    assert abs(deger - roc_auc_score(sinif, puan)) < 1e-4 and alt < deger < ust


def test_benzer_kutu_karsilastirmasi_kutu_ipucunu_siler():
    zar = np.random.default_rng(2)
    kutu, yon = zar.random(4000), np.array(["AP", "PA"])[zar.integers(0, 2, 4000)]
    sinif = (zar.random(4000) < kutu).astype(int)          # hastalık yalnızca kutuya bağlı
    ayni_yon = ozet.ayni(yon, sinif)
    benzer = ayni_yon & ozet.ayni(ozet.dilimle(kutu, yon), sinif)
    kazanma = boyut.cift_kazanma(sinif, [kutu])
    auc = [(kazanma * c).sum() / c.sum() for c in (ayni_yon, benzer)]
    assert auc[0] > 0.8 and auc[1] < 0.57                  # kuramsal değerler: 0,83 ve 0,55


if __name__ == "__main__":
    testler = [(ad, f) for ad, f in list(globals().items()) if ad.startswith("test_")]
    for ad, f in testler:
        f()
    print(f"{len(testler)} sınama geçti")

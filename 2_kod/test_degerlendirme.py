"""06 ve 12'deki ölçüleri sınar: AUC, çekim yönü ortalaması, eşik seçimi, duyarlılık ve özgüllük."""
import numpy as np
import pytest
from sklearn.metrics import roc_auc_score

from ortak import kod_yukle

degerlendir, esik = kod_yukle("06_degerlendir.py"), kod_yukle("12_esik.py")


def _grup(sinif, puan, yon=None, hasta=None):
    n = len(sinif)
    return {"sinif": np.array(sinif), "yon": np.array(yon or [""] * n),
            "hasta": np.arange(n) if hasta is None else np.array(hasta), "puan": {"m": np.array([puan], float)}}


def test_auc_sklearn_ile_ayni():
    zar = np.random.default_rng(0)
    sinif, puan = zar.integers(0, 2, 300), zar.integers(0, 25, 300) / 25      # eşit puanlar da var
    assert degerlendir.auc(sinif, puan, np.ones(300)) == pytest.approx(roc_auc_score(sinif, puan))


def test_agirlikli_auc_goruntuyu_cogaltmakla_ayni():
    zar = np.random.default_rng(1)
    sinif, puan, kat = zar.integers(0, 2, 100), zar.random(100), zar.integers(0, 4, 100)
    beklenen = roc_auc_score(np.repeat(sinif, kat), np.repeat(puan, kat))
    assert degerlendir.auc(sinif, puan, kat.astype(float)) == pytest.approx(beklenen)


def test_tek_sinif_kalinca_auc_tanimsiz():
    assert np.isnan(degerlendir.auc(np.ones(5, int), np.arange(5.0), np.ones(5)))


def test_yalnizca_cekim_yonunu_taniyan_model_puan_alamaz():
    yon = ["AP"] * 100 + ["PA"] * 100
    sinif = [1] * 90 + [0] * 10 + [1] * 10 + [0] * 90          # hastaların çoğu AP
    puan = [1.0 if y == "AP" else 0.0 for y in yon]            # model yalnızca yönü biliyor
    g = _grup(sinif, puan, yon)
    assert roc_auc_score(sinif, puan) == pytest.approx(0.9)
    assert degerlendir.grup_auc(g, "m", np.ones(200))[0] == pytest.approx(0.5)


def test_esik_hastalarin_yuzde_doksanini_yakalar():
    puan = np.arange(1, 11) / 10
    assert esik.esik_sec(np.ones(10, int), puan) == 0.2        # 0,2 ve üstü: 10 hastanın 9'u
    assert esik.esik_sec(np.ones(11, int), np.arange(1.0, 12.0)) == 2   # 9,9 yukarı yuvarlanır: 11 hastanın 10'u


def test_esik_saglikli_puanlarindan_etkilenmez():
    hasta_puani = np.arange(1, 11) / 10
    sinif, puan = np.r_[np.ones(10, int), np.zeros(4, int)], np.r_[hasta_puani, [0.95, 0.5, 0.0, 0.99]]
    assert esik.esik_sec(sinif, puan) == 0.2


def test_hasta_yoksa_esik_secilemez():
    with pytest.raises(ValueError):
        esik.esik_sec(np.zeros(5, int), np.arange(5.0))


def test_duyarlilik_ve_ozgulluk_elle_hesapla_ayni():
    g = _grup([1, 1, 1, 1, 0, 0], [0.9, 0.8, 0.5, 0.1, 0.5, 0.2])
    oran = esik.oranlar(g, "m", [0.5], np.ones((1, 6)), yone_gore=False)
    assert oran["duyarlılık"][0] == pytest.approx(3 / 4) and oran["özgüllük"][0] == pytest.approx(1 / 2)


def test_cekim_yonu_ortalamasi_kalabalik_yone_kaymaz():
    g = _grup([1, 1, 1, 1, 0, 0], [0.9, 0.9, 0.9, 0.1, 0.1, 0.1], ["AP", "AP", "AP", "PA", "AP", "PA"])
    agirlik = np.ones((1, 6))
    assert esik.oranlar(g, "m", [0.5], agirlik, yone_gore=False)["duyarlılık"][0] == pytest.approx(0.75)
    assert esik.oranlar(g, "m", [0.5], agirlik, yone_gore=True)["duyarlılık"][0] == pytest.approx(0.5)


def test_ornekleme_ayni_hastanin_goruntulerini_birlikte_secer():
    g = _grup([1, 1, 0], [0.9, 0.1, 0.1], hasta=[0, 0, 1])
    oran = esik.oranlar(g, "m", [0.5], np.array([[3.0, 1.0]]), yone_gore=False)
    assert oran["duyarlılık"][0] == pytest.approx(0.5) and oran["özgüllük"][0] == pytest.approx(1.0)

"""README'lerdeki sayıların sonuç dosyalarıyla, veri ayrımının da kurallarla tuttuğunu sınar."""
import csv
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from ortak import kod_yukle

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "3_sonuclar"
GRUPLAR = ("rsna_yetiskin", "rsna_13_17", "rsna_0_12", "kermany_1_5")
COCUKLAR = ("rsna_13_17", "rsna_0_12")
DILLER = {
    "README.tr.md": {
        "virgul": True, "yetiskin": "Yetişkin", "cocuk": "Çocuk", "model": "{} modeli",
        "fark": "İkisinin farkı", "kacan": "{} modeli, kaçırılan", "alarm": "{} modeli, yanlış alarm",
        "gruplar": ("RSNA yetişkin", "13-17", "0-12"), "boyut": "Yalnızca en ve boy",
    },
    "README.md": {
        "virgul": False, "yetiskin": "Adult", "cocuk": "Child", "model": "{} model",
        "fark": "Difference between the two", "kacan": "{} model, missed", "alarm": "{} model, false alarms",
        "gruplar": ("RSNA adults", "13-17", "0-12"), "boyut": "Width and height only",
    },
}


def tablo(ad, **kosullar):
    with open(SONUC / ad, encoding="utf-8-sig", newline="") as dosya:
        return [s for s in csv.DictReader(dosya) if all(s[a] == d for a, d in kosullar.items())]


def tek(ad, **kosullar):
    satirlar = tablo(ad, **kosullar)
    assert len(satirlar) == 1, (ad, kosullar)
    return satirlar[0]


def yuvarla(deger, basamak):
    return str(Decimal(deger).quantize(Decimal(1).scaleb(-basamak), ROUND_HALF_UP))


def aralikli(s, alan="deger", ayrac="-"):
    return f"{yuvarla(s[alan], 3)} [{yuvarla(s['ga_alt'], 3)}{ayrac}{yuvarla(s['ga_ust'], 3)}]"


def hata(s):
    """Duyarlılık veya özgüllükten yüzde hata; aralığın uçları yer değiştirir."""
    orta, alt, ust = (yuvarla(100 * (1 - Decimal(s[a])), 0) for a in ("deger", "ga_ust", "ga_alt"))
    return f"{orta} [{alt}-{ust}]"


def veri_satirlari():
    """Veri tablosunun sayıları: eğitim | doğrulama | test. RSNA çocukları yalnızca testte."""
    sayim = Counter((s["grup"], s["bolum"]) for s in tablo("gruplar.csv"))
    return [f"| {' | '.join(f'{sayim[g, b]:,}' if sayim[g, b] else '–' for b in ('egitim', 'dogrulama', 'test'))} |"
            for g in GRUPLAR]


def beklenen_satirlar(dil):
    satirlar = []
    for m in ("yetiskin", "cocuk"):
        ad = dil["model"].format(dil[m])
        satirlar.append([f"**{ad}**", *(aralikli(tek("ana_sonuc.csv", olcu="AUC", model=m, grup=g)) for g in GRUPLAR)])
        satirlar.append([ad, *(aralikli(tek("ana_sonuc.csv", olcu="yaş farkı", model=m, grup=g), ayrac=", ")
                               for g in COCUKLAR)])
        for olcu, etiket in (("duyarlılık", "kacan"), ("özgüllük", "alarm")):
            satirlar.append([dil[etiket].format(dil[m]), *(hata(tek("esik_sonuc.csv", olcu=olcu, model=m, grup=g,
                                                                    karsilastirma="tüm görüntüler")) for g in GRUPLAR)])
        for g, grup_adi in zip(GRUPLAR[:3], dil["gruplar"], strict=True):
            d = {s["durum"]: s for s in tablo("gizleme_ozeti.csv", model=m, grup=g, karsilastirma="aynı yön, benzer kutu")}
            satirlar.append([dil[m], grup_adi, yuvarla(d["tam"]["auc"], 3), aralikli(d["akciger_gizli"], "auc"),
                             yuvarla(d["yalniz_akciger"]["auc"], 3)])
    satirlar.append([dil["fark"], *(aralikli(tek("ana_sonuc.csv", olcu="yabancılık payı", grup=g), ayrac=", ")
                                    for g in COCUKLAR)])
    for tahminci, ad in (("en ve boy", dil["boyut"]), ("cocuk modeli", dil["model"].format(dil["cocuk"])),
                         ("yetiskin modeli", dil["model"].format(dil["yetiskin"]))):
        satirlar.append([ad, *(aralikli(tek("boyut_kontrolu.csv", tahminci=tahminci, karsilastirma=k), "auc")
                               for k in ("bütün çiftler", "yalnızca benzer boyutlular"))])
    return satirlar


@pytest.mark.parametrize("dosya", DILLER)
def test_readme_tablolari_sonuc_dosyalariyla_ayni(dosya):
    dil, metin = DILLER[dosya], (KOK / dosya).read_text(encoding="utf-8")
    satirlar = [f"| {' | '.join(s)} |" for s in beklenen_satirlar(dil)]
    veri = veri_satirlari()
    if dil["virgul"]:
        satirlar, veri = [s.replace(".", ",") for s in satirlar], [s.replace(",", ".") for s in veri]
    satirlar += veri
    eksik = [s for s in satirlar if s not in metin]
    assert not eksik, f"{dosya} içinde bulunamayan satırlar:\n" + "\n".join(eksik)


def test_hasta_iki_bolumde_yer_almaz_ve_egitim_sayilari_esit():
    ayir = kod_yukle("03_gruplari_ayir.py")
    ayir.denetle(tablo("gruplar.csv"))


def test_denetim_hasta_cakismasini_yakalar():
    ayir = kod_yukle("03_gruplari_ayir.py")
    ortak = {"kaynak": "rsna", "hasta": "1", "grup": "rsna_yetiskin", "sinif": 1}
    with pytest.raises(AssertionError, match="birden çok bölümde"):
        ayir.denetle([{**ortak, "dosya": "a.png", "bolum": "egitim"}, {**ortak, "dosya": "b.png", "bolum": "test"}])

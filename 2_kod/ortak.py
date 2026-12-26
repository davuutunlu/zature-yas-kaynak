"""Birden çok adımın kullandığı küçük yardımcı."""
import importlib.util
from pathlib import Path


def kod_yukle(dosya_adi):
    """Adı rakamla başlayan bir adımı (örneğin 05_egit.py) modül olarak yükler; import bunu yapamaz."""
    yol = Path(__file__).with_name(dosya_adi)
    tanim = importlib.util.spec_from_file_location(yol.stem, yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul

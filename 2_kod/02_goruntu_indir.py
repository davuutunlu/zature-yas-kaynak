"""Yalnızca kullanacağımız NIH göğüs röntgenlerini indirir (hesap veya sözleşme gerekmez).

NIH seti 12 büyük zip dosyasıdır (~45 GB). Hepsini indirmek yerine her zip'in içindekiler
listesini okur, sonra sadece RSNA'da "opasite" veya "normal" etiketi alan görüntüleri çeker.
Yarıda kalırsa tekrar çalıştır: inen dosyaları atlar.

Kullanım: python -I 02_goruntu_indir.py ETIKET_KLASORU GORUNTU_KLASORU [EN_FAZLA]
"""
import importlib.util
import io
import struct
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ZIP_ADRESI = ("https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/"
              "resolve/main/data/images/images_{:03d}.zip")
ZIP_SAYISI = 12
ISCI_SAYISI = 8
DENEME_SAYISI = 4
ZAMAN_ASIMI = 60
YEREL_BASLIK = 30             # zip yerel dosya başlığının sabit uzunluğu
BASLIK_PAYI = 1024            # dosya adı ve ek alanlar için pay
PNG_IMZASI = b"\x89PNG"
KULLANICI = {"User-Agent": "acik-veri-indirici/1.0"}


def sayim_modulu():
    yol = Path(__file__).with_name("01_rsna_cocuk_say.py")
    tanim = importlib.util.spec_from_file_location("sayim", yol)
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul


class UzakZip:
    """Uzaktaki zip'in istenen baytlarını okur; yönlendirilen adresi saklar, süresi dolunca yeniler."""

    def __init__(self, adres):
        self.adres = adres
        self._kilit = threading.Lock()
        self._gercek = None

    def _coz(self):
        istek = urllib.request.Request(self.adres, headers={**KULLANICI, "Range": "bytes=0-0"})
        with urllib.request.urlopen(istek, timeout=ZAMAN_ASIMI) as yanit:
            return yanit.geturl(), int(yanit.headers["Content-Range"].split("/")[-1])

    def baglan(self):
        with self._kilit:
            if self._gercek is None:
                self._gercek = self._coz()
            return self._gercek

    def oku(self, bas, son):
        for deneme in range(1, DENEME_SAYISI + 1):
            adres, _ = self.baglan()
            try:
                istek = urllib.request.Request(adres, headers={**KULLANICI, "Range": f"bytes={bas}-{son}"})
                with urllib.request.urlopen(istek, timeout=ZAMAN_ASIMI) as yanit:
                    if yanit.status != 206:
                        raise OSError(f"Sunucu parça göndermedi (durum {yanit.status})")
                    return yanit.read()
            except (urllib.error.URLError, OSError):
                if deneme == DENEME_SAYISI:
                    raise
                with self._kilit:
                    self._gercek = None
                time.sleep(2 ** deneme)

    def icindekiler(self):
        """Zip'in sonundaki dizini okuyup {dosya adı: ZipInfo} döndürür."""
        _, boyut = self.baglan()
        for kuyruk in (4 * 1024**2, 32 * 1024**2):
            bas = max(boyut - kuyruk, 0)
            try:
                with zipfile.ZipFile(KuyrukDosyasi(self.oku(bas, boyut - 1), bas)) as arsiv:
                    return {Path(b.filename).name: b for b in arsiv.infolist() if not b.is_dir()}
            except (zipfile.BadZipFile, ValueError):
                continue
        raise OSError(f"Zip dizini okunamadı: {self.adres}")


class KuyrukDosyasi(io.BytesIO):
    """Dosyanın yalnızca sonu elimizdeyken zipfile'a gerçek konumları gösterir."""

    def __init__(self, veri, kayma):
        super().__init__(veri)
        self._kayma = kayma

    def seek(self, konum, nereden=0):
        if nereden == 0:
            if konum < self._kayma:
                raise ValueError("İstenen bölüm indirilen kuyruğun dışında")
            konum -= self._kayma
        return super().seek(konum, nereden) + self._kayma

    def tell(self):
        return super().tell() + self._kayma


def goruntuyu_cikar(uzak, bilgi):
    ham = uzak.oku(bilgi.header_offset, bilgi.header_offset + YEREL_BASLIK + BASLIK_PAYI + bilgi.compress_size)
    ad_uz, ek_uz = struct.unpack("<HH", ham[26:YEREL_BASLIK])
    bas = YEREL_BASLIK + ad_uz + ek_uz
    parca = ham[bas:bas + bilgi.compress_size]
    veri = zlib.decompress(parca, -15) if bilgi.compress_type == zipfile.ZIP_DEFLATED else parca
    if zlib.crc32(veri) != bilgi.CRC or not veri.startswith(PNG_IMZASI):
        raise OSError("Dosya bozuk indi")
    return veri


def indir(is_):
    uzak, bilgi, hedef = is_
    try:
        veri = goruntuyu_cikar(uzak, bilgi)
        gecici = hedef.with_suffix(".parca")
        gecici.write_bytes(veri)
        gecici.replace(hedef)
        return None
    except (OSError, zlib.error, struct.error) as hata:
        return f"{hedef.name}: {hata}"


def main():
    etiketler, klasor = Path(sys.argv[1]), Path(sys.argv[2])
    sinir = int(sys.argv[3]) if len(sys.argv) > 3 else None
    klasor.mkdir(parents=True, exist_ok=True)

    istenen = sorted(k["goruntu"] for k in sayim_modulu().kayitlari_birlestir(etiketler)
                     if k["sinif"] is not None)[:sinir]
    eksik = [ad for ad in istenen if not (klasor / ad).exists()]
    print(f"İstenen {len(istenen)}, zaten var {len(istenen) - len(eksik)}, inecek {len(eksik)}", flush=True)

    uzaklar = [UzakZip(ZIP_ADRESI.format(n)) for n in range(1, ZIP_SAYISI + 1)]
    with ThreadPoolExecutor(ISCI_SAYISI) as havuz:
        dizin = {ad: (uzak, bilgi)
                 for uzak, icerik in zip(uzaklar, havuz.map(UzakZip.icindekiler, uzaklar))
                 for ad, bilgi in icerik.items()}
        bulunan = [ad for ad in eksik if ad in dizin]
        toplam_mb = sum(dizin[ad][1].compress_size for ad in bulunan) / 1024**2
        print(f"Zip dizinlerinde {len(dizin)} dosya; bulunamayan {len(eksik) - len(bulunan)}; "
              f"inecek boyut {toplam_mb:.0f} MB", flush=True)
        hatalar = []
        for sira, hata in enumerate(havuz.map(indir, ((*dizin[ad], klasor / ad) for ad in bulunan)), 1):
            if hata:
                hatalar = [*hatalar, hata]
            if sira % 1000 == 0:
                print(f"{sira}/{len(bulunan)} (hata {len(hatalar)})", flush=True)
    print(f"Bitti. İnen {len(bulunan) - len(hatalar)}, hata {len(hatalar)}")
    print("\n".join(hatalar[:20]))
    sys.exit(1 if hatalar or len(bulunan) < len(eksik) else 0)


if __name__ == "__main__":
    main()

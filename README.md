# Zatürre modelleri çocuklarda neden daha kötü?

Göğüs röntgeninden zatürre bulan modeller, eğitildikleri gruptan farklı yaştaki hastalarda başarı kaybediyor. Bu projede kaybın ne kadarının **yaştan**, ne kadarının **veri kaynağından** (hastane, cihaz, etiketleme) geldiğine baktım.

Çoğu çalışma çocuk ve yetişkin verisini farklı hastanelerden alıyor, bu yüzden iki etki birbirine karışıyor. Burada RSNA setindeki aynı hastanenin çocuk ve yetişkinleri ara basamak olarak kullanıldı. İlgili çalışmalar: [literatür taraması](1_literatur/LITERATUR_TARAMASI.md).

> Bu bir öğrenme ve araştırma projesidir. Tıbbi amaçla kullanılamaz.

## Kısa sonuç

1. **İki model de küçük çocuklarda benzer miktarda düşüyor.** 0-12 yaş grubunda AUC, yetişkinlere göre yetişkin modelinde 0,11, çocuk modelinde 0,10 azalıyor. "Model hiç çocuk görmediği için düşüyor" açıklaması desteklenmedi.
2. **Hastane değişince kayıp daha büyük.** Çocuk modeli kendi setinde 0,971, başka hastanenin çocuklarında 0,791 alıyor. Bu farkın içinde bir miktar yaş farkı da var.
3. **RSNA görüntülerinde modeller kararını akciğer bölgesinden veriyor.** Bölgenin dışı silinince puan değişmiyor, bölge silinince yazı tura düzeyine yaklaşıyor.
4. **Kermany setinde görüntü boyutu hastalığı ele veriyor.** Röntgene hiç bakmadan, yalnızca en ve boyla 0,894 AUC çıkıyor.

AUC, modelin hasta bir görüntüye sağlıklı bir görüntüden daha yüksek puan verme olasılığıdır: 0,5 yazı tura, 1 kusursuz.

## Veri

| Set | Kim | Eğitim | Doğrulama | Test |
|---|---|---:|---:|---:|
| RSNA / NIH | Yetişkin, 18+ | 4.700 | 490 | 4.406 |
| RSNA / NIH | 13-17 yaş | – | – | 506 |
| RSNA / NIH | 0-12 yaş (ortanca 9) | – | – | 507 |
| Kermany | 1-5 yaş | 4.700 | 490 | 618 |

- Aynı hasta iki bölümde birden yer almaz.
- İki model aynı sayıda ve aynı hasta-sağlıklı oranında görüntüyle eğitildi.
- RSNA etiketi kesin tanı değildir, radyologların zatürreyi düşündüren bulgu işaretidir.

## Yöntem

- **Model:** ImageNet ile ön eğitilmiş ResNet-18, 224x224 giriş, 8 tur. Her model 5 farklı tohumla eğitildi.
- **Ölçü:** 5 eğitimin ortalama AUC'si. Güven aralığı (%95) hastalar yeniden örneklenerek hesaplandı.
- **Çekim yönü:** RSNA'da zatürre bulgusu olan görüntülerin çoğu AP (genellikle yatan hastada), normallerin çoğu PA (ayakta) çekilmiş. Model hastalık yerine çekim yönünü tanıyarak puan almasın diye AUC iki yön için ayrı hesaplanıp ortalandı.
- Değerlendirme ve akciğer gizleme özetinin kodu, sonuçlar görülmeden önce yazıldı.

## Sonuçlar

### Ana tablo

| AUC [%95 aralık] | RSNA yetişkin | RSNA 13-17 | RSNA 0-12 | Kermany 1-5 |
|---|---|---|---|---|
| **Yetişkin modeli** | 0,968 [0,961-0,974] | 0,927 [0,894-0,953] | 0,860 [0,810-0,908] | 0,892 [0,863-0,916] |
| **Çocuk modeli** | 0,890 [0,876-0,904] | 0,858 [0,809-0,897] | 0,791 [0,737-0,841] | 0,971 [0,956-0,982] |

Aynı hastanedeki yetişkinlere göre değişim:

| | 13-17 yaş | 0-12 yaş |
|---|---|---|
| Yetişkin modeli | -0,041 [-0,074, -0,015] | -0,109 [-0,159, -0,060] |
| Çocuk modeli | -0,032 [-0,080, 0,009] | -0,099 [-0,155, -0,047] |
| İkisinin farkı | -0,009 [-0,037, 0,023] | -0,010 [-0,057, 0,040] |

Son satır, yetişkin modelinin çocuklara yabancı olmasından gelen ek kaybı gösterir. Sıfırdan ayırt edilemiyor, ama 0-12 yaşta 0,06'ya kadar bir etki de dışlanamıyor.

### Kontrol 1: Modeller akciğere mi bakıyor?

Test görüntülerinde iki akciğeri çevreleyen kutu bulundu. Modeller yeniden eğitilmeden iki değişik görüntüyle denendi: kutunun içi griye boyalı ve kutunun dışı griye boyalı.

| Model | Grup | Değişmemiş | Akciğer bölgesi gizli | Yalnızca akciğer bölgesi |
|---|---|---|---|---|
| Yetişkin | RSNA yetişkin | 0,965 | 0,558 [0,539-0,579] | 0,967 |
| Yetişkin | 13-17 | 0,933 | 0,563 [0,504-0,622] | 0,931 |
| Yetişkin | 0-12 | 0,857 | 0,588 [0,525-0,645] | 0,854 |
| Çocuk | RSNA yetişkin | 0,876 | 0,521 [0,502-0,540] | 0,881 |
| Çocuk | 13-17 | 0,865 | 0,511 [0,449-0,571] | 0,874 |
| Çocuk | 0-12 | 0,801 | 0,535 [0,468-0,598] | 0,804 |

Kutunun boyu ve yeri de hastalığı kısmen ele veriyor (yetişkinlerde tek başına 0,629). Bu yüzden yalnızca çekim yönü aynı ve kutusu benzer olan hasta-sağlıklı çiftleri karşılaştırıldı. Sayılar ana tablodan bu nedenle biraz farklı.

- Kenardaki yazılar ve boşluklar yüksek puanı açıklamıyor.
- Yaş farkı burada da sürüyor: yalnızca akciğer bölgesi görünürken 0-12 yaşta, ana tablodaki ölçüyle, yetişkin modeli 0,122, çocuk modeli 0,095 düşüyor.
- Yetişkin modelinde bölge dışından gelen küçük bir ipucu var: gizliyken bile 0,5'in biraz üstünde.
- Kutunun içinde kalp ile varsa tüp ve kablolar da var. Modelin bunlardan yararlanmadığı gösterilmedi.
- Modeller eğitimde gri kutu görmedi. Bölge gizliyken görülen düşüşün bir kısmı bu yabancılıktan gelebilir.

### Kontrol 2: Kermany'de görüntü boyutu

| Tahminci | Bütün çiftler | Yalnızca benzer boyutlu çiftler |
|---|---|---|
| Yalnızca en ve boy | 0,894 [0,864-0,919] | 0,557 [0,488-0,625] |
| Çocuk modeli | 0,971 [0,957-0,983] | 0,936 [0,907-0,963] |
| Yetişkin modeli | 0,892 [0,863-0,917] | 0,805 [0,748-0,853] |

Boyut ipucu güçlü, ama çocuk modelinin başarısı yalnızca bundan gelmiyor. Akciğer gizleme Kermany'de anlamlı değil: kutu görüntünün yaklaşık %94'ünü kaplıyor.

## Bu çalışma neyi söylemiyor?

- **Düşüşün asıl nedenini.** Çocuk röntgeninin daha zor olması bir olasılık. Çocukların hastalık tipi veya etiketleme zorluğu da farklı olabilir.
- **5 yaş altındaki yaş etkisini.** RSNA'da bu yaşta yalnızca 87 görüntü var. Çocuk modeli 1-5 yaşla eğitildi, RSNA 0-12 grubunun ortancası ise 9; yani model bu grubun yaşını da tam tanımıyor.
- **Kaynak etkisinin kesin büyüklüğünü.** İki hastane arasında yaş, çekim yönü ve etiket tanımı da değişiyor.
- **Başka mimarileri.** Yalnızca ResNet-18 denendi.

## Kendin çalıştır

Python 3.13 ve CUDA destekli bir ekran kartıyla (GTX 1650 Ti, 4 GB) denendi. Hesap açmak gerekmez.

```bash
pip install -r requirements.txt
```

**1. Dosyaları bir `VERI` klasörüne indir**

| Nereye | Ne |
|---|---|
| `VERI/etiketler/` | RSNA'nın üç dosyası: [eşleştirme](https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-dataset-mappings_2018.json), [uzlaşı etiketleri](https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-annotations-adjudicated-kaggle_2018.json), [ilk okuma](https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-annotations-original_2018.json) ve NIH'in [Data_Entry_2017_v2020.csv](https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/Data_Entry_2017_v2020.csv) dosyası |
| `VERI/kermany_parquet/` | [hf-vision/chest-xray-pneumonia](https://huggingface.co/datasets/hf-vision/chest-xray-pneumonia/tree/main/data) içindeki `train-*` ve `test-*` dosyaları (`validation` hariç) |
| `VERI/modeller/akciger/` | [Akciğer bulma modelinin ağırlığı](https://github.com/mlmed/torchxrayvision/releases/download/v1/pspnet_chestxray_best_model_4.pth) |
| `VERI/ek_paketler_akciger/akciger_agi/` | torchxrayvision'dan [pspnet.py](https://raw.githubusercontent.com/mlmed/torchxrayvision/7d4bc53/torchxrayvision/baseline_models/chestx_det/ptsemseg/pspnet.py) ve [utils.py](https://raw.githubusercontent.com/mlmed/torchxrayvision/7d4bc53/torchxrayvision/baseline_models/chestx_det/ptsemseg/utils.py), yanına boş bir `__init__.py` |

**2. Adımları sırayla çalıştır**

```bash
python 2_kod/01_rsna_cocuk_say.py VERI/etiketler 3_sonuclar/rsna_cocuk_sayim.csv
python 2_kod/02_goruntu_indir.py VERI/etiketler VERI/nih_goruntuler
python 2_kod/03_gruplari_ayir.py VERI 3_sonuclar/gruplar.csv
python 2_kod/04_onbellek.py 3_sonuclar/gruplar.csv VERI

# iki model x beş tohum (1-5)
python 2_kod/05_egit.py yetiskin 1 3_sonuclar/gruplar.csv VERI 3_sonuclar/tahminler
python 2_kod/05_egit.py cocuk 1 3_sonuclar/gruplar.csv VERI 3_sonuclar/tahminler

python 2_kod/06_degerlendir.py 3_sonuclar/tahminler 3_sonuclar/ana_sonuc.csv
python 2_kod/07_akciger_bul.py 3_sonuclar/gruplar.csv VERI
python 2_kod/08_akciger_gizle.py 3_sonuclar/gruplar.csv VERI 3_sonuclar
python 2_kod/09_boyut_kontrolu.py 3_sonuclar/gruplar.csv VERI 3_sonuclar/tahminler 3_sonuclar/boyut_kontrolu.csv
python 2_kod/10_gizleme_ozeti.py 3_sonuclar
python 2_kod/06_degerlendir.py 3_sonuclar/tahminler_yalniz_akciger 3_sonuclar/yalniz_akciger_sonuc.csv
```

Bir modelin eğitimi yaklaşık 3 dakika, akciğer bulma adımı 25 dakika sürdü. Hesapların testi: `python 2_kod/test_akciger_gizle.py`

## Kaynaklar

- **NIH ChestX-ray14:** Wang X. ve ark. (2017), CVPR. Görüntüleri NIH Clinical Center sağlamıştır: https://nihcc.app.box.com/v/ChestXray-NIHCC
- **RSNA etiketleri:** Shih G. ve ark. (2019), *Radiology: Artificial Intelligence*. https://doi.org/10.1148/ryai.2019180041
- **Kermany seti (CC BY 4.0):** Kermany D., Zhang K., Goldbaum M. (2018), Mendeley Data. https://doi.org/10.17632/rscbjbr9sj.2
- **Akciğer bulma modeli (Apache 2.0):** [torchxrayvision](https://github.com/mlmed/torchxrayvision), ChestX-Det PSPNet.

Röntgen görüntüleri ve model ağırlıkları bu depoda yer almaz.

## Lisans

Kod [MIT lisansı](LICENSE) ile paylaşılmıştır. Veri setleri ve akciğer bulma modeli kendi koşullarına tabidir.

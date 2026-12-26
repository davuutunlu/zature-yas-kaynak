# Why do pneumonia models do worse in children?

**English** | [Türkçe](README.tr.md)

[![Tests](https://github.com/davuutunlu/zature-yas-kaynak/actions/workflows/testler.yml/badge.svg)](https://github.com/davuutunlu/zature-yas-kaynak/actions/workflows/testler.yml)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

Models that detect pneumonia on chest X-rays lose accuracy on patients of a different age than the ones they were trained on. This project asks how much of that loss comes from **age** and how much from the **data source** (hospital, scanner, labelling).

Most studies take their child and adult images from different hospitals, so the two effects are mixed. Here, children and adults from the same hospital, both in the RSNA set, serve as a middle step. Related work is in the [literature review](1_literatur/LITERATUR_TARAMASI.md) (in Turkish).

> This is a learning and research project. It is not for medical use.

![AUC of both models by age group](4_sekiller/auc_en.svg)

## Findings

1. **Both models drop by a similar amount in young children.** At ages 0-12, AUC falls by 0.11 for the adult model and 0.10 for the child model, compared with adults from the same hospital. The explanation "it drops because the model never saw children" was not supported.
2. **Changing the hospital costs more.** The child model scores 0.971 on its own dataset and 0.791 on children from another hospital. Part of this gap is also an age difference.
3. **On RSNA images, the models rely on the lung region.** Erasing everything outside it leaves the score unchanged. Erasing the region itself brings the score close to a coin flip.
4. **In the Kermany set, image size gives the disease away.** Width and height alone reach an AUC of 0.894, without looking at the X-ray.
5. **One threshold does not carry over to another group.** The child model misses 4% of pneumonia images in its own dataset but 27% at ages 0-12 in another hospital. The adult model's false alarm rate is 3% in adults and 16% at ages 0-12.

AUC is the probability that the model scores an image with pneumonia higher than a healthy one: 0.5 is a coin flip, 1 is perfect.

## Data

| Set | Who | Training | Validation | Test |
|---|---|---:|---:|---:|
| RSNA / NIH | Adults, 18+ | 4,700 | 490 | 4,406 |
| RSNA / NIH | Ages 13-17 | – | – | 506 |
| RSNA / NIH | Ages 0-12 (median 9) | – | – | 507 |
| Kermany | Ages 1-5 | 4,700 | 490 | 618 |

- No patient appears in more than one split.
- Both models were trained on the same number of images with the same ratio of pneumonia to healthy.
- The RSNA label is not a confirmed diagnosis. It marks findings that radiologists considered suggestive of pneumonia.

## Method

- **Model:** ResNet-18 pretrained on ImageNet, 224x224 input, 8 epochs. Each model was trained with 5 different seeds.
- **Metric:** mean AUC over the 5 runs. The 95% confidence intervals come from resampling patients.
- **View position:** in RSNA, most images with pneumonia findings are AP (usually patients lying down) and most normal images are PA (standing). To stop a model from scoring by recognising the view instead of the disease, AUC was computed separately for the two views and averaged.
- The code for the evaluation, the lung-hiding summary and the threshold test was written before the results were seen.

## Results

### Main table

| AUC [95% interval] | RSNA adults | RSNA 13-17 | RSNA 0-12 | Kermany 1-5 |
|---|---|---|---|---|
| **Adult model** | 0.968 [0.961-0.974] | 0.927 [0.894-0.953] | 0.860 [0.810-0.908] | 0.892 [0.863-0.916] |
| **Child model** | 0.890 [0.876-0.904] | 0.858 [0.809-0.897] | 0.791 [0.737-0.841] | 0.971 [0.956-0.982] |

Change from adults in the same hospital:

| | Ages 13-17 | Ages 0-12 |
|---|---|---|
| Adult model | -0.041 [-0.074, -0.015] | -0.109 [-0.159, -0.060] |
| Child model | -0.032 [-0.080, 0.009] | -0.099 [-0.155, -0.047] |
| Difference between the two | -0.009 [-0.037, 0.023] | -0.010 [-0.057, 0.040] |

The last row is the extra loss from the adult model not knowing children. It cannot be told apart from zero, but at ages 0-12 an effect of up to 0.06 cannot be ruled out either.

### How many mistakes at a fixed threshold?

AUC only measures ranking. In use, one threshold has to be picked. It was set on each model's own validation set to catch at least 90% of pneumonia images, then applied unchanged to every group.

![Missed pneumonia and false alarm rates at the same threshold](4_sekiller/esik_en.svg)

| % [95% interval] | RSNA adults | RSNA 13-17 | RSNA 0-12 | Kermany 1-5 |
|---|---|---|---|---|
| Adult model, missed | 11 [9-12] | 17 [11-26] | 15 [10-21] | 33 [28-38] |
| Adult model, false alarms | 3 [2-3] | 5 [3-8] | 16 [12-20] | 10 [7-13] |
| Child model, missed | 23 [20-26] | 24 [16-35] | 27 [21-36] | 4 [3-6] |
| Child model, false alarms | 7 [6-8] | 8 [5-11] | 14 [11-18] | 10 [7-14] |

- In the same hospital, false alarms rise at ages 0-12 for both models. When the two views are computed separately, the rise remains for the adult model and becomes uncertain for the child model.
- The rise in missed images is uncertain when all images are pooled, and clear for both models when the views are computed separately ([table](3_sonuclar/esik_sonuc.csv)).
- On Kermany the adult model has an AUC of 0.892, yet at its own threshold it misses one in three pneumonia images.

### Control 1: Do the models look at the lungs?

A box around both lungs was located in every test image. Without retraining, the models were run on two altered versions: the inside of the box painted grey, and the outside painted grey.

![One X-ray in three versions: original, lung region hidden, lung region only](4_sekiller/akciger_gizleme_en.png)

*Example image: NIH ChestX-ray14, 00000744_007. The AUC values are for the adult model on the whole RSNA adult test group, not for this image.*

| Model | Group | Original | Lung region hidden | Lung region only |
|---|---|---|---|---|
| Adult | RSNA adults | 0.965 | 0.558 [0.539-0.579] | 0.967 |
| Adult | 13-17 | 0.933 | 0.563 [0.504-0.622] | 0.931 |
| Adult | 0-12 | 0.857 | 0.588 [0.525-0.646] | 0.854 |
| Child | RSNA adults | 0.876 | 0.521 [0.502-0.540] | 0.881 |
| Child | 13-17 | 0.865 | 0.511 [0.449-0.571] | 0.874 |
| Child | 0-12 | 0.801 | 0.535 [0.468-0.598] | 0.804 |

The size and position of the box also give away part of the answer (0.629 on their own in adults). So only pneumonia-healthy pairs with the same view and a similar box were compared, which is why these numbers differ slightly from the main table.

- Text and empty space at the image edges do not explain the high scores.
- The age gap remains here too: with only the lung region visible, the drop at ages 0-12, measured as in the main table, is 0.122 for the adult model and 0.095 for the child model.
- A small cue remains outside the region. With the lungs hidden, the adult model stays slightly above 0.5 in all three groups, the child model only in adults.
- The box also contains the heart and any tubes or cables. It was not shown that the models ignore these.
- The models never saw a grey box during training. Part of the drop with the lungs hidden may come from that.

### Control 2: Image size in Kermany

| Predictor | All pairs | Pairs of similar size only |
|---|---|---|
| Width and height only | 0.894 [0.864-0.919] | 0.557 [0.488-0.625] |
| Child model | 0.971 [0.957-0.983] | 0.936 [0.907-0.963] |
| Adult model | 0.892 [0.863-0.917] | 0.805 [0.748-0.853] |

The size cue is strong, but it does not account for all of the child model's score. Hiding the lungs is not meaningful on Kermany, because the box covers about 94% of the image.

## What this study does not show

- **The real cause of the drop.** Children's X-rays may simply be harder to read. The type of disease or the difficulty of labelling may also differ.
- **The effect of age at 5 and below.** RSNA has only 87 images in that range. The child model was trained on ages 1-5 while the RSNA 0-12 group has a median age of 9, so that model does not fully know this age group either.
- **The exact size of the source effect.** Age, view position and label definition also change between the two hospitals.
- **Other architectures.** Only ResNet-18 was tried.

## Run it yourself

Tested with Python 3.13. No account is needed. Code comments and file names are in Turkish; the table below says what each step does.

```bash
git clone https://github.com/davuutunlu/zature-yas-kaynak
cd zature-yas-kaynak
pip install -r requirements.txt
```

### Short route: rebuild the tables without downloading X-rays

The models' predictions are stored in this repository. No GPU is needed and it takes a few minutes:

```bash
python 2_kod/06_degerlendir.py 3_sonuclar/tahminler 3_sonuclar/ana_sonuc.csv
python 2_kod/06_degerlendir.py 3_sonuclar/tahminler_yalniz_akciger 3_sonuclar/yalniz_akciger_sonuc.csv
python 2_kod/10_gizleme_ozeti.py 3_sonuclar
python 2_kod/12_esik.py 3_sonuclar
python 2_kod/13_sekiller.py 3_sonuclar 4_sekiller
```

On every push, GitHub also runs the tests, rebuilds these tables and compares them with the stored results.

### Full route

Training was done on a CUDA GPU (GTX 1650 Ti, 4 GB). On Windows the command above installs a PyTorch build that cannot use the GPU, so run this first:

```bash
pip install torch==2.14.0 torchvision==0.29.0 --index-url https://download.pytorch.org/whl/cu130
```

**1. Download the files into a `VERI` folder**

| Where | What |
|---|---|
| `VERI/etiketler/` | Three RSNA files: [mappings](https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-dataset-mappings_2018.json), [adjudicated labels](https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-annotations-adjudicated-kaggle_2018.json), [first read](https://s3.amazonaws.com/east1.public.rsna.org/AI/2018/pneumonia-challenge-annotations-original_2018.json), and NIH's [Data_Entry_2017_v2020.csv](https://huggingface.co/datasets/alkzar90/NIH-Chest-X-ray-dataset/resolve/main/data/Data_Entry_2017_v2020.csv) |
| `VERI/kermany_parquet/` | The `train-*` and `test-*` files (not `validation`) from [hf-vision/chest-xray-pneumonia](https://huggingface.co/datasets/hf-vision/chest-xray-pneumonia/tree/main/data) |
| `VERI/modeller/akciger/` | [Weights of the lung segmentation model](https://github.com/mlmed/torchxrayvision/releases/download/v1/pspnet_chestxray_best_model_4.pth) |
| `VERI/ek_paketler_akciger/akciger_agi/` | [pspnet.py](https://raw.githubusercontent.com/mlmed/torchxrayvision/7d4bc53/torchxrayvision/baseline_models/chestx_det/ptsemseg/pspnet.py) and [utils.py](https://raw.githubusercontent.com/mlmed/torchxrayvision/7d4bc53/torchxrayvision/baseline_models/chestx_det/ptsemseg/utils.py) from torchxrayvision, plus an empty `__init__.py` |

**2. Run the steps in order**

| Step | What it does |
|---|---|
| `01`-`04` | Count the RSNA children, download the images, split patients into groups, cache the images |
| `05` | Train one model (`yetiskin` = adult, `cocuk` = child) with one seed |
| `06` | Main table |
| `07`-`08`, `10` | Find the lungs, hide them, summarise the result |
| `09` | Image size control |
| `11`-`12` | Validation predictions, threshold test |
| `13` | Figures |

```bash
python 2_kod/01_rsna_cocuk_say.py VERI/etiketler 3_sonuclar/rsna_cocuk_sayim.csv
python 2_kod/02_goruntu_indir.py VERI/etiketler VERI/nih_goruntuler
python 2_kod/03_gruplari_ayir.py VERI 3_sonuclar/gruplar.csv
python 2_kod/04_onbellek.py 3_sonuclar/gruplar.csv VERI

# two models x five seeds; train all ten before moving on
for tohum in 1 2 3 4 5; do
  python 2_kod/05_egit.py yetiskin $tohum 3_sonuclar/gruplar.csv VERI 3_sonuclar/tahminler
  python 2_kod/05_egit.py cocuk $tohum 3_sonuclar/gruplar.csv VERI 3_sonuclar/tahminler
done

python 2_kod/06_degerlendir.py 3_sonuclar/tahminler 3_sonuclar/ana_sonuc.csv
python 2_kod/07_akciger_bul.py 3_sonuclar/gruplar.csv VERI
python 2_kod/08_akciger_gizle.py 3_sonuclar/gruplar.csv VERI 3_sonuclar
python 2_kod/09_boyut_kontrolu.py 3_sonuclar/gruplar.csv VERI 3_sonuclar/tahminler 3_sonuclar/boyut_kontrolu.csv
python 2_kod/10_gizleme_ozeti.py 3_sonuclar
python 2_kod/06_degerlendir.py 3_sonuclar/tahminler_yalniz_akciger 3_sonuclar/yalniz_akciger_sonuc.csv
python 2_kod/11_dogrulama_tahmini.py 3_sonuclar/gruplar.csv VERI 3_sonuclar
python 2_kod/12_esik.py 3_sonuclar
python 2_kod/13_sekiller.py 3_sonuclar 4_sekiller 3_sonuclar/gruplar.csv VERI
```

Training one model takes about 3 minutes and finding the lungs took 25 minutes.

### Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests check the metrics, that no patient appears in two splits, and that the tables on this page match the result files.

## Sources

- **NIH ChestX-ray14:** Wang X. et al. (2017), CVPR. Images provided by the NIH Clinical Center: https://nihcc.app.box.com/v/ChestXray-NIHCC
- **RSNA labels:** Shih G. et al. (2019), *Radiology: Artificial Intelligence*. https://doi.org/10.1148/ryai.2019180041
- **Kermany set (CC BY 4.0):** Kermany D., Zhang K., Goldbaum M. (2018), Mendeley Data. https://doi.org/10.17632/rscbjbr9sj.2
- **Lung segmentation model (Apache 2.0):** [torchxrayvision](https://github.com/mlmed/torchxrayvision), ChestX-Det PSPNet. Cohen J. P. et al. (2022), MIDL. https://arxiv.org/abs/2111.00595

Apart from the example image above, no X-rays and no model weights are stored in this repository.

## License

The code is shared under the [MIT license](LICENSE). The datasets and the lung segmentation model have their own terms.

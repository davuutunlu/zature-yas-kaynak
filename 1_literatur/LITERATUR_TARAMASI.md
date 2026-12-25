# Literatür Taraması: Göğüs röntgeninde zatürre, çocuk ↔ yetişkin genelleme

- **Tarih:** 23 Aralık 2026
- **Tür:** Kapsam taraması (scoping review). Sistematik derleme değildir.
- **Kaynaklar:** PubMed, OpenAlex, arXiv, genel web araması

## 1. Sonuç (önce bunu oku)

1. **İlk düşündüğümüz soru yapılmış.** "Çocukla eğit, yetişkinde test et, düşüşe ve Grad-CAM'e bak" fikrini 2026'da en az iki makale işledi [1, 4]. Aynı veri çiftinde iki yönlü test de var [5].
2. **Açık kalan nokta:** Düşüşün ne kadarı **yaştan**, ne kadarı **hastane, cihaz ve etiket farkından** geliyor? İki makale bunu ayıramadığını açıkça yazıyor [1, 2].
3. **Bu açık, sözleşmesiz açık veriyle büyük ölçüde çalışılabilir.** RSNA setinde aynı hastaneden, aynı etiketleme kuralıyla hem çocuk hem yetişkin var. Yaş etkisi temiz ölçülür, kaynak etkisi yaklaşık kalır (bkz. bölüm 5).

### Önerilen araştırma sorusu

> Zatürre modellerinde görülen çocuk-yetişkin başarı farkının ne kadarı hastanın yaşından, ne kadarı veri kaynağından (hastane, cihaz, etiket tanımı) kaynaklanıyor?

## 2. En yakın çalışmalar

"Okuma" sütunu neye dayandığımı gösterir: TM = tam metin veya tam metinden ilgili bölümler, Ö = yalnızca özet.

| No | Çalışma | Ne yaptı | Sonuç | Bize göre eksik kalan | Okuma |
|---|---|---|---|---|---|
| 1 | Javier-Tarapaqui 2026 | 9 mimari, Kermany (çocuk) → RSNA (yetişkin), Grad-CAM ölçümü | İçeride en iyi %98,2; dışarıda %71,3–86,2 | "Yaş, veri kaynağıyla tamamen karışmış" diyor, ayıramıyor | TM |
| 2 | Inácio 2026 (ön baskı) | VinDr-CXR (yetişkin) → PediCXR (çocuk), 8 model | Makro-AUROC yaklaşık %92 → %78 | "Yaş, veri setine özgü farklardan ayrılamaz" diyor | TM |
| 3 | Sukhanov 2026 (ön baskı, tek yazar) | Kermany → aynı ABD hastanesinden çocuklar; akciğer gizleme deneyi | Akciğer gizliyken bile AUC 0,876; yalnızca görüntü boyutuyla 0,899 | Yetişkin testi ve ters yön yok | TM |
| 4 | Gómez-Vela 2026 | Çocukta eğitim, yetişkinde dış test, açıklanabilirlik ölçümü | Model sıralaması yetişkinde korunuyor | Özette yaş/kaynak ayrımı yok | Ö |
| 5 | Sakib 2026 | Kermany, RSNA, CheXpert arasında 16 çapraz test | Kermany → CheXpert AUC 0,70; ters yön 0,76 | Özette yaş/kaynak ayrımı yok | Ö |
| 6 | Kumar 2026 (ön baskı) | RSNA'da eğitim → Kermany çocukları ve Indiana yetişkinleri | AUC 0,904 → çocukta 0,925; ama duyarlılık %84 → %59 | Özette yaş/kaynak ayrımı yok | Ö |
| 7 | Li 2026 | CheXpert (yetişkin) → 3 çocuk seti, dikkat haritası ölçümü | Yetişkin-çocuk farkı hiçbir mimaride kapanmıyor | Özette ayrım yok, **tam metne erişemedim** | Ö |
| 8 | Hua 2025/2026 | Yetişkin modelleri sağlıklı çocuklarda | Yaş küçüldükçe yanlış alarm artıyor | Hastalık kardiyomegali, zatürre değil; çocuklar başka hastaneden | TM (ön baskı) |
| 9 | Xin 2022 | Kermany → NIH, 1–5 yaş | AUC 0,95 → 0,54 | Yetişkin yok | Ö |
| 10 | Rollán-Martínez-Herrera 2024 | Yetişkin → Kermany | AUC 0,95 → 0,82 | Tek yön, ayrım yok | Ö |
| 11 | Morcos 2023 | Hazır yetişkin modeli → Kermany | F1 0,83; viral grupta 0,74 | Tek yön, ayrım yok | Ö |

## 3. Temalar

### Güçlü kanıt
- **Kendi verisindeki yüksek başarı yanıltıcı.** Hastaneler arası düşüş 2018'den beri tekrar tekrar gösterildi [1, 3, 9, 12].
- **Kermany setinde kısayollar var.** İki bağımsız çalışma, görüntü içeriğine bakmadan dosya veya boyut bilgisiyle yüksek ayrım buldu [3, 13]. [13]'te bu ipucu resmî test bölümünde kayboluyor (0,992 → 0,496), yani sonuç bölme şekline çok bağlı.

### Çelişen kanıt
- Yetişkinden çocuğa geçişte [2, 10] belirgin düşüş görürken [6] AUC'de düşüş görmüyor (0,904 → 0,925), sorunu eşikte buluyor.
- Bu çelişki, "düşüşün sebebi yaş" açıklamasının tek başına yetmediğini düşündürüyor. Önerdiğimiz soru tam bunu test eder.

### Dikkat edilecek kanıt
- **Hasta bazında bölme beklenenden az fark yaratıyor olabilir.** [14]'te gruplu ve görüntü bazlı bölme arasında yalnızca 0,46 puan fark çıktı. Yine yapacağız, ama projenin yeniliği bu değil.
- **Grad-CAM tek başına güvence değil.** Hata yakalamada model güvenine neredeyse katkı sağlamıyor [15]. Kutu örtüşmesi rastgele konum kontrolüyle karşılaştırılmalı [16].

## 4. Açıklar

| Açık | Güven | Yapılabilirlik | Karar |
|---|---|---|---|
| **A. Yaş etkisi ile kaynak etkisini ayırmak** | Orta-yüksek: iki makale açıkça belirtiyor, taramada yapanı bulamadım | Yüksek, veri açık | **Ana soru** |
| **B. Aynı hastanede model, çocukta mı yetişkinde mi lezyona daha az bakıyor?** | Orta: bu kurguyu bulamadım, aramam sınırlı | Yüksek, RSNA'da kutular var | İkinci soru |
| C. Bakteriyel-viral ayrımının genellemesi | Düşük | Düşük, yetişkin setinde etiket yok | Yapmıyoruz |
| D. Yeni model veya mimari | Yok, alan dolu | – | Yapmıyoruz |

## 4b. Yenilik kontrolü (ikinci tur, 23 Aralık 2026)

Amaç: önerilen soruyu daha önce yapan var mı diye özellikle aramak.

- **Aranan yerler:** OpenAlex'te 9 hedefli sorgu, en yakın 7 çalışmaya atıf yapan 111 kayıt, 2 geniş web araması. Yaş, yetişkin ve göğüs röntgeni süzgecinden 30 kayıt geçti, en yakınları özetten incelendi.
- **Sonuç:** Zatürrede çocuk-yetişkin farkını "yaş" ve "kaynak" diye iki parçaya ayıran bir çalışma **bulunamadı**.
- **Güven:** Orta-yüksek. Kesin değildir; Scopus, Web of Science ve IEEE Xplore taranmadı.

**Yakın olup aynısı olmayanlar**

| Çalışma | Neden yakın | Neden aynı değil |
|---|---|---|
| Seyyed-Kalantari 2020, CheXclusion [18] | Aynı veri seti içinde yaş gruplarını karşılaştırıyor (0–20 grubu dahil) | Model her yaşla eğitilmiş, 0–20 grubu yalnızca çocuk değil, hastane etkisiyle karşılaştırma yok |
| Yetişkin modellerin çocukta başarısı, kapsam derlemesi 2026 [19] | 20 çalışmayı topluyor, ikisi hariç hepsinde düşüş var | Özette sebep ayrıştırması yok, **tam metni okunmalı** |
| Hua 2025 [8] | Yaşa göre yanlış alarm | Çocuklar başka hastaneden, hastalık farklı |

**Yeniliğimizi nasıl ifade etmeliyiz:** "Yaşın etkisini ilk biz inceledik" **demeyeceğiz**, bu yanlış olur. Doğrusu: "Çocuk-yetişkin genelleme farkını, aynı hastanenin çocuk ve yetişkinlerini ara basamak olarak kullanıp yaş ve kaynak bileşenlerine ayırıyoruz."

## 5. Deney tasarımı (23 Aralık'ta sayımdan sonra düzeltildi)

### Sayım ne gösterdi
Kod: `2_kod/01_rsna_cocuk_say.py`, tablo: `3_sonuclar/rsna_cocuk_sayim.csv`. Kod, [3]'ün yayımladığı 379/298 sayısını birebir üretiyor. Aşağıdakiler radyologların uzlaşı etiketleriyle:

| RSNA grubu | Görüntü | Hasta | Yakalanabilen en küçük fark (AUC, hasta bazında) |
|---|---:|---:|---:|
| Çocuk 0–17 | 1.013 | 498 | 0,07 |
| – 13–17 yaş | 506 | 254 | 0,09 |
| – 0–12 yaş | 507 | 262 | 0,09 |
| – 0–5 yaş | 87 | 67 | 0,22 (yetersiz) |
| Yetişkin 18+ | 15.883 | 8.718 | – |

**Sorun:** RSNA çocuklarının ortanca yaşı 12, Kermany ise 1–5 yaş. İlk tasarımdaki "Kermany → RSNA çocuk" adımı yalnızca kaynağı değil yaşı da değiştiriyordu.

### Son tasarım: yalnızca açık veri

**Karar (23 Aralık 2026):** Hesap veya sözleşme isteyen veri kullanılmayacak. PediCXR bu yüzden plandan çıktı.

İki model, aynı üç test grubu:

| | RSNA yetişkin | RSNA 13–17 | RSNA 0–12 |
|---|---|---|---|
| **Yetişkin modeli** (RSNA yetişkinleriyle eğitilir) | ? | ? | ? |
| **Çocuk modeli** (Kermany, 1–5 yaş) | ? | ? | ? |

Çocuk modeli ayrıca kendi setinin görülmemiş çocuklarında da test edilir.

**Nasıl okunur**
- **Yaş etkisi:** Aynı satırda soldan sağa değişim. Hastane ve etiketleme sabit.
- **Yaşa yabancılık mı, zorluk mu:** Çocuklarda iki model de düşüyorsa çocuk röntgeni daha zordur. Yalnızca yetişkin modeli düşüyorsa sebep yaşa yabancılıktır.
- **Kaynak etkisi (yaklaşık):** Çocuk modelinin kendi setinden RSNA 0–12 grubuna düşüşü. Burada yaş da biraz değiştiği için saf kaynak etkisi **denemez**.

**Söyleyemeyeceğimiz iki şey:** 5 yaş altında saf yaş etkisi ve kaynak etkisinin kesin büyüklüğü.

**Kontroller**
- İki modeli de aynı sayıda görüntüyle eğitmek.
- AP ve PA çekimlerini ayrı değerlendirmek. RSNA çocuklarında opasiteli görüntülerin %85'i, normallerin %28'i AP; model hastalığı değil çekim yönünü öğrenebilir.
- Akciğer gizleme deneyi ve yalnızca görüntü boyutuyla tahmin.
- En az 5 tekrar, hasta bazında bootstrap güven aralığı.
- Hem çocukken hem yetişkinken görüntüsü olan 28 hastayı tek tarafta tutmak.
- Eşik ve kalibrasyonu AUC'den ayrı raporlamak [6].

## 6. Riskler

1. **Çocuk sayısı sınırlı.** 0,07–0,09 AUC'den küçük bir yaş etkisini güvenle yakalayamayız. Çıkmazsa "etki yok" değil, "en fazla bu kadar" deriz.
2. **Ayrım kusursuz olmaz.** Aynı hastanede bile çocuk ve yetişkinin hastalık tipi farklı olabilir. Kaynak etkisi ölçümünde yaş ve çekim yönü de bir miktar değişir.
3. **Çocuk röntgeni zaten daha zor olabilir.** Yaş etkisi, yalnızca modelin yabancılığını değil bu zorluğu da içerir.
4. **Etiket:** RSNA kesin tanı değil, zatürreyi düşündüren opasiteyi işaretler [17].
5. **Alan hızlı.** En yakın makaleler son birkaç ayda çıktı, başlamadan ve yazmadan önce tarama yenilenmeli.

## 7. Bu taramanın sınırları

- Çoğu çalışmayı özetten değerlendirdim. [4], [5], [6] ve [7] kesin karar öncesi tam metin okunmalı.
- [7]'nin tam metni giriş istedi. Üniversite erişimiyle indirilebilir.
- "Yapan yok" ifadesi "bu aramalarda bulamadım" demektir.
- IEEE Xplore, Scopus, Web of Science ve Türkçe kaynaklar taranmadı.

## 8. Okuma sırası

1. **Zech 2018 [12]**: konunun temeli.
2. **Javier-Tarapaqui 2026 [1]**: tartışma ve sınırlılıklar bölümü, açığın kaynağı.
3. **Sukhanov 2026 [3]**: kısa, kontrol deneyleri için iyi örnek.

## Kaynaklar

1. Javier-Tarapaqui J. ve ark. (2026). Deep Learning Architecture Comparison for Pneumonia Detection in Pediatric Chest X-Rays. *Applied Sciences*. https://doi.org/10.3390/app162111063
2. Inácio S., Proença H., Neves J. C. (2026). From Adults to Children: Benchmarking Foundation Models for Chest X-Ray Classification under Domain Shift. *arXiv, ön baskı*. https://arxiv.org/abs/2610.21809
3. Sukhanov Z. (2026). Does the Pneumonia Model Look at the Lungs? *Zenodo, ön baskı*. https://doi.org/10.5281/zenodo.23547924
4. Gómez-Vela F. ve ark. (2026). Performance-interpretability trade-offs and generalization in deep learning for pneumonia detection. *Applied Intelligence*. https://doi.org/10.1007/s10489-026-07398-5
5. Sakib S. H. ve ark. (2026). Cross-Dataset Reliability of Chest Radiograph Models. *Cureus*. https://doi.org/10.7759/cureus.119832
6. Kumar D., Pandit V., Ojha R. (2026). Discrimination Transfers but Thresholds Do Not. *Research Square, ön baskı*. https://doi.org/10.21203/rs.3.rs-11686682/v1
7. Li Y., Kim J., Choi S. (2026). Multicenter cross domain evaluation of CNNs and vision transformers trained on adult data for pediatric pneumonia screening. *Scientific Reports*. https://doi.org/10.1038/s41598-026-66079-y
8. Hua S. B. Z. ve ark. (2025). Lack of children in public medical imaging data points to growing age bias in biomedical AI. *medRxiv, ön baskı*; OpenAlex kaydına göre 2026'da *Nature Health*'te yayımlandı. https://doi.org/10.1101/2025.06.06.25328913
9. Xin K. Z., Li D., Yi P. H. (2022). Limited generalizability of deep learning algorithm for pediatric pneumonia classification on external data. *Emergency Radiology*. https://doi.org/10.1007/s10140-021-01954-x
10. Rollán-Martínez-Herrera M. ve ark. (2024). CNNs trained with adult data are useful in pediatrics. *PLoS ONE*. https://doi.org/10.1371/journal.pone.0306703
11. Morcos G. S., Yi P. H., Jeudy J. J. (2023). Applying Artificial Intelligence to Pediatric Chest Imaging. *JACR*. https://doi.org/10.1016/j.jacr.2023.07.004
12. Zech J. R. ve ark. (2018). Variable generalization performance of a deep learning model to detect pneumonia in chest radiographs. *PLoS Medicine*. https://doi.org/10.1371/journal.pmed.1002683
13. Vangala B. P. ve ark. (2026). Evaluation Choices Shape Biomedical ML Claims. *arXiv, ön baskı*. https://arxiv.org/abs/2609.37848
14. Sigdel S., Nepal S., Nepal S. (2026). Filename-grouped evaluation of deep learning AI models for pediatric pneumonia classification. *PLoS ONE*. https://doi.org/10.1371/journal.pone.0364142
15. Chapagai A., Gurtatta A. S., Cambria E. (2026). Can saliency maps flag chest radiograph classifier errors at a new hospital? *arXiv, ön baskı*. https://arxiv.org/abs/2611.05011
16. Qiu S. (2026). Rethinking weakly supervised localization on chest radiographs. *arXiv, ön baskı*. https://arxiv.org/abs/2610.23902
17. Shih G. ve ark. (2019). Augmenting the NIH Chest Radiograph Dataset with Expert Annotations of Possible Pneumonia. *Radiology: Artificial Intelligence*. https://doi.org/10.1148/ryai.2019180041
18. Seyyed-Kalantari L. ve ark. (2020). CheXclusion: Fairness gaps in deep chest X-ray classifiers. *arXiv*. https://arxiv.org/abs/2003.00827
19. Performance of adult-trained artificial intelligence models in paediatric imaging: a scoping review (2026). *European Radiology*. https://doi.org/10.1007/s00330-026-12354-5

## Arama kaydı (23 Aralık 2026)

| Kaynak | Konu | Sonuç sayısı | İncelenen |
|---|---|---:|---|
| PubMed | Çocuk + yetişkin + genelleme | 26 | İlk 25 |
| PubMed | Zatürre + dış doğrulama | 47 | İlk 25 |
| PubMed | Kısayol / karıştırıcı etken | 42 | İlk 25 |
| PubMed | Dikkat haritası + lokalizasyon | 13 | Tümü |
| PubMed | Bakteriyel-viral, çocuk | 18 | Tümü |
| PubMed | Yaş yanlılığı, çocuk | 3 | Tümü |
| OpenAlex | 7 sorgu (genelleme, Kermany-RSNA, iki yönlü test, Grad-CAM, kısayol, kalibrasyon) | 79–873 | Her birinde ilk 15 |
| arXiv | 4 sorgu | 0–4 | Tümü |
| Web | 8 arama | – | İlk sayfa |

İnceleme başlık düzeyinde başladı, yakın görünenlerin özeti, en yakın olanların tam metni okundu.

# Orbit başlangıç kelimeleri

`orbit-curated-v1.tsv`, Orbit için elle seçilmiş 3–6 harfli Türkçe kelimelerin ilk kaynağıdır. GDD 10.3'ün tarif ettiği kaynak dosyası elde olmadığı için onun yerine geçiyormuş gibi gösterilmez. Bu liste dış bir sözlükten topluca kopyalanmadı ve TDK sitesine toplu istek yapılmadı.

`tier` değerleri editörün ilk zorluk tahminidir: 1 daha kolay, 2 orta. Ölçülmüş sıklık sırası bulunmadığından `rank` bilerek boş bırakılır. Yazım, anlam ve hedef kitle uygunluğu panelde gözden geçirilmelidir. İçe aktarma yeni kelimeleri `pending` yapar; yalnızca `ok` olanlar üreticide kullanılır.

`orbit-curated-v1-review.json` bu kaynağın bütün kelimelerini iki gruba ayırır. `approved` grubundaki 590 kelime, [Zemberek ana sözlüğündeki](https://github.com/ahmetaa/zemberek-nlp/blob/master/morphology/src/main/resources/tr/master-dictionary.dict) girdilerle eşleştirilerek kontrol edildi. Zemberek [Apache 2.0 lisanslıdır](https://github.com/ahmetaa/zemberek-nlp/blob/master/LICENSE). Eşleşmeyen 27 kelime `pendingReview` içindedir; bir kısmı geçerli türemiş sözcük olabilir, ancak otomatik onaylanmaz. Eşleşme tek başına oyuna uygunluk garantisi değildir.

```bash
python3 scripts/orbit_import_words.py --source words/orbit-curated-v1.tsv
python3 scripts/orbit_import_words.py --source words/orbit-curated-v1.tsv --apply
```

İkinci komut yeni projenin yerel `orbit_bundle` veritabanına yazar. Tekrar çalıştırıldığında editörün verdiği `status` ve `blockReason` kararları korunur. Kelime kaynağında değişiklik yapıldığında aynı kontrol ve import tekrar çalıştırılabilir.

## Zemberek ile aday genişletme

`sources/zemberek/` altında sürümü ve SHA-256 değeri sabitlenmiş Apache 2.0 lisanslı ana sözlük bulunur. Aşağıdaki komut yalnızca 3–6 harfli, Türkçe alfabeye uyan isim/sıfat/zarf adaylarını çıkarır; mevcut kürasyon listesiyle karşılaştırır. Büyük listede 10.674 yeni aday, ilk A1 inceleme dosyasında 382 aday vardır. A1 etiketleri mevcut `orbit-a1-c1-draft.tsv` dosyasından **öneri** olarak gelir; otomatik onay değildir.

```bash
python3 scripts/orbit_zemberek_candidates.py
```

Çıktılar `zemberek-candidates.tsv`, `zemberek-review-a1.tsv` ve `zemberek-report.json` dosyalarıdır. Çalışan MongoDB'deki mevcut kayıtlarla da karşılaştırmak için `--mongo-uri` ekleyin. Hiçbir kelime bu komutla veritabanına yazılmaz. İncelenecek küçük bir seçkiyi ayrı TSV'ye alın; `cefrSuggestion` yerine editörün doğruladığı `cefrLevel` (A1–C1) alanını yazın. `scripts/orbit_import_words.py` bu dosyayı önce kuru çalıştırır, `--apply` ile yalnız yeni kelimeleri `pending` olarak açar. Ardından yönetici panelinde yazım, anlam, ipucu, zorluk ve hedef kitle uygunluğu incelenip uygun kayıtlar `ok` yapılır. Günlük ve Battle üreticileri yalnız `ok` ve CEFR bilgisi bulunan kelimeleri kullanır.

### 10.674 adayın proje kaynaklarıyla incelemesi

`scripts/orbit_review_candidates.py`, tüm adayları mevcut CEFR taslağı, açık dışlama/çelişki listeleri, paketlenmiş 100 Battle bulmacası ve mevcut ipuçlarıyla karşılaştırır. 395 kelimenin **her biri** Battle havuzunda zaten kullanılmıştır; ipucu ve çelişkisiz CEFR taslağı vardır. Bu kelimeler `orbit-reviewed-v2.tsv` içe aktarma kaynağına alınmıştır. `zemberek-review-decisions.tsv` her adayın kararını ve gerekçesini, `zemberek-review-report.json` toplamları içerir. 10.278 aday ek kanıt ve editör incelemesi için bekler; açık dışlama listesindeki 1 aday engellidir. Bu işlem sözlük eşleşmesini veya taslak CEFR değerini nihai editör onayı saymaz.

```bash
python3 scripts/orbit_review_candidates.py
python3 scripts/orbit_import_words.py --source words/orbit-reviewed-v2.tsv
python3 scripts/orbit_import_words.py --source words/orbit-reviewed-v2.tsv --apply
```

Son komut yerel `orbit_bundle` MongoDB çalışıyorsa seçilen kelimeleri `pending` durumunda ekler; mevcut kayıtların editör durumunu korur. İpuçları `battle-clues.json` dosyasında ve lisans notu `BATTLE_CLUES_LICENSE.md` içindedir. Yeni TDK anlamı veya ipucu alınmamıştır. Uygunluk ve CEFR seviyesi yönetici panelinde son kez kontrol edildikten sonra `ok` durumu verilir.

## TDK anlamları

Orbit için TDK kullanım lisansı bulunmuyor. Bu incelemede TDK servisi çağrılmadı; TDK anlamları saklanmadı veya oyunculara sunulmadı. Mevcut `scripts/orbit_tdk_lookup.py` aracı bu akışın parçası değildir ve lisans koşulları netleşmedikçe çalıştırılmamalıdır. Oyuncuya gösterilecek ipuçları için mevcut lisans notuna uygun içerik veya özgün yazılmış metin kullanılmalıdır.

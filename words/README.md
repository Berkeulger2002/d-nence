# Orbit başlangıç kelimeleri

## 2026-12-28 kelime elemesi ve CEFR incelemesi

Kullanıcının `orbit_removed_report.json` raporundaki 161 kelime yerel MongoDB'den
çıkarıldı. Tam kayıt yedeği silmeden önce `/private/tmp` altına JSONL olarak
alındı. `orbit_review_candidates.json` içindeki 1.103 farklı kelime yalnızca
yazım ilişkileri nedeniyle ek inceleme adayıdır; bu listede görünmek otomatik
olarak silinme veya engellenme gerekçesi değildir.

`orbit_cefr_review.json` kalan 12.540 kelimeyi içerir. `zipf` ve `freq_hint`
wordfreq Türkçe verisinden hesaplanan **ön eleme ipuçlarıdır**. Puan 0 ise
`NO_DATA` yazılır; sıklık verisi bulunmayan kelime C2 kabul edilmez.
`draft_suggestion` eski, doğrulanmamış A1-C1 taslağıdır. `review_flags`
benzer yazım ve ek biçimi kontrollerini taşır. `pos` bütün kelimelerde
Türkçe sözcük türüdür. `cefrLevel` yalnız doğrulanmış seviye için ayrılmıştır:
kullanıcının açık örnek çizelgesindeki 51 kelime etiketlenmiştir; bunların 8
`C2_DROP` örneği veritabanında `blocked` durumundadır. Kalan 12.489 kelimenin
`cefrLevel` alanı boş bırakılmıştır.
Gündelik kullanım, somutluk, konu alanı, ipucunda kullanılacak anlam ve
oyuna uygunluk sözcük başına incelenmeden bu ipuçları kesin etiket olarak
MongoDB'ye yazılmaz. Mevcut `tier` değerleri bu inceleme tamamlanıncaya
kadar önceki geçici sınıflandırmayı yansıtır.

```bash
.venv/bin/python -m pip install -r generator/requirements.txt
.venv/bin/python scripts/orbit_remove_report_words.py
.venv/bin/python scripts/orbit_remove_report_words.py --apply
.venv/bin/python scripts/orbit_prepare_cefr_review.py
.venv/bin/python scripts/orbit_apply_cefr_labels.py
.venv/bin/python scripts/orbit_apply_cefr_labels.py --apply
```

İlk çıkarma komutu kuru çalışmadır; `--apply` tam kayıt yedeği aldıktan sonra
rapordaki kelimeleri siler. Tekrar çalıştırıldığında yeni silme yapmaz.
İnceleme komutu MongoDB'yi yalnız okur ve `orbit_cefr_review.json` dosyasını
yeniden üretir. Elle doldurulmuş dosyanın üzerine yazmadan önce yedek alın.
Son iki komut, inceleme JSON dosyasındaki `cefrLevel` etiketlerini önce kuru
çalışmayla gösterir, sonra tam kayıt yedeği alarak MongoDB’ye uygular. Dosya
MongoDB kelimeleriyle birebir aynı sözcükleri ve satır sayısını taşımalıdır.
`C2_DROP` kelimeler engellenir; boş etiketler değiştirilmez.

## Yerel üretim havuzunu etkinleştirme

Admin panelindeki eski günlük/Battle üreticileri yalnız `status: ok` kayıtları
okur. Zemberek havuzunu oyuna almak için aşağıdaki komut önce kuru çalışma
özeti çıkarır, `--apply` ile yalnız bu kaynaktaki `pending` kayıtları etkinleştirir.
Elle engellenmiş veya başka kaynaktan gelen kayıtları değiştirmez. Uygulamadan
önce eski kayıtların JSONL yedeği `/private/tmp` altına yazılır.

```bash
.venv/bin/python scripts/orbit_activate_zemberek_pool.py
.venv/bin/python scripts/orbit_activate_zemberek_pool.py --apply
```

Zorluk 1/2/3 sıklık sırasındaki ilk 5.000 / 5.001–15.000 / geri kalan
kelimeler olarak atanır. Sıklık sırası olmayanlar 3 sayılır. Bu etiketler
**CEFR değildir**; `cefrLevel` boş kalır. Sıklık sırası olmayan zor kelimelerin
oyuncu uygunluğu garanti edilmez; yayınlanacak adaylar editörce
incelenmelidir. Üreticiler `ok` kayıtların `tier` değerini kullanır; eski günlük tahta 3–6, Battle tahta 2–6 harf kullanmayı
sürdürür. 7 harfli kayıtlar Mongo havuzunda bulunur ama eski tahta şablonlarına
girmez. Bu işlem TDK'ye istek atmaz.

## Eski Orbit kelimelerini birleştirme

`orbit-curated-v1-review.json` içindeki onaylı 590 kelime ile ipuçlu eski
Battle havuzundan seçilmiş `orbit-reviewed-v2.tsv` kelimeleri yerel Mongo'ya
birleştirilir. Kürasyon zorluğu önceliklidir. `orbit-a1-c1-draft.tsv` içindeki
çelişkisiz etiketler yalnız **zaten var olan** kelimelerin oyun `tier` değerini
hesaplamak için kullanılır; `cefrLevel` alanına yazılmaz. Engellenmiş kayıtlar
korunur. İlk komut kuru çalışma yapar; ikincisi değişecek kayıtları önce
`/private/tmp` altında yedekleyip sonra yazar.

```bash
.venv/bin/python scripts/orbit_merge_legacy_words.py
.venv/bin/python scripts/orbit_merge_legacy_words.py --apply
```

Bu işlem kolay ve orta havuzu eski insan seçkisiyle büyütür. Kaynaklarda
olmayan yeni kelimelere yalnız uzunluk veya tahminî sıklıkla kolay etiketi
verilmez. Yayınlanacak tahta adayları admin tarafından incelenmelidir.

## GDD 10.3 ve 2–7 harfli geniş havuz

`Orbit_GDD_v0.1` bölüm 10.3, Zemberek ana sözlüğünü, beş Zemberek dışlama
dosyasını ve FrequencyWords sıklık listesini tarif eder. GDD'nin kendi üretim
kuralı 3–6 harftir; Orbit için istenen yeni aday kapsamı **2–7 harf** olarak
uygulanmıştır. Sabitlenmiş açık kaynak dosyaları `sources/zemberek/` ve
`sources/frequencywords/` altındadır; kaynak kayıtları ve lisansları kendi
`SOURCE.md` dosyalarındadır.

`orbit-zemberek-2-7-candidates.tsv` tüm 2–7 harfli adayları içerir. Zemberek
girdileri içinden isim, sıfat, zarf ve sözlük biçimindeki fiiller alındı;
â/î/û sadeleştirildi, beş dışlama listesi ve mevcut açık dışlama dosyası
uygulandı. Sonuç **12.327 adaydır**. Sıklık listesi bulunanlarda `rank` ve
GDD eşiklerine göre `tier` yazıldı; 2.916 kelime ilk 30.000 sıradadır.
Geri kalanlar da havuzdadır; sırf sıklık nedeniyle silinmedi.
`gddRankEligible=yes` yalnız sıklık koşulunu gösterir, editör onayı değildir.
GDD'nin ayrı editör engel listesi elde olmadığı için ilk içe aktarımda
kelimeler `pending` başlar. Aşağıdaki yerel etkinleştirme komutu bu kaynağın
bekleyen kelimelerini `ok` yapar; üretilen seviye adayları admin incelemesinden
geçer.

```bash
python3 scripts/orbit_build_zemberek_pool.py
python3 scripts/orbit_import_words.py --source words/orbit-zemberek-2-7-candidates.tsv --insert-only
python3 scripts/orbit_import_words.py --source words/orbit-zemberek-2-7-candidates.tsv --insert-only --apply
```

Son komut yalnızca yerel `orbit_bundle` MongoDB çalışırken yeni kayıt açar;
mevcut kelimelerin editör kararlarına ve diğer alanlarına dokunmaz. 2–7
harfli aday havuzu oluşturulmuştur; mevcut günlük ve Battle bölüm
üreticilerinin 3–6/2–6 harfli tahta sınırları ayrıca güncellenmelidir.
`orbit-zemberek-2-7-excluded.tsv`, dışlanan 3.326 eşleşmeyi hangi dosyanın
etkilediğiyle gösterir. Kişi/yer adıyla aynı yazılan yaygın sözcükler de bu
dosyada olabilir; editör ayrı değerlendirmelidir. `orbit-zemberek-2-7-report.json`
tüm sayımları ve kaynak SHA-256 değerlerini tutar. Bu işlem TDK sitesini çağırmaz.

`orbit-curated-v1.tsv`, GDD kaynakları bu projede bulunmadan önce elle seçilmiş 3–6 harfli Türkçe kelimelerin ilk kaynağıydı. Yeni 2–7 harfli havuzun yerine geçmez. Bu ilk liste dış bir sözlükten topluca kopyalanmadı ve TDK sitesine toplu istek yapılmadı.

`tier` değerleri editörün ilk zorluk tahminidir: 1 daha kolay, 2 orta. Ölçülmüş sıklık sırası bulunmadığından `rank` bilerek boş bırakılır. Yazım, anlam ve hedef kitle uygunluğu panelde gözden geçirilmelidir. İçe aktarma yeni kelimeleri `pending` yapar; yalnızca `ok` olanlar üreticide kullanılır.

`orbit-curated-v1-review.json` bu kaynağın bütün kelimelerini iki gruba ayırır. `approved` grubundaki 590 kelime, [Zemberek ana sözlüğündeki](https://github.com/ahmetaa/zemberek-nlp/blob/master/morphology/src/main/resources/tr/master-dictionary.dict) girdilerle eşleştirilerek kontrol edildi. Zemberek [Apache 2.0 lisanslıdır](https://github.com/ahmetaa/zemberek-nlp/blob/master/LICENSE). Eşleşmeyen 27 kelime `pendingReview` içindedir; bir kısmı geçerli türemiş sözcük olabilir, ancak otomatik onaylanmaz. Eşleşme tek başına oyuna uygunluk garantisi değildir.

```bash
python3 scripts/orbit_import_words.py --source words/orbit-curated-v1.tsv
python3 scripts/orbit_import_words.py --source words/orbit-curated-v1.tsv --apply
```

İkinci komut yeni projenin yerel `orbit_bundle` veritabanına yazar. Tekrar çalıştırıldığında editörün verdiği `status` ve `blockReason` kararları korunur. Kelime kaynağında değişiklik yapıldığında aynı kontrol ve import tekrar çalıştırılabilir.

## Zemberek ile aday genişletme

İlk sürümün Zemberek komutu yalnızca 3–6 harfli, Türkçe alfabeye uyan isim/sıfat/zarf adaylarını çıkarır; mevcut kürasyon listesiyle karşılaştırır. O eski kapsamda 10.674 yeni aday, ilk A1 inceleme dosyasında 382 aday vardır. Yeni 2–7 harfli havuz yukarıdaki ayrı komutla üretilir. A1 etiketleri mevcut `orbit-a1-c1-draft.tsv` dosyasından **öneri** olarak gelir; otomatik onay değildir.

```bash
python3 scripts/orbit_zemberek_candidates.py
```

Çıktılar `zemberek-candidates.tsv`, `zemberek-review-a1.tsv` ve `zemberek-report.json` dosyalarıdır. Çalışan MongoDB'deki mevcut kayıtlarla da karşılaştırmak için `--mongo-uri` ekleyin. Hiçbir kelime bu komutla veritabanına yazılmaz. İncelenecek küçük bir seçkiyi ayrı TSV'ye alın; `cefrSuggestion` yerine editörün doğruladığı `cefrLevel` (A1–C1) alanını yazın. `scripts/orbit_import_words.py` bu dosyayı önce kuru çalıştırır, `--apply` ile yalnız yeni kelimeleri `pending` olarak açar. Ardından yönetici panelinde yazım, anlam, ipucu, zorluk ve hedef kitle uygunluğu incelenip uygun kayıtlar `ok` yapılır. Günlük ve Battle üreticileri etkinleştirilmiş `ok` kayıtların zorluk `tier` değerini kullanır; CEFR etiketi zorunlu değildir.

### 10.674 adayın proje kaynaklarıyla incelemesi

`scripts/orbit_review_candidates.py`, eski 3–6 harfli adayları mevcut CEFR taslağı, açık dışlama/çelişki listeleri, paketlenmiş 100 Battle bulmacası ve mevcut ipuçlarıyla karşılaştırır. O seçkideki 395 kelimenin **her biri** Battle havuzunda zaten kullanılmıştır; ipucu ve çelişkisiz CEFR taslağı vardır. `zemberek-review-decisions.tsv` her adayın eski kararını ve gerekçesini, `zemberek-review-report.json` toplamları içerir. 10.278 aday ek kanıt ve editör incelemesi için bekler; açık dışlama listesindeki 1 aday engellidir. Bu eski seçim yeni GDD dışlama kaynaklarını kullanmaz: 395 kelimenin 128'i yeni dışlama listelerine takılır. `orbit-reviewed-v2.tsv` tarihsel inceleme kaydıdır; ham dosyanın genel içe aktarıcısıyla doğrudan yüklenmesi uygun değildir. Yukarıdaki birleştirme komutu eski Battle kelimelerini bu kayıt üzerinden seçerek ekler. GDD dışlamalarıyla homonim olan sözcükler yayın öncesinde ayrı editör değerlendirmesi ister.

```bash
python3 scripts/orbit_review_candidates.py
```

İpuçları `battle-clues.json` dosyasında ve lisans notu `BATTLE_CLUES_LICENSE.md` içindedir. Yeni TDK anlamı veya ipucu alınmamıştır. Tarihsel inceleme kaydı canlı havuzu değiştirmez; yayınlanacak seviyenin kelimeleri yönetici panelinde ayrıca kontrol edilmelidir.

## TDK anlamları

Orbit için TDK kullanım lisansı bulunmuyor. Bu incelemede TDK servisi çağrılmadı; TDK anlamları saklanmadı veya oyunculara sunulmadı. Mevcut `scripts/orbit_tdk_lookup.py` aracı bu akışın parçası değildir ve lisans koşulları netleşmedikçe çalıştırılmamalıdır. Oyuncuya gösterilecek ipuçları için mevcut lisans notuna uygun içerik veya özgün yazılmış metin kullanılmalıdır.

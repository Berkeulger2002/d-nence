# Orbit başlangıç kelimeleri

## Güncel kelime havuzu ve yaklaşık seviyeler

Kullanıcının `orbit_removed_report.json` dosyasındaki 161 kelime yedeklenip
yerel MongoDB'den çıkarıldı. `orbit_review_candidates.json` 1.103 farklı
yazım inceleme adayını içerir; benzer yazım tek başına yanlış kelime kanıtı
değildir. Kalan **12.540 kelimenin tamamı** `orbit_cefr_classified.json` içinde
aynı yazım ve sırayla bulunur. `pos` Türkçe sözcük türüdür. `cefrLevel` A1,
A2, B1, B2, C1 veya C2_DROP; `status` A1–C1 için `ok`, C2_DROP için `blocked`.
MongoDB'de tier 1=A1/A2, 2=B1/B2, 3=C1 olarak kaydedilir; C2_DROP oynanmaz.

Bu sınıflandırma **yaklaşık oyun dengesi etiketi**, doğrulanmış CEFR sözlüğü
değildir. `classificationBasis` ve `classificationConfidence` her kararın
kaynağını gösterir. Kullanıcının 51 açık referansı sabittir. Diğerleri eski
CEFR taslağı, konu örnekleri, Zemberek sözcük türü, biçim işaretleri, açık
dışlama listesi ve Zipf sıklık ipucuyla tahmin edilir. Harf uzunluğu zorluk
ölçütü olarak kullanılmaz. Zipf puanı olmayan sözcükler sırf bu nedenle
C2_DROP yapılmaz. `low` güvenli satırlar özellikle insan incelemesi ister;
bu etiketlerle üretilen günlük/Battle adayları yayın öncesi incelenmelidir.

`orbit_cefr_review.json` otomatik ipuçlarını ve ilk 51 referansı tutan kaynak
inceleme dosyasıdır. Tam sınıflandırmayı yeniden üretmek ve veritabanına
uygulamak için:

```bash
.venv/bin/python -m pip install -r generator/requirements.txt
.venv/bin/python scripts/orbit_classify_all_words.py
.venv/bin/python scripts/orbit_apply_cefr_labels.py --input words/orbit_cefr_classified.json
.venv/bin/python scripts/orbit_apply_cefr_labels.py --input words/orbit_cefr_classified.json --apply
```

Son komut değişecek tam MongoDB kayıtlarını önce `/private/tmp` altında JSONL
olarak yedekler. JSON kelimeleri ve satır sayısı MongoDB ile birebir
uyuşmazsa yazmaz. Tekrar uygulama değişiklik üretmez. İnceleme dosyasını
yeniden oluşturmak için `scripts/orbit_prepare_cefr_review.py` kullanılabilir;
yaklaşık etiketleri doğrulanmış seviye olarak geri okumaz. Elle düzenlenmiş
JSON'un üzerine yazmadan önce yedek alın. Eski çıkarma işlemini tekrar
kontrol etmek için `scripts/orbit_remove_report_words.py` kuru çalıştırılabilir.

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

Bu **eski etkinleştirme komutu**, zorluk 1/2/3 değerini sıklık sırasındaki
ilk 5.000 / 5.001–15.000 / geri kalan kelimeler olarak atıyordu. Sıklık sırası olmayanlar 3 sayılır. Bu eski etiketler
**CEFR değildir**; güncel MongoDB etiketleri yukarıdaki yaklaşık sınıflandırmadan gelir. Sıklık sırası olmayan zor kelimelerin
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

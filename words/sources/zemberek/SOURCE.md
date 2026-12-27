# Zemberek kaynak kaydı

- Kaynak: https://github.com/ahmetaa/zemberek-nlp/blob/62ed4bdf448441e4e4d41309073de860d423db03/morphology/src/main/resources/tr/master-dictionary.dict
- Commit: `62ed4bdf448441e4e4d41309073de860d423db03`
- SHA-256: `7d4d4eaf9e9d1a337f8b75fdac4c7d8fc82ee24aa138af5221f7514ae527a01f`
- Lisans: kaynak depodaki `LICENSE` dosyası, Apache License 2.0.

Sözlük girdileri aday üretimi için kullanılır. Orbit'e otomatik kelime onayı veya TDK anlamı sağlamaz.

GDD 10.3'te sayılan `tdk-obsolete.dict`, `proper.dict`, `person-names.dict`,
`locations-tr.dict` ve `abbreviations.dict` aynı Zemberek commit'inden alındı.
Adında TDK geçen dosya **Zemberek deposunun bir dışlama listesidir**;
`sozluk.gov.tr` servisine istek yapılmadı. Dosyalar değiştirilmeden saklanır.
Her dosyanın SHA-256 değeri `orbit-zemberek-2-7-report.json` raporundadır.
Bu listeler aday havuzundaki eşleşmeleri dışlamak için kullanılır.

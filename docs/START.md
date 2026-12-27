# Orbit Bundle başlangıç planı

## Eldeki temel

Bu proje günlük oyun, Battle, yönetici paneli ve içerik üreticisinin mevcut kaynaklarını içerir. İlk kopyada eksik `BattleService.sendChat` uygulaması tamamlandı; hazır mesaj yalnız aktif maç katılımcısı ve listelenmiş mesaj için kaydedilir, emoji ile aynı bekleme süresini kullanır. Eski çalışma ağacındaki güncel Battle havuzu da kopyaya dahildir.

## İlk teslimatlar

1. **Çalışan temel:** Backend ve frontend derlemesi; yerel Mongo ile günlük oyun, Battle ve yönetici akışı kısa doğrulaması.
2. **Günlük tema:** `docs/design/Orbit_Bundle_Tema_Prototip.html` tasarımını gerçek React günlük ekranına taşıma. Bölüm tarihi, tahta, hamle, arşiv ve istatistikler mevcut API'den gelmeli. Mobil ve masaüstü görünüm kontrol edilmeli.
3. **Battle tema:** Aynı görsel dilde lobi, canlı maç, süre, skor, joker, sohbet ve sonuç ekranları. Battle prototipindeki yer tutucular gerçek özellik sanılmamalı.
4. **Bundle uyarlaması:** Onaylanan kimlik, profil/ödül, multiplayer ve dağıtım sözleşmelerini bağlama; veri sahipliği ve taşıma kararını uygulama.

## Ekipten netleşecek kararlar

- Oyuncu kimliği ve token kaynağı.
- Günlük/Battle sonuçları ile profil ve ödüllerin sahibi.
- Ortak multiplayer servisinin kullanılıp kullanılmayacağı.
- Mevcut verinin taşınıp taşınmayacağı ve hedef dağıtım ortamı.

Referans dokümanlar önceki durumun kaydı ve önerileridir; bu kararların onayı yerine geçmez.

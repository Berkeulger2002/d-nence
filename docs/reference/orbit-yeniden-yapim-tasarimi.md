# Orbit — Bundle sistemine uyarlama taslağı

**Durum:** İnceleme taslağı; uygulama kararı veya kod değişikliği değildir.  
**İnceleme tarihi:** 25 Aralık 2026.  
**Mevcut oyun kaynağı:** `/Users/bundle/IdeaProjects/orbit-battle-staging`, `main`, `5645e9b` (24 Aralık 2026). Bu çalışma ağacında commit dışı değişiklikler de var; aşağıdaki davranışlar yeniden geliştirmeye başlamadan önce temiz bir revizyonda doğrulanmalı.  
**Şirket referansları:** [dailywords-backend / master-wordle-prod](https://github.com/bundlegamehub/dailywords-backend/tree/master-wordle-prod) için `/Users/bundle/Downloads/dailywords-backend-master-wordle-prod` klasörü; [crosswords-multiplayer-backend](https://github.com/bundlegamehub/crosswords-multiplayer-backend) için `/Users/bundle/Downloads/crosswords-multiplayer-backend-main.zip` arşivi okundu. GitHub bağlantısı özel depolarda hâlâ 404 veriyor. Yerel kopyalar `.git` taşımadığından gerçek commit SHA ve uzaktaki son durum doğrulanmadı. Aşağıdaki “hedef” maddeleri öneridir; iki repo arasındaki farklar tek bir Bundle standardı varmış gibi yorumlanmamalıdır.

## 1. Amaç ve sınır

Orbit, Türkçe harf takası ile kelime tamamlama oyunudur. Yeni sürümün amacı günlük tek oyunculu ve çevrimiçi iki oyunculu oynanışı Bundle'ın kimlik, profil, oyun kaydı, ödül, yönetim ve işletim düzenine uyarlamaktır. İlk aşamanın çıktısı onaylı ürün kuralları, entegrasyon sözleşmeleri, veri modeli, ekran akışları ve test ölçütleri olmalıdır. Uygulamaya, bu sözleşmeler ekip tarafından kararlaştırıldıktan sonra geçilir.

Bu taslak yeni bir oyun mekaniği kararı vermez. Mevcut oyunun davranışını kaydeder, belirsiz şirket entegrasyonlarını açık bırakır.

## 2. Oyuncunun gördüğü ürün

### 2.1 Günlük tek oyunculu oyun

- Her gün İstanbul takvimine göre yayımlanan bir bulmaca vardır. Mevcut üretici aday başına **5 kelime**, 3–6 harf, 15–20 oynanabilir hücre, `par` ve hamle bütçesi üretir. Bunlar yeniden yapım için başlangıç kurallarıdır; içerik ekibiyle kesinleştirilmeli.
- Oyuncu iki yer değiştirebilir harfi seçer. Doğru konumdaki taşlar kilitlenir. Taş durumları: doğru konum, doğru kelimede başka konum, başka yerde. Kesişen sözcükler ve tekrarlanan harfler aynı kural motorunda hesaplanır.
- Başlangıç, hamle ve bitiş akışı ayrıdır. Bitmiş sonuç sunucuda doğrulanır. Günlük sonuç, bölüm tarihi ve revizyonuyla ilişkilidir. Arşivden önceki günler oynanabilir; bugün/dün ve daha eski tarihler için mevcut API ayrı yollar kullanır.
- Hamle hakkı, sonuç, istatistik ve arşiv ekranı vardır. Ek hamle için host reklam ödülü köprüsü tanımlanmıştır. Bundle uygulamasının gerçek reklam/ödül sözleşmesi doğrulanmalıdır.

### 2.2 Battle / çevrimiçi iki oyunculu oyun

- Mevcut havuz **6×6 sınırı içinde, tam 7 kelimelik, 18–25 hücreli** bölümler kullanır. Günlük bölümlerden ayrı havuz ve oyuncu geçmişi tutulur.
- Oyuncu rastgele eşleşme arayabilir veya kullanıcı adına davet gönderebilir. 10 saniye içinde eşleşme bulunmazsa bot atanır. Davet kabul, ret, iptal ve maç sonrası rövanş akışı vardır.
- Ortak tahta sunucudadır. Her oyuncu sırayla iki harfin yerini değiştirir; sıra süresi mevcut ayarda 15 saniyedir. Doğru yeni harf bulunan hamle bir defalık ek tur verebilir. Tahta tamamen çözülünce maç biter. Sürekli süre aşımı, çekilme ve bağlantı kopması da bitiş nedenleridir. Sabit toplam hamle sınırı yoktur.
- Mevcut varsayılan puan: yeni doğru harf başına **2**, tamamlanan kelime başına **6**. Geçerli hamlede ilk 5 saniye içinde **+2**, 5–10 saniyede **+1** hız bonusu verilir; bot hız bonusu almaz. Puanı istemci değil sunucu hesaplar. Eşitlikte kazanan koltuğu `-1` olur.
- Her oyuncunun bir baykuş ipucu ve bir harf jokeri hakkı vardır. Baykuş için kelime tahta üzerinden seçilir; ipucu hangi sözcüğe ait olduğu görülecek şekilde gösterilir. Harf jokeri seçilen yanlış harfin uygun takasını yapar.
- Tahtanın boyutu ve konumu puan bildirimi ya da joker görünümünde sıçramamalı; bildirimler tahtayı örtmemelidir. Aktif oyuncunun rengi tahtanın çevresinde okunur, ancak harf durumlarını bastırmaz. Mobil ve web ayrı kabul testleri gerektirir.
- Maç bitince skor, bitiş nedeni ve hamle zaman çizelgesiyle tahta üzerinde tekrar gösterilir. Seçili hamlede değişen iki hücreyi hamleyi yapan oyuncunun rengi işaretler.
- Emoji ve sınırlı hazır mesaj aynı maç WebSocket'i üzerinden gider. Mevcut sürümde hazır mesaj kaydı MongoDB'dedir; serbest metin sohbet kapsamda değildir. Emoji ve mesaj kimliklerinin istemci/sunucu listeleri eşleşmeli, aralık sınırları sunucuda uygulanmalıdır.

## 3. Mevcut teknik parçalar

| Parça | Mevcut görev | Yeni sürümde karar |
| --- | --- | --- |
| React + TypeScript + Vite `frontend/` | Günlük, Battle, admin, host köprüsü | Bundle web/WebView kabuğu, stil ve navigasyon sözleşmesi |
| Spring Boot `backend/` | Oyun kuralları, günlük ve Battle API, sonuç kontrolü | Hangi servis kendi kalacak, hangisi ortak servise bağlanacak |
| MongoDB | Bölüm, kelime, maç, davet, profil, geçmiş, istatistik | Ortak küme/veritabanı, sahiplik, indeks ve taşıma planı |
| Python `generator/` | Onaylı kelimelerden aday bölüm üretimi | Editör süreci, otomasyon, yayına alma yetkisi |
| Host köprüsü | Oyuncu tokenı, premium, güvenli alan, reklam, oyun olayları | Bundle'ın gerçek SDK/mesaj sözleşmesiyle eşleme |
| HTTP + WebSocket | Durum/hamle/işlem API'si ve canlı olaylar | Gateway, WebSocket yönlendirme, ölçekleme ve yeniden bağlanma |

### Önemli kaynak girişleri

- Ortak tahta kuralı: `backend/src/main/java/com/bundle/orbit/game/GameRules.java`, `frontend/src/game/game.ts`.
- Günlük: `level/web/LevelController.java`, `run/AttemptPlayController.java`, `run/ResultVerifier.java`, `frontend/src/game/`.
- Battle: `battle/BattleRules.java`, `BattleService.java`, `BattleChallengeService.java`, `BattleController.java`, `BattleChallengeController.java`, `BattleSocketHandler.java`, `BattleEvents.java`, `frontend/src/battle/`.
- İçerik: `generator/`, `words/`, `admin/levels/`, `admin/words/`.
- Host bağlantısı: `frontend/src/host/bridge.ts`, `backend/src/main/java/com/bundle/orbit/auth/HostTokenVerifier.java`.

## 4. Şirket repolarında doğrulanan yapı

### 4.1 DailyWords backend

`README.md` ve `CLAUDE.md`'ye göre aynı Java 17 / Spring Boot uygulamasında Wordle TR (`/dailywords`) ve Wordle Rush (`/wordle-rush`) bulunur. Wordle TR ve Mix ayrı branch/servis olarak dağıtılır; verilen `master-wordle-prod` kopyası Wordle TR hattıdır. MongoDB'de `dailywords` veritabanı kullanılır; Rush `user` koleksiyonunu paylaşır. Wordle TR için `register-user`, `start-level`, `check-word`, `update-user-score`, özet/dağılım ve arşiv API'leri mevcuttur (`DailyWordsController.java`, `ArchiveController.java`). Bu uçlar Orbit'in harf takası kurallarını otomatik desteklemez; doğrudan aynı istek gövdelerini kullanacağı varsayılmamalı.

Wordle Rush'ın kendi `docs/wordle-rush/api.md`, `mongo-schema.md`, `level-rules.md` ve Postman sözleşmesi vardır. Rush'ta sunucu süreyi, raundu ve doğru yanıtı yönetir; güncellemeler atomik yapılır. Şirketin oyun için **önce sözleşme, sonra kod** yaklaşımına iyi örnektir. Wordle TR yanıtları `BundleApiResponse<T>` ile sarılır; Orbit API tasarımında hangi yanıt biçiminin beklendiği ayrıca kararlaştırılmalı.

DailyWords `README.md`, oyunların ECS üzerinde games gateway arkasında çalıştığını, dağıtımın manuel GitHub workflow'larıyla yapıldığını anlatır. Premium kararının `register-user` aşamasında gateway veya user-device kaynağına bağlı olabildiği, üretim/staging ayarının altyapı tarafından sağlandığı yazılıdır. Orbit'in şu anki `host.*` token ve reklam kanıtı bu davranışla aynı değildir; kimlik/ödül sözleşmesi yeniden tasarlanmalı. Testler Docker ile MongoDB başlatır; deploy workflow'u kendi başına test çalıştırmaz. Staging kapanma saatleri nedeniyle yeşil deploy sonucu tek başına çalışan servis kanıtı sayılmaz.

### 4.2 Crosswords multiplayer backend

`README.md` ve `AGENTS.md`'ye göre Kotlin / Spring Boot servisidir. `com.bundlegames.crosswords.multiplayer` bulmaca motorunu, `com.bundlegames.multiplayer.platform` ise oda, eşleştirme, maç oturumu, rating, sohbet, arkadaşlık, profil ve WebSocket'i taşır. Bu ayrım Orbit'in kendi oyun motoru ile çok oyunculu çevresini tasarlamak için güçlü bir referanstır; bu servisin Orbit'i eklenti olarak kabul ettiğine dair bir sözleşme görülmedi.

- `RoomController.kt` içinde `/mp/rooms/join-any`, oda katılma, hazır olma, başlatma ve çıkma akışları var. `docs/duello-matchmaking.md` eşleştirme yarışlarını tek atomik Mongo yazımı ve benzersiz indeksle çözüyor; bot devralması bu oyunda 30–36 saniye. Orbit'in 10 saniye kuralı ayrı ürün kararı olarak korunabilir.
- `CrosswordsMatchController.kt` aktif maç, durum ve tur API'sini; `RematchController.kt` ayrı rövanş pazarlığını sunuyor. `docs/rematch.md`: `GET` ile durum, `POST` ile `REQUEST/ACCEPT/DECLINE/CANCEL/LEAVE`, tekil `requestId`, 30 saniyelik teklif süresi ve yarım kalmış başlangıcı toparlama. Orbit'teki aynı anda rövanşa basma sorunu için incelenecek model budur.
- `MatchController.kt` tek kullanımlık WebSocket bileti verir; `MatchWebSocketHandler.kt` ve `MatchWebSocketBroker.kt` maç olaylarını taşır. `docs/operations.md` çoklu instance için MongoDB'de kalıcı durum, ShedLock ile işler ve açıldığında Redis/Valkey fan-out anlatır. Orbit'in bellek içi `BattleEvents` tasarımı bunun yerine doğrudan taşınamaz.
- `docs/match-chat.md` emoji, hazır yanıt ve serbest metin için maç katılımcısı kontrolü, premium erişim, hız/tekrar/toplam limit, moderasyon, sohbet yasağı ve kayıt süresi tanımlar. Orbit'in hazır mesajları daha dar kapsamlıdır; ayrı onay olmadan serbest metne genişletilmemeli.
- `README.md` kimlik için debug header, edge header veya Firebase bearer yollarını listeler. Aynı belge bugün edge `X-User-Id` başlığının üretimde güvenildiğini ve açık yük dengeleyici nedeniyle bunun istemcinin iddiası olabildiğini açıkça söylüyor. Orbit için bu güven varsayımı kopyalanmamalı; gateway erişimi veya doğrulanmış token konusunda ekip kararı alınmalı.
- Crosswords tarafında Mongo indeksleri kodda oluşturulurken DailyWords tarafında indeksler Atlas'ta elle yönetilir. Bu iki farklı işletim kuralından hangisinin Orbit için geçerli olacağı belirlenmeli.

### 4.3 Eşleme ve seçimler

| Konu | DailyWords kopyasında görülen | Crosswords multiplayer kopyasında görülen | Orbit için netleştirilecek |
| --- | --- | --- | --- |
| Kimlik | `register-user`, gateway premium / user-device, ortak `user` | Edge header veya Firebase; WebSocket bileti | Tek doğrulanmış oyuncu kimliği ve token kaynağı |
| Günlük | Günlük oyun, arşiv, istatistik, Rush sözleşmeleri | Günlük oyun sahibi değil | Orbit günlük sonucu nerede saklanacak; mevcut Wordle verisiyle çakışma |
| Multiplayer | Rush ayrı oyun; Orbit Battle API'si yok | Oda, eşleştirme, bot, rövanş, rating, sohbet | Platform modülleri kullanılacak mı, ayrı Orbit servisi mi |
| Canlı durum | Rush için sunucu otoritesi | WebSocket bileti, Mongo durum, opsiyonel Redis fan-out | Olay sözleşmesi ve çoklu instance planı |
| Yanıt/hata | `BundleApiResponse<T>` ve Rush kodları | `status/message/code/timestamp` JSON | Orbit'in hangi sözleşmeye uyacağı |
| Veri/indeks | `dailywords` DB, Atlas'ta manuel indeks | Mongo canlı maç verisi, startup indeksleri | Veri sahipliği, indeks işletimi ve göç |
| Çalışma/dağıtım | Java 17, ECS, gateway | Kotlin/JDK 25, ECS, doğrudan LB | Yeni servis/branch, CI ve gateway sınırı |

**Mimari karar önerisi:** Orbit'in tahta ve puan kuralları ayrı bir oyun alanı olarak kalmalı. Şirketin oda, kimlik, rövanş, sohbet ve dağıtım modelleri referans alınmalı; mevcut crosswords paketleri Orbit koduna doğrudan taşınacağı varsayılmamalı. Hangi servis ve veri tabanının sahibi olacağı müdür/mentor ile kararlaştırılmalı.

## 5. Hedef sözleşme taslağı

### Kimlik ve oturum

Bundle uygulaması oyuncu kimliğinin tek kaynağı olmalı. Backend her HTTP ve WebSocket isteğinde aynı oyuncuyu doğrulamalı; istemciden gelen `userId`, skor, çözüm veya oyuncu koltuğu güvenilir kabul edilmemeli. Misafir erişimi gerekiyorsa ayrı kimlik ve yükseltme akışı yazılmalı. Token ömrü, yenileme, çıkış ve birden çok cihaz davranışı şirket repolarına göre kesinleştirilmeli.

### Günlük oyun verisi

`puzzleId`, `revision`, tarih, dil, hücreler, kelimeler, başlangıç, çözüm ve bütçe değişmez bir bölüm revizyonu oluşturur. Yayın sonrasında acil değiştirme yapılırsa eski oyuncu sonuçlarının hangi revizyona bağlanacağı açık olmalı. Sonuç kaydı idempotent olmalı; aynı gün ve revizyon için çift ödül yaratmamalı.

### Battle durum makinesi

`WAITING → ACTIVE → FINISHED` ana akıştır; arama iptali `CANCELLED` olur. Bir oyuncunun aynı anda en çok bir açık maçı olmalıdır. Her hamle `matchId`, tekil `moveId` ve `expectedVersion` taşır. Sunucu sıra, süre, tahta, joker hakkı ve puanı atomik günceller. Yinelenen `moveId` aynı sonucu döndürür; eski sürüm güvenli hata verir. Rövanş iki oyuncu aynı anda basınca tek davet/maç yaratmalıdır. 10 saniyelik bot devralma ile insan eşleşmesinin yarış durumu tanımlanmalıdır.

### Canlı olaylar ve sohbet

HTTP komut/son durumun kaynağı, WebSocket değişiklik bildiriminin taşıyıcısı olmalı. İstemci yeniden bağlanınca son maç durumunu HTTP'den alabilmeli. `CHANGED`, `emote.sent` ve `chat.sent` olayları için sürüm, maç kimliği ve sıra numarası belirlenmeli. Hazır mesajlar yalnız izinli kimliklerden seçilmeli, oyuncu/aktif maç doğrulanmalı ve spam sınırı sunucuda tutulmalı. Serbest metin açılacaksa moderasyon, saklama süresi, engelleme ve şikâyet akışı ayrıca tasarlanmalı.

### Veri ve içerik

Mevcut koleksiyonlar: `words`, `levels`, `runs`, `daily-stats`, `battle-levels`, `battle-matches`, `battle-player-history`, `battle-profiles`, `battle-invites`, `battle-chat-messages`. Yeni şemada alan sahipliği, indeks, saklama süresi ve veri taşıma planı yazılmalı. Kelime kaynağı ile kelime anlamı ayrılmalı: Zemberek aday doğrulama için kullanılabilir; TDK anlamları kullanım koşulları ve hız sınırı gözetilerek yalnız eksik kelimeye alınabilir. Sadece editör onaylı kelimeler bölüme girmeli. Günlük tekrar kuralı ve Battle tekrar sıklığı ayrı ayarlanmalı.

### Ölçek ve işletim

Mevcut `BattleEvents` bağlantıları uygulama belleğinde tutar; çoklu backend instance için ortak olay dağıtımı veya tek-instance işletim kararı gerekir. Eşleştirme, timeout ve bot görevleri birden fazla instance üzerinde yarışmayacak şekilde tasarlanmalı. İzlenecek ölçüler: eşleşme süresi, bot oranı, aktif maç, tur zaman aşımı, bağlantı kopması, tamamlanma, geçersiz hamle, WS hata ve gecikmesi. Yönetici işlemleri denetlenebilir olmalı; staging ve üretim verisi ayrılmalı.

## 6. Ekran ve akış envanteri

1. Bundle içinden açılış, token alma, yükleme ve erişim hatası.
2. Günlük oyun: bölüm açma, harf seçme/takas, kelime durumu, joker/ek hak, bitiş, arşiv, istatistik.
3. Battle lobi: kullanıcı adı, çevrimiçi davet, arama, iptal, bot devralma.
4. Aktif maç: kimin sırası, zaman, skor, değişen harf animasyonu, jokerler, ses, bildirim, emoji/hazır mesaj, çekilme.
5. Maç sonu: sonuç, bitiş nedeni, hamle tekrarı, rövanş, yeni rakip.
6. Yönetim: kelime onayı, aday üretme/oynama, günlük yayın takvimi, Battle havuzu, maç inceleme, içerik geri çekme.

Her ekran için mobil dar genişlik, masaüstü, ekran okuyucu, düşük bağlantı ve yeniden açılış davranışı tasarım ekibiyle örneklenmeli.

## 7. Kabul ölçütleri ve test matrisi

- **Kural eşitliği:** Aynı tahta ve hamle dizisi frontend önizlemesi ile backend sonucunda aynı harf durumlarını üretir; kesişme ve tekrar eden harf örnekleri dahil.
- **Günlük:** Bugün, dün, eski arşiv günü, gece yarısı geçişi, revizyon değişimi ve tekrar sonuç gönderimi çalışır.
- **Eşleşme:** İki oyuncu aynı anda arar; bot eşiğinde yarış; iki oyuncu aynı anda rövanş ister; bekleyen arama iptal edilir.
- **Tur:** Yanlış oyuncu, eski sürüm, süresi dolmuş hamle, yinelenmiş `moveId`, doğru harf ek turu, iki farklı uzunlukta kelime, puan eşitliği.
- **Bitiş:** Çözüm, çekilme, art arda süre aşımı, bağlantı kopması; maç kapandıktan sonra oyuncu yeniden maç açabilir.
- **Canlı olay:** Socket kaybı ve yeniden bağlanma, çoklu sekme, gecikmiş/ters sıralı olay; karşı tarafta emoji ve hazır mesaj görünür.
- **UI:** Puan/joker bildirimi mobilde ve webde tahtanın ölçüsünü veya yerini değiştirmez, tahtayı kapatmaz; ipucu ve seçilen kelime görünür; maç özeti işaretleri doğru oyuncu rengindedir.
- **Entegrasyon:** Geçersiz/bitmiş token, premium/ödül kanıtı, yönetici erişimi, veri ayrımı, dağıtım ve rollback.

## 8. Karar bekleyen sorular

1. Oyunun sahibi hangi Bundle servisi olacak? Günlük ve Battle aynı backend içinde mi, ayrı servislerde mi çalışacak?
2. Şirket oyuncu kimliği ve token standardı nedir? Mevcut `host.*` köprüsü kullanılacak mı?
3. Oyun skoru, profil istatistiği ve ödül/para birimi hangi serviste saklanacak?
4. Şirketin multiplayer servisi eşleştirme, soket ve rövanşı sağlıyor mu; Orbit yalnız kural motoru mu sağlayacak?
5. Bot maçı ve insan maçı istatistik/ödül açısından aynı mı sayılacak?
6. Staging/üretim altyapısı, Mongo sahipliği, çoklu instance ve olay altyapısı nedir?
7. Kelime listesi, anlam ve ipucunun editör/lisans sorumlusu kim?
8. Mevcut günlük ve Battle verisi taşınacak mı, yoksa yeni sürüm temiz başlayacak mı?
9. Şirket içi tasarım sistemi, lokalizasyon, analitik olay adları ve erişilebilirlik standardı nedir?

## 9. Kodlamadan önce teslim sırası

1. İki yerel şirket kopyasının hedef branch/commit'lerini Git geçmişi veya ekip bilgisiyle doğrula; indirilen ZIP'lerde `.git` bulunmuyor.
2. Müdür/mentor ile ürün kurallarını ve belirsiz kararları yazılı onayla.
3. API, WebSocket ve veri şemasını örnek payload'larla sürümle; sahipliği belirle.
4. Ekran prototipleri ve mobil/masaüstü kabul örneklerini hazırla.
5. Göç, test, staging ve rollback planını çıkar.
6. Ancak bundan sonra uygulama görevlerini küçük, doğrulanabilir parçalara böl.

## Kaynaklar

- Yerel mevcut oyun: `/Users/bundle/IdeaProjects/orbit-battle-staging/README.md` ve yukarıda listelenen kaynak dosyalar.
- [Dailywords backend, istenen branch](https://github.com/bundlegamehub/dailywords-backend/tree/master-wordle-prod) — yerel indirme: `/Users/bundle/Downloads/dailywords-backend-master-wordle-prod`; özellikle `README.md`, `CLAUDE.md`, `docs/wordle-rush/README.md`, `DailyWordsController.java`.
- [Crosswords multiplayer backend](https://github.com/bundlegamehub/crosswords-multiplayer-backend) — yerel arşiv: `/Users/bundle/Downloads/crosswords-multiplayer-backend-main.zip`; özellikle `README.md`, `AGENTS.md`, `docs/duello-matchmaking.md`, `docs/rematch.md`, `docs/match-chat.md`, `docs/operations.md`.

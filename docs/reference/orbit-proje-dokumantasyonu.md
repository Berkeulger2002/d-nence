# Orbit — oyun ve sistem dokümantasyonu

**Belge durumu:** Yerel kaynak koddan çıkarılmış mevcut davranış ve açık kararlar.  
**İnceleme tarihi:** 26 Aralık 2026.  
**Kapsam:** Günlük tek oyunculu oyun, içerik üretimi ve yönetimi, ayrı kopyadaki çevrimiçi Battle denemesi, veri ve API sözleşmeleri.  
**Şirket entegrasyonu:** Bundle kimlik, premium, reklam ödülü, profil ve dağıtım sözleşmeleri elde olmadığından burada şirket standardı olarak tanımlanmaz.

## 1. Kaynak ve geçerlilik

Bu çalışma alanı olan `orbit-backend/`, günlük oyunun backend, frontend ve üreticisini içerir. Battle uygulaması **bu çalışma alanında yoktur**; kardeş `../orbit-battle-staging/` çalışma ağacında incelenmiştir. O ağacın `main` dalında çok sayıda commit edilmemiş değişiklik vardır. Bu nedenle aşağıdaki Battle bölümü mevcut yerel denemenin tarifidir; birleşmiş ve dağıtıma hazır tek bir Orbit sürümünün tarifi değildir.

| Alan | Kaynak | Durum |
| --- | --- | --- |
| Günlük oyun | `backend/`, `frontend/src/game/`, `generator/` | Bu repoda mevcut |
| İçerik ve yönetici paneli | `backend/src/main/java/com/bundle/orbit/admin/`, `frontend/src/admin/` | Bu repoda mevcut |
| Battle ve Battle paneli | `../orbit-battle-staging/backend/src/main/java/com/bundle/orbit/battle/`, `../orbit-battle-staging/frontend/src/battle/` | Ayrı, değişiklik içeren yerel kopya; varsayılan olarak kapalı |
| Şirket referansları | DailyWords Java/Spring ve Crosswords Kotlin/Spring yerel kopyaları | Tasarım örneği; Orbit için bağlayıcı ortak API kanıtı değil |

**Önemli kaynak tutarsızlığı:** İncelenen Battle ağacında `BattleSocketHandler` ve bir test `battle.sendChat(...)` çağırıyor, fakat `BattleService` içinde `sendChat` metodu bulunmuyor. Hazır mesaj özelliği ve Battle derlemesi bu haliyle doğrulanmış kabul edilmemelidir. Aşağıda hazır mesajlar *tasarlanan/arayüzde görülen* davranış olarak işaretlenir.

## 2. Oyunun özeti

Orbit, Türkçe kelimelerden kurulmuş bir tahtada harflerin yerini değiştirerek çözüm oluşturmaya dayanır. Hücreler yatay ve dikey kelimeler arasında kesişebilir. Günlük modda oyuncu yayımlanmış bölümün bütün kelimelerini hamle bütçesi içinde çözer. Battle denemesinde iki oyuncu aynı tahta üzerinde sırayla oynar; sunucu hamle, süre, puan ve maç sonucunu yönetir.

```mermaid
flowchart LR
  G[Onaylı kelimeler] --> U[Python aday üretici]
  U --> P[Yönetici doğrulama ve yayın]
  P --> L[(MongoDB: levels)]
  L --> D[Günlük oyun API]
  D --> F[React oyuncu ekranı]
  F --> R[Sonuç doğrulama API]
  R --> S[(runs ve istatistikler)]
  B[Battle bölüm havuzu] --> M[Battle maç motoru]
  M --> BM[(battle-matches)]
  M --> W[WebSocket bildirimi]
```

### Terimler

| Terim | Anlamı |
| --- | --- |
| Hücre | `id`, `x`, `y` ile tanımlı oynanabilir tahta konumu. `id` 0'dan başlayarak okuma sırasında artar. |
| Kelime | `id`, `H`/`V` yönü ve sıralı hücre kimlikleri. Kesişimde aynı hücre iki kelimeye ait olabilir. |
| `solution` | Her hücrenin doğru harfi; sırası hücre `id` sırasıdır. |
| `start` | Oyunun başlangıç harfleri. Çözümdeki harflerle aynı çoklu kümeyi taşır. |
| `par` | Üreticinin hesapladığı en az takas sayısı. |
| `budget` | Günlük oyunun başlangıç hamle hakkı; güncel üretimde `par + 5`. |
| `puzzleId` / `revision` | Yayımlanmış bölümün kimliği ve sürümü. Aynı günün acil değişiminde sürüm artar. |

## 3. Ortak tahta kuralları

1. Oyuncu iki **farklı ve yerinde kilitlenmemiş** hücre seçer. Aynı harfi taşıyan iki hücre takas edilemez. Geçerli takas iki harfin konumunu değiştirir; yanlış takas da tahtada kalır.
2. Harfin durumu `IN_PLACE` (doğru hücre), `IN_WORD` (ait olduğu kelimede başka konum) veya `ELSEWHERE` (başka yerde) olabilir. Durum hesabı tekrarlanan harfleri tüketerek eşler; kesişimlerde yatay kelimeye önce bakar. Bu bir görsel ipucudur, çözüm doğrulaması tüm `letters == solution` karşılaştırmasıyla yapılır.
3. Doğru konumdaki harf kilitlidir; seçilip taşınamaz. Çözümdeki bütün hücreler doğru konuma geldiğinde tahta çözülmüştür.
4. Tahta sözleşmesi şu anda yalnız `tr` dilini ve büyük Türkçe harfleri kabul eder. Genel doğrulayıcı en fazla **6 sütun, 8 satır**; kelime başına **3–7 hücre**; sıralı, bitişik ve çakışmayan yönlü kelime hücreleri ister. Her oynanabilir hücre en az bir kelimenin parçasıdır.

Günlük frontend'in kural uygulaması [game.ts](../frontend/src/game/game.ts), sunucunun tamamlanmış günlük koşusunu doğrulaması [ResultVerifier.java](../backend/src/main/java/com/bundle/orbit/run/ResultVerifier.java) içindedir. Battle kopyası aynı mantığın Java sürümünü `game/GameRules.java` içinde kullanır. İki kaynak değiştirildiğinde ortak örneklerle aynı sonucu verdikleri test edilmelidir.

## 4. Günlük tek oyunculu oyun

### 4.1 Bölüm yapısı ve takvim

- Oyun günü **Europe/Istanbul** takvimine göre başlar. `GET /api/level/today` bugünü getirir. Günlük API bugün ve dünü kabul eder; daha eski günler arşiv yollarından açılır. Gelecekteki gün oyuncuya gösterilmez.
- Arşiv başlangıç ve sonuç yollarının kodda tanımlı alt sınırı **2026-01-01**'dir; bu yollar bugün ve dünü kabul etmez. `GET /api/archive/level` ise oturum doğrulasa da şu an aynı arşiv tarih penceresini denetlemiyor ve onaylı bir bölümü bugün için de okuyabiliyor. Bu bir sözleşme tutarsızlığıdır; istemci akışında eski günler için kullanılması, sunucu kısıtı olduğu anlamına gelmez.
- Günlük üretici aday başına **5 farklı kelime**, kelime başına **3–6 harf**, **15–20 oynanabilir hücre**, `par` için **8–11 takas** ve yaklaşık **%25 başlangıçta doğru hücre** ister. Üretim bütçesi `par + 5`'tir. Genel backend bölüm doğrulayıcısı bu üretici sınırlarının hepsini zorlamaz; yayın sürecindeki ek kontroller ve üretici ayrı sorumluluk taşır.
- Bugünkü/günlük bölüm yanıtı herkese açık ve en fazla 60 saniye önbelleğe alınabilir; süre İstanbul gece yarısını geçmez. Arşiv yanıtı `no-store` ile döner.
- Günlük `LevelPayload` bugün **`solution` alanını da istemciye gönderir**. Bu mevcut frontend'in ipucu ve yerel oyun durumu hesaplaması için kullandığı sözleşmedir. Rekabetçi veya ödüllü bir moda aynen taşınmamalıdır; Battle oyuncu görünümü çözümü göndermez.

### 4.2 Oyuncu akışı

1. Frontend host içinde açıldıysa `ORBIT_CONTEXT` bekler; bağımsız yerel kullanımda misafir oturumu açar. Host bilgisi gelmezse oyun açılışı hata verir.
2. Frontend bölümü alır, sözleşmesini doğrular, yerel ilerlemeyi bölümün parmak iziyle karşılaştırır. İlerleme tarayıcı `localStorage` içinde takas listesi, başlangıç/bitiş zamanı ve senkronizasyon durumu olarak saklanır. Bölüm değişirse eski ilerleme uygulanmaz.
3. `POST /api/start` oyuncu, tarih, `puzzleId`, platform ve uygulama sürümünü kaydeder. Aynı oyuncu, gün ve revizyon için tekrar başlangıç yeni kayıt üretmez.
4. Her geçerli takas hamle sayısını artırır. Çözüm bütçe bitmeden bulunursa `SOLVED`; ek üç hamle kullanılarak bulunursa `SOLVED_EXTRA` olur.
5. İlk bütçe çözülmeden biterse arayüz ek üç hamle teklifini gösterebilir. Kabulde host reklam sonucu/kanıtı beklenir; reddedilirse `LOST` olur. Ek üç hamle de bitip çözüm bulunmazsa `LOST` olur. Ek hamle iddiası sonuç gönderiminde sunucu tarafından kontrol edilir.
6. `POST /api/result` takas listesini baştan uygular: indeksleri, kilitli harfleri, bütçeyi ve bildirilen sonucu doğrular. `accepted=true` kayıt işleminin kabul edildiğini, `verified=true` oyun sonucunun doğrulandığını gösterir. Yalnız doğrulanan sonuçlar kullanıcı ve günlük istatistiklere eklenir.
7. Ağ kesilirse tamamlanan yerel ilerleme tekrar gönderilebilir. Aynı kaydın yinelenmesi ikinci istatistik/ödül sayımı yapmaz. Günlük sonuç, günlük pencere içinde `/api/start` gelmeden de kabul edilebilir; arşiv sonucu için önceden başlangıç kaydı gerekir.

`runs` kayıtları `userId + date + revision` için tekildir. Sonuç ve istatistik güncellemeleri MongoDB işlemi içinde yapılır. Kullanıcı özeti `played`, `solved`, seri ve dağılımı gösterir; arşiv sonuçları genel oynama/çözme dağılımına katılır, **güncel seriyi değiştirmez**. `daily-stats` yalnız günlük oyun sayımlarını tutar.

### 4.3 Sonuç ve ek hamle sınırları

- `swaps` en fazla `budget + extraMoves` çifti içerir. `extraMoves` yalnız **0 veya 3** olabilir. Üç ek hamle bildirildiyse başlangıç bütçesi aşılmış olmalıdır.
- `SOLVED` için tahta çözülmüş ve `extraMoves=0`; `SOLVED_EXTRA` için çözülmüş ve `extraMoves=3`; `LOST` için çözülmemiş ve bütün mevcut hamleler harcanmış olmalıdır.
- `durationSec` ve platform/uygulama sürümü sonuç kaydında tutulur; çözüm doğrulaması süre değerini yeniden hesaplamaz.
- `ORBIT_HOST_SECRET` yeterli uzunlukta tanımlıysa ek hamle için oyuncu, gün, revizyon ve bitiş zamanına bağlı imzalı `adProof` gerekir. Secret boşsa kontrol yerel demo için atlanır. Bu kanıt **Orbit'in yerel tasarımıdır**; Bundle reklam sisteminin gerçek sözleşmesi olarak kabul edilmemelidir.

### 4.4 Arşiv ve acil bölüm değişimi

- `GET /api/archive`, yayımlanmış günleri ve oyuncunun `NOT_STARTED`, `PLAYING`, `SOLVED`, `SOLVED_EXTRA`, `LOST` durumunu döner.
- Bugünün yayımlanmış bölümünü değiştirmek `emergency=true` gerektirir. Geçmiş gün değiştirilemez. Gelecek günün bölümü değiştirilebilir veya yayından çekilebilir.
- Değişimde `puzzleId` korunur, `revision` artar. Bugünkü acil değişimde eski revizyonun `runs` kayıtları `superseded` olur ve etkilenen istatistikler yeniden hesaplanır. Yeni sonuç aktif revizyonla eşleşmelidir.

## 5. Battle: ayrı yerel kopyadaki çevrimiçi deneme

### 5.1 Etkinleşme ve bölüm havuzu

Battle backend'i `ORBIT_BATTLE_ENABLED=true`, frontend'i `VITE_ORBIT_BATTLE_ENABLED=true` olmadan açılmaz. Varsayılan durum kapalıdır. `../orbit-battle-staging/` içindeki yerel çevrimiçi deneme için 100 paketli bölüm bulunur; ayrıca yönetici tarafından `battle-levels` koleksiyonuna bölüm eklenebilir.

Yeni Battle bölümünün yönetici doğrulaması **6×6 tahta**, **18–25 hücre**, **tam 7 kelime**, kelime başına en fazla 6 hücre ve kelime başına **8–180 karakter ipucu** ister. Kelimeler onaylı `words` listesinden olmalı; aynı bulmaca veya geometrik şekil ikinci kez yayımlanamaz. Daha eski 5–6 kelimelik kayıtlar yeni maç havuzuna alınmaz. Paketli JSON'lar çözümü içerdiği için yalnız backend kaynağıdır.

Maç kurulurken iki oyuncunun `battle-player-history` geçmişi incelenir. İkisinin de daha önce görmediği `puzzleHash` seçilir. Son görülen şekillerden kaçınılır; yakın geçmişte tekrar eden kelimeler en aza indirilir. Uygun ortak bölüm yoksa bu oyuncular eşleşmez; eski bölüm zorla tekrar verilmez. Başka Battle üretici adaylarının kuralları, paketli havuzun kabul kurallarıyla ayrıca doğrulanmalıdır.

### 5.2 Eşleştirme, davet ve rövanş

- `POST /api/battle/search` rastgele rakip arar. Açık maç için `WAITING → ACTIVE → FINISHED` akışı vardır; arama `CANCELLED` olabilir. Aynı oyuncunun aynı anda birden fazla açık maçta bulunmasını benzersiz Mongo indeksi engeller.
- Bekleyen oyuncular uygun bölüm ortaklığına göre eşleştirilir. **10 saniye** insan rakip gelmezse bot devralabilir. Bekleyen aramanın üst sınırı kodda **2 dakika**dır. Botla da yeni bölüm bulunamıyorsa maç açılamaz.
- Oyuncu adı mevcut oturuma bağlı `battle-profiles` kaydıdır; ayrı parola veya şirket arkadaş listesi değildir. Ada davet `PENDING` olarak kaydedilir, **5 dakika** geçerlidir; kabul, ret ve iptal akışları vardır.
- Biten maçtan rövanş istenebilir. Bir oyuncunun isteği beklerken diğerinin aynı maç için rövanş istemesi kabul gibi davranır. Bot rövanşı yeni bot maçı açar. Rövanş da yeni, daha önce oynanmamış bölüm ister.
- Eşleştirme/davet kodu işlemler ve koşullu `findAndModify` yazımları kullanır. Bu, aynı anda gelen kabul, iptal ve bot devralma istekleri için temel korumadır; yarış testleri yine zorunludur.

### 5.3 Çevrimiçi maç kuralları

| Konu | Uygulanan davranış |
| --- | --- |
| Tahta | İki oyuncu aynı, sunucuda saklanan harf dizisini görür. Çözüm `BattleView` içinde gönderilmez. |
| İlk sıra | Maç açılırken rastgele seçilir. |
| Sıra süresi | Varsayılan **15 saniye**, `ORBIT_BATTLE_TURN_SECONDS` ile 1–60 arası ayarlanabilir. |
| Hamle | Aktif oyuncu iki kilitlenmemiş, farklı harfi takas eder. Yanlış ama geçerli takas tahtada kalır. Toplam hamle sınırı yoktur. |
| Puan | Yeni doğru hücre başına varsayılan **2**, yeni tamamlanan kelime başına **6**. İlk 5 saniyedeki puan getiren insan hamlesine **+2**, 5–10 saniyedekine **+1** hız bonusu; bot hız bonusu almaz. |
| Ek tur | Yeni doğru harf bulan hamle, maç bitmediyse bir defalık aynı oyuncuya yeni tur verebilir; ardışık ek tur zinciri oluşmaz. |
| Sürüm ve tekrar | Hamle `moveId` ve `expectedVersion` taşır. Sürümü eski istek çatışma döner; yakın geçmişte işlenmiş aynı `moveId` yeniden puan yazmaz. Kod son 100 hamle kimliğini ve son 200 tur olayını tutar. |
| Süre aşımı | Süresi biten tur 0 puanla geçer. Aynı oyuncunun **3 ardışık** süre aşımı mağlubiyet getirir; geçerli hamle seriyi sıfırlar. |
| Çözüm ve eşitlik | Tahta çözülünce `FINISHED`; yüksek puanlı oyuncu kazanır. Puan eşitliğinde `winnerSeat=-1`. |
| Çekilme/kopma | Çekilen oyuncu kaybeder. Son WebSocket bağlantısı kopan oyuncu **20 saniye** içinde dönmezse `DISCONNECTED` ile kaybeder. |

Her oyuncunun maç başına bir **Baykuş** ipucu ve bir **Harf jokeri** hakkı vardır. Baykuş seçilen kelimenin ipucunu yalnız o oyuncuya açar, tur harcamaz ve maç sürümünü artırır. Harf jokeri yalnız kendi turunda yanlış hücreye uygun doğru harfi başka hücreden takas eder, bir defa kullanılır, bulunan doğru harf/kelimeyi normal puanlar; tur veya süreyi sıfırlamaz. Maç çözülürse hemen biter. Bu haklar yeni rövanş maçında yeniden başlar.

Maç sonucu `SOLVED`, `TIMEOUT_STREAK`, `DISCONNECTED` veya `RESIGNED` bitiş nedenini taşır. Biten maç görünümünde skor, kazanan, tur olayları ve her tur sonrası tahta/puan bilgisi tekrar gösterilebilir.

**Ayrı prototip:** `/battle/local` ekranı aynı cihazda iki kişinin denemesi içindir. Kendi farklı puan ve 18 hamle sınırı vardır; veritabanı, çevrimiçi eşleştirme ve tur süresi yoktur. Yukarıdaki çevrimiçi Battle kurallarıyla aynı ürün modu sayılmamalıdır.

### 5.4 WebSocket ve mesajlar

`/api/battle/ws` bağlantısında istemci ilk mesaj olarak `AUTH` ve mevcut oturum tokenını gönderir. Sunucu doğrulayıp `READY` döner. Sunucudaki `BattleEvents` oyuncuya bağlı soketleri bellek içinde tutar ve `CHANGED`, `emote.sent`, `chat.sent` olaylarını göndermeyi amaçlar. `CHANGED` tam durum içermez; istemci HTTP `GET /api/battle/current` ile güncel sürümü ve tahtayı alır. Frontend bağlıyken de yedek durum yoklaması yapar.

Kodda altı emoji kimliği izinlidir (`thumbs_up`, `fire`, `clap`, `think`, `gg`, `sweat`); maç katılımcısı ve aktif maç kontrol edilir, aynı oyuncu/maç için **2 saniye** bekleme uygulanır. Bu bekleme sayaçları da bellek içindedir. Hazır mesajlar frontend ve soket katmanında görünür, ancak `sendChat` metodu eksik olduğu için mevcut kaynakta **çalışır özellik olarak belgelenemez**. Serbest metin sohbet bu kapsamda yoktur.

Battle soketleri tek sunucu kopyasının belleğinde dağıtılır. İki backend kopyası açılırsa A'nın hamlesini işleyen kopya, B'nin diğer kopyadaki soketine doğrudan bildirim veremez. Durum MongoDB'de kalır; bildirim için Redis/Valkey gibi ortak dağıtım veya tek instance işletim kararı gerekir. Süre aşımı ve davet temizliği zamanlayıcılarının çoklu instance davranışı da ayrıca doğrulanmalıdır.

## 6. İçerik üretimi ve yönetimi

### 6.1 Kelime kaynağı ve günlük adaylar

`words` kayıtları dil, kelime, uzunluk, seviye, sözcük türü, kaynak, durum ve güncelleme bilgisini taşır. Yeni içe alınan kelimeler editör incelemesi için `pending` başlar. Yalnız `ok` kelimeler üretimde kullanılır; `blocked` kelimeler yayımlanamaz. İçe aktarma aracı `scripts/orbit_import_words.py`; bağımsız üretici `generator/cli.py`; paneldeki aday önizleme ve yayın akışı `frontend/src/admin/` altındadır.

Günlük üretici tarih ve kelime havuzundan aday üretir. Şekil aileleri serbest biçim, tarak, basamak ve köprüdür. Aynı seed ve havuz aynı adayı üretebilir. `generate` aday JSON'u oluşturur; `check` kuralları doğrular; `push` yalnız belirtilen HTTPS staging yönetici yoluna aday taşır. Aday oyuncuya doğrudan sunulmaz. Yönetici panelinde aday oynanıp kontrol edildikten sonra yedek bölüm olarak onaylanır ve tarihe yayımlanır.

Yayın işlemi MongoDB transaction kullanır. Onaylı kelimeler tekrar kontrol edilir; aynı kelimenin son **59 günde** yayımlanmış olması engellenir. Tarih ve dil için tek etkin `APPROVED` bölüm indeksle korunur. Yönetici paneli gelecek 30 gün takvimini ve uyarıları gösterir; her gün İstanbul saatiyle 18:00'de yarın ve önümüzdeki 7 gün için bölüm eksiği loglanır.

### 6.2 Yönetici yetkisi ve sınırı

`/api/admin/**` istekleri `X-Orbit-Admin-Token` ister. Bu yerel bir ortak token düzenidir; şirket yönetici kimlik sistemi henüz bağlı değildir. Panel kelime onayı, yedek ve aday incelemesi, günlük yayın/değişim/geri çekme, günlük istatistikleri gösterir. Ayrı Battle kopyasında Battle bölüm doğrulama/yayın ve maç listesi de vardır. Battle yönetici listesi sayfalıdır; maç raporu çözüm göndermemeyi amaçlar.

## 7. Kimlik, host ve ödül sınırları

- Yerel bağımsız modda `/api/auth/guest` rastgele oyuncu kimliği ve token üretir. Tokenın özeti MongoDB'de saklanır; oturum süresi **180 gün**dür. Staging/prod profilinde misafir oluşturma varsayılan olarak kapalıdır.
- Host modunda frontend yalnız yapılandırılmış parent origin'den `ORBIT_CONTEXT` kabul eder. `playerId`, `token`, `premium`, tema ve güvenli alanı alır. Backend `host.<base64url(playerId)>.<expiry>.<base64url(signature)>` biçimindeki HMAC tokenı doğrular; kimliği `host:<playerId>` olarak kullanır. Token en fazla 24 saat ileriye geçerlidir.
- Günlük başlangıç, sonuç, arşiv ve kullanıcı özeti yolları bearer tokenın oyuncusu ile istenen `userId`'yi eşleştirir. Battle HTTP yolları ve soket de aynı yerel kimlik çözümleyicisini kullanır.
- Frontend `ORBIT_READY`, `ORBIT_GAME_STARTED`, `ORBIT_GAME_FINISHED`, `ORBIT_CLOSE`, `ORBIT_AD_REQUEST` gibi mesajlar yollar. Bu mesaj adları ve `premium` alanı Orbit tarafında tasarlanmıştır. Gerçek Bundle host'unun bunları gönderdiği veya imzalı ödül ürettiği **doğrulanmadı**.
- Premium işareti şu an frontend'in oyun sonu reklam kararında kullanılır; DailyWords'ün premium dönemleri veya Crosswords'ün premium güç kuralları Orbit'e doğrudan aktarılmaz.

## 8. API özeti

### Günlük oyuncu API'si (bu repo)

| Yöntem ve yol | İşlev | Yetki |
| --- | --- | --- |
| `GET /api/level/today`, `GET /api/level` | Bugün veya günlük penceredeki tarihli bölüm | Açık |
| `GET /api/archive/level`, `GET /api/archive` | Eski bölüm ve takvim/durum | Oyuncu bearer |
| `POST /api/auth/guest`, `POST /api/auth/logout` | Yerel misafir aç/oturumu kapat | Ortama göre / bearer |
| `POST /api/start`, `POST /api/result` | Günlük başlangıç ve doğrulanmış sonuç | Oyuncu bearer |
| `POST /api/archive/start`, `POST /api/archive/result` | Arşiv başlangıç ve sonuç | Oyuncu bearer |
| `GET /api/stats` | Günün toplu istatistiği | Açık |
| `GET /api/user-summary` | Oyuncu özeti ve seri | Oyuncu bearer |

`/api/start` başarılıysa **204**, `/api/result` başarılı işlemde `{accepted, verified, movesLeft}` döndürür. Hatalar genel olarak `{timestamp,status,code,message,path}` biçimindedir. Admin filtresinin reddettiği isteklerde daha kısa `{status,code}` gövdesi bulunur; hata sözleşmesi şu an tüm yollarda tek biçimli değildir.

Günlük istek gövdesi örnekleri (kimlik `Authorization: Bearer <token>` ile ayrıca doğrulanır):

```json
{"userId":"host:oyuncu1","date":"2026-12-26","puzzleId":42,"platform":"web","appVersion":"1.0.0"}
```

Bu gövde `POST /api/start` içindir. Aynı bölümün `POST /api/result` gövdesi aşağıdaki alanları taşır. Bu yalnız **şema örneğidir**: örnek takasların örnek bir bölüm olmadan geçerli sonuç ürettiği varsayılmaz.

```json
{"userId":"host:oyuncu1","date":"2026-12-26","puzzleId":42,"revision":1,"swaps":[[0,3],[2,5]],"extraMoves":0,"outcome":"SOLVED","durationSec":84,"platform":"web","appVersion":"1.0.0","adProof":null}
```

### Battle API'si (ayrı kopya, bayrakla açık)

| Yöntem ve yol | İşlev |
| --- | --- |
| `GET /api/battle/current` | Oyuncunun açık veya son maç durumu |
| `POST /api/battle/search`, `/cancel` | Rakip ara veya beklemeyi iptal et |
| `POST /api/battle/{matchId}/move` | `moveId`, `expectedVersion`, `from`, `to` ile takas |
| `POST /api/battle/{matchId}/owl`, `/letter-joker`, `/resign` | İpucu, joker, çekilme |
| `PUT /api/battle/username`, `GET /api/battle/lobby` | Oyuncu adı ve davetler |
| `POST /api/battle/invite`, `/invites/{id}/accept`, `/decline`, `/cancel` | Doğrudan davet |
| `POST /api/battle/{matchId}/rematch` | Rövanş isteği veya kabulü |
| `WS /api/battle/ws` | Değişiklik ve sosyal olay bildirimi |

Battle HTTP yolları bearer token ister ve oyuncuyu istek gövdesinden değil oturumdan alır. Oyuncuya özel yanıtlar `no-store` kullanır. `BattleView` koltuk, sıra, sürüm, son tarih, harfler, durumlar, puanlar, joker hakları ve biten maçın tur geçmişini taşır.

Battle hamlesi `POST /api/battle/{matchId}/move` için gövde biçimi:

```json
{"moveId":"de305d54-75b4-431b-adb2-eb6b9e546014","expectedVersion":7,"from":2,"to":11}
```

Soket açıldıktan sonra ilk istemci mesajı `{ "type": "AUTH", "token": "<oyuncu tokenı>" }` olmalıdır. Sunucu `READY` sonrasında yalnız değişiklik bildirimi yollar; istemci güncel `BattleView` için HTTP yolunu çağırır.

## 9. Ekranlar ve oyuncunun gördüğü akış

| Ekran | Gösterilen durum ve eylemler |
| --- | --- |
| Açılış / yardım | Host veya misafir oturumu, günlük bölüm yükleme, ilk kullanım yardım içeriği. |
| Günlük tahta | Harf seçimi/takas, kilitli ve yer değiştirebilir taşlar, kelime durumları, kalan hamle, çözülen kelime bildirimi. |
| Ek hamle | Bütçe bittiğinde üç hamle için ödüllü reklam teklifi; kabul, ret ve sonuç bekleme. |
| Günlük sonuç / istatistik | Çözüm veya kayıp, sunucu sonucu senkronizasyonu, oyuncu serisi ve toplu sonuç dağılımı. |
| Arşiv | Yayınlanmış eski günler ve oyuncunun o günkü durumu; seçilen gün için ayrı başlangıç/sonuç API'si. |
| Battle lobi | Oyuncu adı, rastgele arama, davetler, kabul/ret/iptal. |
| Battle maçı | Ortak tahta, sıra ve sayaç, puanlar, Baykuş, harf jokeri, emoji; soket bildirimi sonrası son durum yenileme. |
| Battle maç sonu | Kazanan, bitiş nedeni, tur geçmişi ve rövanş. |
| Yönetici | Kelime onayı, aday üretme/oynama, günlük takvim ve yayın, uyarılar, istatistik; ayrı kopyada Battle bölüm havuzu ve maç listesi. |

Günlük frontend çevrimdışı/yeniden yükleme durumunda yerel takas listesinden tahtayı geri kurar. Battle'da canlı bildirim tam durum olmadığı için HTTP'den son maç durumunu yeniden alma esastır. Mobil ve masaüstü düzeninin kabulü ayrı görsel test gerektirir; bu belge piksel ölçülerini ürün kuralı olarak sabitlemez.

## 10. MongoDB veri haritası

| Koleksiyon | İçerik ve temel tutarlılık |
| --- | --- |
| `words` | Editör durumlu kelime havuzu; `langCode + word` tekil. |
| `levels` | Tarihli/yedek bölüm, çözüm, başlangıç, metadata; onaylı tarih+dil tekil. |
| `runs` | Oyuncu+tarih+revizyon için günlük/arşiv koşusu; tekil indeks, sonuç ve `superseded`. |
| `daily-stats` | Tarih+dil için başlangıç, bitiş, sonuç ve kalan hamle sayımları. |
| `users` | Oyuncu oynama/çözme, seri ve dağılım özeti. |
| Misafir oturum koleksiyonu | Token özeti ve bitiş zamanı; TTL ve tekil token özeti. |
| `battle-levels` | Yönetici yayımlı Battle bölümleri ve ipuçları; bulmaca/şekil tekilliği. |
| `battle-matches` | Canlı ve bitmiş maç, tahta, süre, skor, sürüm ve son 200 tur olayı. |
| `battle-player-history` | Oyuncunun gördüğü bulmaca; oyuncu+bulmaca tekil. |
| `battle-profiles`, `battle-invites` | Kullanıcı adı ve doğrudan maç/rövanş daveti. |
| `battle-chat-messages` | Ayrı kopyada belge tipi var; gönderim metodu eksik olduğundan yazma davranışı doğrulanmadı. |

Günlük yayın ve sonuç akışları MongoDB transaction kullanır; yerel kurulum replica set ister. Günlük indeksler uygulama açılışında, Battle indeksleri Battle etkinse ilgili servislerin açılışında oluşturulur. Mevcut uygulama açılışta genel veri taşıması yapmaz. Eski veriler benzersiz indekslerle çakışıyorsa dağıtımdan önce ayrıca ele alınmalıdır.

## 11. Çalıştırma, gözlem ve test

| Bileşen | Yerel gereksinim / komut |
| --- | --- |
| MongoDB | `docker compose -f compose.orbit-mongo.yaml up -d`; replica set `rsOrbit` |
| Günlük backend | `cd backend && ./mvnw spring-boot:run`; Java 21 hedefi, varsayılan port 8082 |
| Frontend | `cd frontend && npm ci && npm run dev` |
| Günlük üretici | `python3 -m pip install -r generator/requirements.txt`; sonra `python3 generator/cli.py generate ...` ve `check ...` |
| CI | `.github/workflows/ci.yml`: backend testleri, frontend test/derleme, Python üretici testleri |

Staging ve prod `ORBIT_MONGODB_URI`, admin token, izinli origin, host secret ve güvenilir proxy CIDR gibi ayarları ortamdan ister. API POST gövdesi en fazla **8 KiB**; kaynak IP için dakika başına **120 POST**, misafir oluşturma için saat başına **5**, oyuncu için dakika başına **30 POST** sınırı vardır. Bu sayaçlar tek süreç belleğindedir; birden fazla sunucuda ortak toplam limit oluşturmaz. CORS izinli origin listesiyle yapılandırılır. Actuator `health` açıktır; `NO_LEVEL` yanıtı için sayaç bulunur.

Önerilen kabul testleri mevcut koda bağlanır:

1. Günlük: tekrarlı harf/kesişim durumları, kilitli hücre, tüm sonuç türleri, tekrar sonuç, çevrimdışı sonuç, arşiv sınırı, İstanbul gece yarısı, acil revizyon.
2. İçerik: onaysız/engelli kelime, 59 günlük tekrar, eşzamanlı yayın, tarih için tek etkin bölüm, yayımdan sonra geri çekme sınırı.
3. Battle: iki oyuncunun eşzamanlı araması, botun 10. saniyede devralması, iki eşzamanlı davet/rövanş, aynı `moveId`, eski `expectedVersion`, süre dolması, 3 süre aşımı, bağlantı kopması/dönmesi, joker hakları ve puan eşitliği.
4. İstemci: soket olayı kaçırıldığında `/current` ile toparlama, iki cihazda aynı maç sürümü/tahta, dar ekran ve masaüstünde tahta düzeni.

Bu doküman hazırlanırken test/derleme çalıştırılmadı; Battle kopyasının kaynak tutarsızlığı özellikle ayrıca doğrulanmalıdır.

### Doğrulanan sınırlar ve açık kusurlar

| Konu | Mevcut durum | Sonuç |
| --- | --- | --- |
| Battle derleme/mesaj | Soket katmanı `sendChat` çağırıyor, `BattleService` metodu yok. | Bu yerel Battle ağacı hazır mesajı çalışır durumda göstermez; derleme denetlenmeli. |
| Battle soket yayını | `BattleEvents` tek süreç belleğinde. | Birden fazla backend kopyasında anlık bildirimler dağılmaz. |
| Arşiv okuma tarihi | `archive/start` ve `archive/result` tarih penceresi uygular; `archive/level` aynı denetimi uygulamaz. | API kuralları eşitlenmeli. |
| Günlük çözüm gizliliği | Herkese açık günlük `LevelPayload` çözümü içerir. | Mevcut yerel modun açık sözleşmesi; rekabetçi/ödüllü mod için ayrıca ürün ve güven sınırı gerekir. |
| Hız sınırlama | Kaynak IP ve oyuncu sayaçları uygulama belleğinde. | Çoklu instance toplam limiti ortak değildir. |
| API hata gövdesi | Genel exception handler ve admin filtresi farklı JSON biçimleri döner. | İstemci sözleşmesi birleştirilmeli. |

## 12. Şirket entegrasyonu için açık kararlar

Bunlar mevcut Orbit kuralları değildir; şirket içi bilgi gelince karara bağlanacak bağlantılardır:

1. **Oyuncu kimliği:** Bundle host hangi tokenı ve oyuncu kimliğini sağlar? Misafirden kayıtlı oyuncuya geçişte günlük ve Battle geçmişi nasıl taşınır?
2. **Premium ve reklam ödülü:** Premium doğrulama kaynağı, ek hamle ödülünün güvenilir kanıtı, ödül tekrarının engellenmesi ve oyun sonu reklam olayı nedir?
3. **Profil/istatistik:** Orbit `users` ve Battle profili hangi verinin sahibi kalacak? Şirketin ortak profil, rating veya ödül servisi kullanılacak mı?
4. **Multiplayer sahipliği:** Orbit kendi eşleştirme/WebSocket kodunu mu işletir, yoksa Crosswords çevresindeki servislerle tanımlanacak yeni bir sözleşmeye mi bağlanır? Mevcut Crosswords kodunda Orbit için hazır eklenti sözleşmesi doğrulanmadı.
5. **Dağıtım:** İlk sürüm tek backend instance mı? Çoklu instance ise soket olay dağıtımı, zamanlayıcı koordinasyonu ve ortak hız sınırı nasıl sağlanacak? Gateway, alan adı, veritabanı ve CI/rollback sahibi kim?
6. **İçerik ve ürün:** Kelime/ipucu lisansı ve editör onayı; bot maçlarının istatistik/ödül sayılması; geçmiş verinin taşınması; nihai Battle puan ve süre ayarları kim tarafından onaylanacak?

Kararlar gelene kadar oyun motoru, veritabanı ve host bağlayıcıları ayrı tutulmalı. DailyWords'ün `BundleApiResponse` biçimi veya Crosswords'ün kimlik başlıkları, onaylı Orbit sözleşmesiymiş gibi kopyalanmamalıdır.

## 13. Kaynak dizini

- Günlük kural ve veri: [frontend oyun kuralı](../frontend/src/game/game.ts), [sonuç doğrulama](../backend/src/main/java/com/bundle/orbit/run/ResultVerifier.java), [bölüm sözleşmesi](../backend/src/main/java/com/bundle/orbit/level/service/LevelContractValidator.java), [yayın](../backend/src/main/java/com/bundle/orbit/admin/levels/AdminLevelPublicationService.java).
- Kimlik ve host: [oyuncu yetkisi](../backend/src/main/java/com/bundle/orbit/auth/GuestAuthorizationService.java), [host tokenı](../backend/src/main/java/com/bundle/orbit/auth/HostTokenVerifier.java), [frontend köprüsü](../frontend/src/host/bridge.ts).
- Battle kaynağı (ayrı kopya): `../orbit-battle-staging/backend/src/main/java/com/bundle/orbit/battle/` içindeki `BattleService`, `BattleRules`, `BattleChallengeService`, `BattleSocketHandler`, `BattleEvents`; istemci `../orbit-battle-staging/frontend/src/battle/`.
- Daha önceki entegrasyon taslağı: [Orbit — Bundle sistemine uyarlama taslağı](orbit-yeniden-yapim-tasarimi.md). Bu belge başka bir Orbit çalışma ağacını kaynak alır; mevcut kodun yerine geçmez.

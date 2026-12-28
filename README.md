# Orbit Bundle

Bundle için yeni Orbit çalışma alanı. Başlangıç kodu `orbit-battle-staging` projesinin 5645e9b commit'i üzerindeki **yerel çalışma ağacından** alınmıştır; commit edilmemiş kaynak değişiklikleri de dahildir. Eski proje değiştirilmedi. Yeni projeye eski `.git`, IntelliJ ayarları, yerel `.env` dosyaları, derleme çıktıları ve dağıtım ayarları alınmadı.

## Yapı

- `backend/`: Spring Boot günlük oyun ve Battle API'si.
- `frontend/`: React/Vite oyuncu ve yönetici arayüzleri.
- `generator/`, `scripts/`, `words/`: içerik üretimi ve kelime araçları.
- [Kelime kaynağı ve inceleme akışı](words/README.md): GDD kaynaklarından 2–7 harfli Zemberek havuzu, seçilen kelimeler ve editör onayı. TDK verisi kullanılmıyor.
- `docs/design/`: kullanıcının görsel tema prototipi. İçindeki örnek tarih, tahta ve istatistikler gerçek oyun verisi değildir.
- `docs/reference/`: önceki projeden alınmış dokümanlar. İçlerindeki eski klasör ve dağıtım bilgilerini yeni proje sözleşmesi olarak kullanmadan önce doğrulayın.
- [Başlangıç planı](docs/START.md).

## Yerel çalıştırma

Java 21, Node/npm, Python 3 ve Docker gerekir. Bu proje ayrı yerel Mongo konteyneri, `orbit_bundle` veritabanı ve ayrı portlar kullanır.

```bash
docker compose -f compose.orbit-mongo.yaml up -d
docker exec orbit-bundle-mongo-rs mongosh --quiet --eval 'rs.initiate({_id:"rsOrbitBundle",members:[{_id:0,host:"localhost:27017"}]})'
```

`rs.initiate` yalnızca ilk kurulumda çalıştırılır. Backend ve frontend'i ayrı terminallerde başlatın:

```bash
cd backend
./mvnw spring-boot:run
```

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r generator/requirements.txt
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Yönetici panelinde seviye üretimi PyMongo kullanır. Vite, proje kökündeki `.venv` ortamını otomatik seçer. MongoDB konteyneri çalışır durumda olmalıdır. İlk kelime havuzunu etkinleştirmek için [Zemberek havuzu yönergesini](words/README.md) izleyin.

Oyuncu ekranı `http://localhost:5174`, backend `http://localhost:8083` adresindedir. Yerel `/admin` sayfası aynı bilgisayardan token girmeden kullanılabilir; yayımlanan staging ve prod ortamları token gerektirir. Battle için backend'de `ORBIT_BATTLE_ENABLED=true`, frontend `.env.local` içinde `VITE_ORBIT_BATTLE_ENABLED=true` gerekir. Yönetici paneli ve üretici ayrıntıları eski README'de bulunur; yeni entegrasyon kararı verilmeden eski dağıtım adımları kullanılmamalıdır.

## Başlangıç doğrulaması

```bash
cd backend && ./mvnw -DskipTests test
cd ../frontend && npm ci && npm run build && npm test
```

Backend test kaynakları derlenir. MongoDB gerektiren entegrasyon testleri yerel konteyner açıldıktan sonra ayrıca çalıştırılmalıdır.
# d-nence

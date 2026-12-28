import { defineConfig, loadEnv } from 'vite';
import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { promisify } from 'node:util';
import { randomBytes } from 'node:crypto';

const execFileAsync = promisify(execFile);
const isLoopback = (address: string | undefined) =>
  ['127.0.0.1', '::1', '::ffff:127.0.0.1'].includes(address || '');

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const projectEnv = loadEnv(mode, resolve(process.cwd(), '..'), '');
  const localMongoUri = 'mongodb://127.0.0.1:27020/orbit_bundle?replicaSet=rsOrbitBundle&directConnection=true';
  const pythonInVenv = resolve(process.cwd(), '..', '.venv',
    process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python3');
  const localAdminProxy = command === 'serve';
  const adminBackend = env.VITE_ORBIT_API_BASE_URL || 'http://127.0.0.1:8083';
  if (localAdminProxy) {
    const backend = new URL(adminBackend);
    if (!['localhost', '127.0.0.1', '[::1]'].includes(backend.hostname)) {
      throw new Error('Admin proxy yalnızca localhost backend ile kullanılabilir.');
    }
  }

  return {
    plugins: command === 'serve' ? [{
      name: 'orbit-local-candidate-generator',
      configureServer(server) {
        server.middlewares.use('/api/admin', (request, response, next) => {
          if (!isLoopback(request.socket.remoteAddress)) {
            response.writeHead(403, { 'Content-Type': 'application/json' })
              .end(JSON.stringify({ message: 'Yerel yönetim yalnız bu bilgisayardan açılır.' }));
            return;
          }
          next();
        });
        server.middlewares.use('/__orbit-local/generate-battle', async (request, response) => {
          if (request.method !== 'POST') {
            response.writeHead(405).end();
            return;
          }
          const output = await mkdtemp(join(tmpdir(), 'orbit-battle-candidates-'));
          try {
            const seed = randomBytes(6).readUIntBE(0, 6).toString();
            await execFileAsync(existsSync(pythonInVenv) ? pythonInVenv : 'python3', [
              'generator/battle.py', 'generate', '--seed', seed, '--count', '1',
              '--exact-6x6', '--output', output,
            ], {
              cwd: resolve(process.cwd(), '..'),
              env: {
                ...process.env,
                ORBIT_MONGODB_URI: env.ORBIT_MONGODB_URI || projectEnv.ORBIT_MONGODB_URI || localMongoUri,
              },
              timeout: 120_000,
              maxBuffer: 1024 * 1024,
            });
            const files = (await readdir(output)).filter(file => file.endsWith('.json'));
            const candidate = JSON.parse(await readFile(join(output, files[0]), 'utf8'));
            response.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
              .end(JSON.stringify(candidate));
          } catch (error) {
            const stderr = error && typeof error === 'object' && 'stderr' in error
              && typeof error.stderr === 'string' ? error.stderr.trim() : '';
            response.writeHead(500, { 'Content-Type': 'application/json' })
              .end(JSON.stringify({ message: stderr.replace(/^Hata:\s*/, '').slice(0, 500)
                || 'Battle adayı üretilemedi. Python ve Mongo bağlantısını kontrol et.' }));
          } finally {
            await rm(output, { recursive: true, force: true });
          }
        });
        server.middlewares.use('/__orbit-local/generate', async (request, response) => {
          if (request.method !== 'POST') {
            response.writeHead(405).end();
            return;
          }
          const params = new URL(request.url || '/', 'http://localhost').searchParams;
          const day = params.get('date');
          const variation = params.get('variation');
          const excludedShapes = params.get('excludeShapes');
          if (!day || !/^\d{4}-\d{2}-\d{2}$/.test(day)) {
            response.writeHead(400, { 'Content-Type': 'application/json' })
              .end(JSON.stringify({ message: 'Geçerli bir yayın tarihi seç.' }));
            return;
          }
          if (variation && !/^[0-9a-f-]{36}$/.test(variation)) {
            response.writeHead(400, { 'Content-Type': 'application/json' })
              .end(JSON.stringify({ message: 'Geçersiz aday varyasyonu.' }));
            return;
          }
          if (excludedShapes && excludedShapes.length > 2000) {
            response.writeHead(400, { 'Content-Type': 'application/json' })
              .end(JSON.stringify({ message: 'Önceki şekil listesi çok uzun.' }));
            return;
          }
          const output = await mkdtemp(join(tmpdir(), 'orbit-candidates-'));
          try {
            await execFileAsync(existsSync(pythonInVenv) ? pythonInVenv : 'python3', [
              'generator/cli.py', 'generate', '--from', day, '--days', '1', '--output', output,
              ...(variation ? ['--variation', variation] : []),
              ...(excludedShapes ? ['--exclude-shapes', excludedShapes] : []),
            ], {
              cwd: resolve(process.cwd(), '..'),
              env: {
                ...process.env,
                ORBIT_MONGODB_URI: env.ORBIT_MONGODB_URI || projectEnv.ORBIT_MONGODB_URI || localMongoUri,
              },
              timeout: 120_000,
              maxBuffer: 1024 * 1024,
            });
            const files = (await readdir(output)).filter(file => file.endsWith('.json')).sort();
            const candidates = await Promise.all(files.map(async file =>
              JSON.parse(await readFile(join(output, file), 'utf8'))));
            response.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' })
              .end(JSON.stringify(candidates));
          } catch (error) {
            const stderr = error && typeof error === 'object' && 'stderr' in error
              && typeof error.stderr === 'string' ? error.stderr.trim() : '';
            const message = stderr
              ? stderr.replace(/^Hata:\s*/, '').slice(0, 500)
              : 'Aday üretilemedi. Python ve Mongo bağlantısını kontrol et.';
            response.writeHead(500, { 'Content-Type': 'application/json' })
              .end(JSON.stringify({ message }));
          } finally {
            await rm(output, { recursive: true, force: true });
          }
        });
      },
    }] : [],
    server: {
      host: '0.0.0.0',
      port: 5174,
      strictPort: true,
      proxy: localAdminProxy ? {
        '/api/admin': {
          target: adminBackend,
          changeOrigin: true,
          configure(proxy) {
            proxy.on('proxyReq', request => {
              // Tarayıcı Vite ile aynı origin'de; backend bu yerel adresi
              // ayrı bir CORS isteği olarak değerlendirmemeli.
              request.removeHeader('origin');
            });
          },
        },
        '/api': {
          target: adminBackend,
          changeOrigin: true,
          configure(proxy) {
            proxy.on('proxyReq', request => {
              request.removeHeader('origin');
            });
          },
        },
      } : undefined,
    },
  };
});

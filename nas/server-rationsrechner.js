// =============================================================================
// Rationsrechner NAS-Eingang — server-rationsrechner.js
// Port 3007 | /volume1/Gurktaler/rationsrechner | Zugang über WLAN und Tailscale
//
// Briefkasten für Etikettenfotos: Die Handy-PWA (/etiketten/) legt Aufnahmen ab,
// der Rationsrechner am PC holt sie ab und meldet "übernommen" oder "verworfen".
// Der PC bleibt Master, hier liegt keine zweite Futtermittel-Datenbank.
//
// Aufbau nach der Vorlage pwa-nas-tailscale (safePath, safeWriteJson, Backups),
// Betrieb unter PM2 wie die übrigen Meister-Apps (NasMeister: /api/health).
// Keine externen Abhängigkeiten: Fotos verkleinert schon das Handy,
// Vorschaubilder erzeugen Handy und PC selbst.
//
// Umgebung: APP_PORT (3007), APP_BASE (/volume1/Gurktaler/rationsrechner),
//           API_KEY (optional; ohne Key ist die API offen — nur im Heimnetz/Tailscale!)
// =============================================================================

const http   = require('http');
const fs     = require('fs').promises;
const path   = require('path');
const crypto = require('crypto');

const BASE_PATH = process.env.APP_BASE || '/volume1/Gurktaler/rationsrechner';
const PORT      = parseInt(process.env.APP_PORT || '3007', 10);
const API_KEY   = process.env.API_KEY || '';

const MAX_BODY_BYTES   = 60 * 1024 * 1024;  // ein Upload mit bis zu 10 Fotos
const MAX_FOTOS        = 10;
const RESOLVED_KEEP_MS = 30 * 24 * 3600 * 1000;  // erledigte Aufnahmen 30 Tage aufheben
const BACKUPS_KEEP     = 30;

const ROLLEN     = ['vorderseite', 'analyse', 'zusatzstoffe', 'fuetterung', 'sonstiges'];
const STATUS     = ['neu', 'uebernommen', 'verworfen'];
// Gleiche Schlüssel wie KATEGORIEN in views/futtermittel_view.py
const KATEGORIEN = ['Heu', 'Raufutter', 'Kraftfutter', 'Ergaenzungsfutter', 'Mineralfutter', 'Rohstoff'];

const DIRS = ['eingang', 'database', 'backups', 'logs'];
const CATALOG_PATH = path.join(BASE_PATH, 'database', 'etiketten.json');
const PUBLIC_DIR   = path.join(__dirname, 'public');

async function ensureDirs() {
  for (const dir of DIRS) {
    await fs.mkdir(path.join(BASE_PATH, dir), { recursive: true });
  }
}

// ------------------------------------------------------------------
// Path-Traversal-Schutz
// ------------------------------------------------------------------
function safePath(base, relative) {
  const root = path.resolve(base);
  const full = path.resolve(root, relative);
  if (!full.startsWith(root + path.sep) && full !== root) {
    throw Object.assign(new Error('Path traversal blocked'), { status: 400 });
  }
  return full;
}

// ------------------------------------------------------------------
// Datenverlustschutz: nie ein leeres Array über vorhandene Daten,
// vorher Backup, dann atomar schreiben (Temp-Datei + Umbenennen)
// ------------------------------------------------------------------
// allowEmpty nur fürs Aufräumen, wenn bewusst alle (erledigten) Einträge entfallen
async function safeWriteJson(filePath, newData, { allowEmpty = false } = {}) {
  let existing = [];
  try {
    existing = JSON.parse(await fs.readFile(filePath, 'utf8'));
  } catch {
    // Datei existiert noch nicht — OK
  }

  if (!allowEmpty && Array.isArray(existing) && existing.length > 0 &&
      Array.isArray(newData)  && newData.length === 0) {
    throw new Error(
      `DATENVERLUST-SCHUTZ: Leeres Array blockiert (${existing.length} Einträge vorhanden)`
    );
  }

  if (existing.length > 10 && newData.length < existing.length * 0.5) {
    console.warn(`⚠️ Warn: ${path.basename(filePath)} ${existing.length} → ${newData.length} Einträge`);
  }

  if (Array.isArray(existing) && existing.length > 0) {
    const ts = new Date().toISOString().replace(/:/g, '-').split('.')[0];
    const backupDir = path.join(BASE_PATH, 'backups');
    await fs.writeFile(path.join(backupDir, `etiketten_${ts}.json`), JSON.stringify(existing), 'utf8');
    await pruneBackups(backupDir);
  }

  const tmp = filePath + '.tmp';
  await fs.writeFile(tmp, JSON.stringify(newData, null, 2), 'utf8');
  await fs.rename(tmp, filePath);
}

async function pruneBackups(backupDir) {
  const files = (await fs.readdir(backupDir))
    .filter(f => f.startsWith('etiketten_') && f.endsWith('.json'))
    .sort();
  for (const f of files.slice(0, Math.max(0, files.length - BACKUPS_KEEP))) {
    await fs.unlink(path.join(backupDir, f)).catch(() => {});
  }
}

// ------------------------------------------------------------------
// Katalog database/etiketten.json — Schreibzugriffe nacheinander
// ------------------------------------------------------------------
let catalogQueue = Promise.resolve();
function catalogLock(fn) {
  const run = catalogQueue.then(fn, fn);
  catalogQueue = run.catch(() => {});
  return run;
}

async function loadCatalog() {
  try {
    return JSON.parse(await fs.readFile(CATALOG_PATH, 'utf8'));
  } catch (e) {
    if (e.code === 'ENOENT') return [];
    throw e;
  }
}

// Für Handy und PC: ohne Dateipfade auf dem NAS
function publicEntry(e) {
  return {
    id: e.id, clientRef: e.clientRef,
    aufgenommen: e.aufgenommen, empfangen: e.empfangen,
    produktname: e.produktname, hersteller: e.hersteller, kategorie: e.kategorie,
    ean: e.ean, notiz: e.notiz,
    fotos: e.fotos.map(f => ({ n: f.n, rolle: f.rolle, bytes: f.bytes })),
    status: e.status, status_am: e.status_am, futtermittel: e.futtermittel,
  };
}

// Erledigte Aufnahmen nach 30 Tagen samt Fotos löschen
async function cleanup() {
  await catalogLock(async () => {
    const catalog = await loadCatalog();
    const cutoff = Date.now() - RESOLVED_KEEP_MS;
    const old = catalog.filter(e => e.status !== 'neu' && Date.parse(e.status_am) < cutoff);
    if (old.length === 0) return;
    for (const e of old) {
      await fs.rm(safePath(BASE_PATH, path.join('eingang', e.id)), { recursive: true, force: true });
    }
    const rest = catalog.filter(e => !old.includes(e));
    await safeWriteJson(CATALOG_PATH, rest, { allowEmpty: true });
    console.log(`🧹 Aufgeräumt: ${old.length} erledigte Aufnahme(n) gelöscht`);
  });
}

// ------------------------------------------------------------------
// Helfer
// ------------------------------------------------------------------
function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', chunk => {
      size += chunk.length;
      if (size > MAX_BODY_BYTES) {
        reject(Object.assign(new Error('Upload zu groß'), { status: 413 }));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks).toString('utf8')));
    req.on('error', reject);
  });
}

async function readJson(req) {
  try {
    return JSON.parse(await readBody(req));
  } catch (e) {
    if (e.status) throw e;
    throw Object.assign(new Error('Ungültiges JSON'), { status: 400 });
  }
}

function json(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

function text(v, max) {
  if (v === undefined || v === null) return '';
  return String(v).trim().slice(0, max);
}

function authorized(req, url) {
  if (!API_KEY) return true;
  const given = Buffer.from(String(req.headers['x-api-key'] || url.searchParams.get('key') || ''));
  const want  = Buffer.from(API_KEY);
  return given.length === want.length && crypto.timingSafeEqual(given, want);
}

function newId(catalog) {
  const day = new Date().toISOString().slice(0, 10);
  let id;
  do { id = `${day}_${crypto.randomBytes(3).toString('hex')}`; }
  while (catalog.some(e => e.id === id));
  return id;
}

const IMAGE_TYPES = { 'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp' };

// ------------------------------------------------------------------
// HTTP-Server
// ------------------------------------------------------------------
const server = http.createServer(async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PATCH, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, x-api-key');

  if (req.method === 'OPTIONS') { res.writeHead(204); res.end(); return; }

  const url = new URL(req.url, `http://localhost:${PORT}`);
  console.log(`${new Date().toISOString()} ${req.method} ${url.pathname}`);

  try {
    await router(req, res, url);
  } catch (error) {
    const status = error.status || 500;
    if (status === 500) console.error('❌ Unbehandelter Fehler:', error.message);
    if (!res.headersSent) json(res, status, { success: false, error: error.message });
  }
});

// ------------------------------------------------------------------
// Router
// ------------------------------------------------------------------
async function router(req, res, url) {
  const p = url.pathname;

  // ── GET /api/health (ohne Schlüssel, für NasMeister) ─────────────
  if (req.method === 'GET' && p === '/api/health') {
    const catalog = await loadCatalog();
    json(res, 200, {
      success: true,
      status: 'online',
      app: 'rationsrechner',
      uptime: Math.floor(process.uptime()),
      memory: Math.round(process.memoryUsage().rss / 1024 / 1024) + ' MB',
      version: process.version,
      neu: catalog.filter(e => e.status === 'neu').length,
      gesamt: catalog.length,
      schluessel: Boolean(API_KEY),
    });
    return;
  }

  if (p.startsWith('/api/')) {
    if (!authorized(req, url)) {
      json(res, 401, { success: false, error: 'Zugangsschlüssel fehlt oder ist falsch' });
      return;
    }
    await apiRouter(req, res, url, p);
    return;
  }

  // ── PWA /etiketten/ ───────────────────────────────────────────────
  if (req.method === 'GET' && (p === '/' || p === '/etiketten')) {
    res.writeHead(302, { Location: '/etiketten/' });
    res.end();
    return;
  }

  if (req.method === 'GET' && p.startsWith('/etiketten/')) {
    await serveStatic(res, p === '/etiketten/' ? '/etiketten/index.html' : p);
    return;
  }

  json(res, 404, { success: false, error: `Kein Handler für ${req.method} ${p}` });
}

async function apiRouter(req, res, url, p) {

  // ── POST /api/etikett — neue Aufnahme vom Handy ──────────────────
  // Body: { clientRef, aufgenommen, produktname, hersteller, kategorie, ean, notiz,
  //         fotos: [{ rolle, dataUrl }] }
  if (req.method === 'POST' && p === '/api/etikett') {
    const body = await readJson(req);
    const clientRef = text(body.clientRef, 80);
    if (!/^[A-Za-z0-9-]{8,80}$/.test(clientRef)) {
      json(res, 400, { success: false, error: 'clientRef fehlt oder ist ungültig' });
      return;
    }
    const fotos = Array.isArray(body.fotos) ? body.fotos : [];
    if (fotos.length < 1 || fotos.length > MAX_FOTOS) {
      json(res, 400, { success: false, error: `1 bis ${MAX_FOTOS} Fotos erwartet` });
      return;
    }

    // Fotos vorab prüfen und dekodieren (vor dem Lock, das dauert)
    const decoded = [];
    for (const f of fotos) {
      const m = /^data:(image\/(?:jpeg|png|webp));base64,/.exec(String(f && f.dataUrl || ''));
      if (!m) {
        json(res, 400, { success: false, error: 'Foto ist kein JPEG/PNG/WebP' });
        return;
      }
      const buffer = Buffer.from(f.dataUrl.slice(m[0].length), 'base64');
      if (buffer.length < 100) {
        json(res, 400, { success: false, error: 'Foto ist leer' });
        return;
      }
      decoded.push({ rolle: ROLLEN.includes(f.rolle) ? f.rolle : 'sonstiges', ext: IMAGE_TYPES[m[1]], buffer });
    }

    const entry = await catalogLock(async () => {
      const catalog = await loadCatalog();
      // Wiederholter Versand derselben Aufnahme (z. B. Antwort ging unterwegs verloren)
      const dup = catalog.find(e => e.clientRef === clientRef);
      if (dup) return dup;

      const id = newId(catalog);
      const dir = safePath(BASE_PATH, path.join('eingang', id));
      await fs.mkdir(dir, { recursive: true });

      const fotoMeta = [];
      for (let i = 0; i < decoded.length; i++) {
        const d = decoded[i];
        const datei = `${i + 1}_${d.rolle}.${d.ext}`;
        await fs.writeFile(path.join(dir, datei), d.buffer);
        fotoMeta.push({ n: i + 1, rolle: d.rolle, datei, bytes: d.buffer.length });
      }

      const now = new Date().toISOString();
      const e = {
        id, clientRef,
        aufgenommen: text(body.aufgenommen, 40) || now,
        empfangen:   now,
        produktname: text(body.produktname, 200),
        hersteller:  text(body.hersteller, 200),
        kategorie:   KATEGORIEN.includes(body.kategorie) ? body.kategorie : '',
        ean:         text(body.ean, 20).replace(/[^0-9]/g, ''),
        notiz:       text(body.notiz, 2000),
        fotos:       fotoMeta,
        status:      'neu',
        status_am:   now,
        futtermittel: '',
      };
      await fs.writeFile(path.join(dir, 'meta.json'), JSON.stringify(e, null, 2), 'utf8');
      catalog.push(e);
      await safeWriteJson(CATALOG_PATH, catalog);
      console.log(`📷 Aufnahme ${id}: ${e.produktname || '(ohne Namen)'}, ${fotoMeta.length} Foto(s)`);
      return e;
    });

    json(res, 200, { success: true, etikett: publicEntry(entry) });
    return;
  }

  // ── GET /api/etiketten?status=neu ─────────────────────────────────
  if (req.method === 'GET' && p === '/api/etiketten') {
    const status = url.searchParams.get('status');
    let list = await loadCatalog();
    if (status) {
      if (!STATUS.includes(status)) {
        json(res, 400, { success: false, error: `status muss ${STATUS.join(', ')} sein` });
        return;
      }
      list = list.filter(e => e.status === status);
    }
    json(res, 200, { success: true, etiketten: list.map(publicEntry) });
    return;
  }

  // ── GET /api/etikett/{id}/foto/{n} ───────────────────────────────
  let m = /^\/api\/etikett\/([0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9a-f]{6})\/foto\/([0-9]{1,2})$/.exec(p);
  if (req.method === 'GET' && m) {
    const entry = (await loadCatalog()).find(e => e.id === m[1]);
    const foto = entry && entry.fotos.find(f => f.n === Number(m[2]));
    if (!foto) {
      json(res, 404, { success: false, error: 'Foto nicht gefunden' });
      return;
    }
    const buffer = await fs.readFile(safePath(BASE_PATH, path.join('eingang', entry.id, foto.datei)));
    const mime = { jpg: 'image/jpeg', png: 'image/png', webp: 'image/webp' }[foto.datei.split('.').pop()];
    res.writeHead(200, { 'Content-Type': mime || 'application/octet-stream', 'Cache-Control': 'private, max-age=86400' });
    res.end(buffer);
    return;
  }

  // ── PATCH /api/etikett/{id} — PC meldet Ergebnis ─────────────────
  // Body: { status: 'uebernommen' | 'verworfen' | 'neu', futtermittel? }
  m = /^\/api\/etikett\/([0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9a-f]{6})$/.exec(p);
  if (req.method === 'PATCH' && m) {
    const body = await readJson(req);
    if (!STATUS.includes(body.status)) {
      json(res, 400, { success: false, error: `status muss ${STATUS.join(', ')} sein` });
      return;
    }
    const entry = await catalogLock(async () => {
      const catalog = await loadCatalog();
      const e = catalog.find(x => x.id === m[1]);
      if (!e) return null;
      e.status = body.status;
      e.status_am = new Date().toISOString();
      e.futtermittel = body.status === 'uebernommen' ? text(body.futtermittel, 200) : '';
      await safeWriteJson(CATALOG_PATH, catalog);
      return e;
    });
    if (!entry) {
      json(res, 404, { success: false, error: 'Aufnahme nicht gefunden' });
      return;
    }
    console.log(`✔ Aufnahme ${entry.id}: ${entry.status}${entry.futtermittel ? ' → ' + entry.futtermittel : ''}`);
    json(res, 200, { success: true, etikett: publicEntry(entry) });
    return;
  }

  json(res, 404, { success: false, error: `Kein Handler für ${req.method} ${p}` });
}

// ------------------------------------------------------------------
// Statische Dateien der PWA aus public/
// ------------------------------------------------------------------
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js':   'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.webmanifest': 'application/manifest+json',
  '.css':  'text/css; charset=utf-8',
  '.png':  'image/png',
  '.svg':  'image/svg+xml',
  '.ico':  'image/x-icon',
};

async function serveStatic(res, urlPath) {
  const ext = path.extname(urlPath).toLowerCase();
  let abs;
  try {
    abs = safePath(PUBLIC_DIR, urlPath.replace(/^\/+/, ''));
  } catch {
    json(res, 403, { success: false, error: 'Zugriff verweigert' });
    return;
  }
  if (!MIME[ext]) {
    json(res, 404, { success: false, error: 'Nicht gefunden' });
    return;
  }
  try {
    const data = await fs.readFile(abs);
    // HTML, Service Worker und Manifest immer frisch, damit Updates ankommen
    const cacheCtl = ['.html', '.js', '.json'].includes(ext) ? 'no-cache' : 'public, max-age=86400';
    res.writeHead(200, { 'Content-Type': MIME[ext], 'Cache-Control': cacheCtl });
    res.end(data);
  } catch {
    json(res, 404, { success: false, error: `${urlPath} nicht gefunden – bitte deployen` });
  }
}

// ------------------------------------------------------------------
// Start
// ------------------------------------------------------------------
(async () => {
  await ensureDirs();
  await cleanup().catch(e => console.error('Aufräumen fehlgeschlagen:', e.message));
  setInterval(() => cleanup().catch(e => console.error('Aufräumen fehlgeschlagen:', e.message)), 6 * 3600 * 1000);

  server.listen(PORT, '0.0.0.0', () => {
    console.log(`🐴 Rationsrechner NAS-Eingang → Port ${PORT}`);
    console.log(`📁 Basispfad                  → ${BASE_PATH}`);
    console.log(`🔑 Zugangsschlüssel           → ${API_KEY ? 'aktiv' : 'NICHT gesetzt (API offen)'}`);
    console.log(`📱 PWA Etiketten              → GET  /etiketten/`);
    console.log(`📷 Aufnahme ablegen           → POST /api/etikett`);
    console.log(`📋 Liste für den PC           → GET  /api/etiketten?status=neu`);
    console.log(`💚 Health                     → GET  /api/health`);
  });
})();

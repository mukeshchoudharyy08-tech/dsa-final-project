const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { spawn, execFile } = require('node:child_process');
const { DatabaseSync } = require('node:sqlite');

const ROOT = path.resolve(__dirname, '..');
const PORT = Number(process.env.PORT || 3051);
const HOST = process.env.HOST || '127.0.0.1';

const NETWORK_JSON_PATH = path.join(ROOT, 'data', 'kharghar_network.json');
const DB_PATH = path.join(ROOT, 'data', 'traffic_network.db');
const CLI_BIN = path.join(ROOT, 'bin', 'traffic_cli');
const TEST_BIN = path.join(ROOT, 'bin', 'test_suite');
const BENCH_CSV_PATH = path.join(ROOT, 'data', 'benchmark_results.csv');
const TEST_JSON_PATH = path.join(ROOT, 'data', 'test_results.json');

function formatDurationMinutes(minutes) {
  if (!Number.isFinite(minutes) || minutes < 0) return 'N/A';
  const totalSec = Math.round(minutes * 60);
  const hrs = Math.floor(totalSec / 3600);
  const rem = totalSec % 3600;
  const mins = Math.floor(rem / 60);
  const secs = rem % 60;
  const mm = String(mins).padStart(2, '0');
  if (secs > 0) {
    const ss = String(secs).padStart(2, '0');
    return `${hrs} hr ${mm} min ${ss} sec`;
  }
  return `${hrs} hr ${mm} min`;
}

// SQLite Initialization
const db = new DatabaseSync(DB_PATH);
db.exec(`
  CREATE TABLE IF NOT EXISTS intersections (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    shortName TEXT NOT NULL,
    type TEXT NOT NULL,
    x REAL NOT NULL,
    y REAL NOT NULL,
    lat REAL NOT NULL,
    lon REAL NOT NULL,
    zone TEXT NOT NULL,
    signalCycleSec INTEGER NOT NULL,
    initialSignal TEXT NOT NULL,
    hasSignal INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS roads (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    u INTEGER NOT NULL,
    v INTEGER NOT NULL,
    baseTime REAL NOT NULL,
    travelTime REAL NOT NULL,
    directed INTEGER NOT NULL,
    roadType TEXT NOT NULL,
    isClosed INTEGER NOT NULL,
    distanceKm REAL NOT NULL,
    lanes INTEGER NOT NULL
  );
  CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    action_type TEXT NOT NULL,
    summary TEXT NOT NULL,
    details TEXT NOT NULL
  );
  CREATE TABLE IF NOT EXISTS route_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    source_id INTEGER NOT NULL,
    source_name TEXT NOT NULL,
    destination_id INTEGER NOT NULL,
    destination_name TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    total_minutes REAL NOT NULL,
    formatted_duration TEXT NOT NULL,
    path_text TEXT NOT NULL,
    execution_time_us REAL NOT NULL
  );
`);

function nowIso() {
  return new Date().toISOString();
}

function logActivity(actionType, summary, details = '') {
  db.prepare(
    'INSERT INTO activity_log (timestamp, action_type, summary, details) VALUES (?, ?, ?, ?)'
  ).run(nowIso(), actionType, summary, details);
}

function seedDatabaseFromJson(forceReset = false) {
  const countRow = db.prepare('SELECT COUNT(*) AS cnt FROM intersections').get();
  if (!forceReset && countRow.cnt > 0) return;

  const raw = JSON.parse(fs.readFileSync(NETWORK_JSON_PATH, 'utf8'));
  db.exec('DELETE FROM roads; DELETE FROM intersections;');

  const insNode = db.prepare(`
    INSERT INTO intersections (id, name, shortName, type, x, y, lat, lon, zone, signalCycleSec, initialSignal, hasSignal)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `);
  for (const n of raw.intersections) {
    insNode.run(
      n.id, n.name, n.shortName || n.name, n.type || 'signal',
      n.x, n.y, n.lat || 0, n.lon || 0, n.zone || 'Kharghar',
      n.signalCycleSec ?? 60, n.initialSignal || 'green', n.hasSignal === false ? 0 : 1
    );
  }

  const insRoad = db.prepare(`
    INSERT INTO roads (id, name, u, v, baseTime, travelTime, directed, roadType, isClosed, distanceKm, lanes)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `);
  for (const r of raw.roads) {
    insRoad.run(
      r.id, r.name, r.u, r.v, r.baseTime, r.travelTime,
      r.directed ? 1 : 0, r.roadType || 'main', r.isClosed ? 1 : 0,
      r.distanceKm || 1.0, r.lanes || 2
    );
  }

  if (forceReset) {
    logActivity('RESET', 'Simulation reset to default Navi Mumbai / Kharghar model',
      `${raw.intersections.length} intersections, ${raw.roads.length} roads restored.`);
  } else {
    logActivity('INIT', 'Initialized SQLite database with Kharghar road network',
      `${raw.intersections.length} intersections, ${raw.roads.length} roads loaded.`);
  }
}

function readNetworkFromDb() {
  const intersections = db.prepare('SELECT * FROM intersections ORDER BY id ASC').all().map((n) => ({
    ...n,
    hasSignal: Boolean(n.hasSignal)
  }));
  const roads = db.prepare('SELECT * FROM roads ORDER BY id ASC').all().map((r) => ({
    ...r,
    directed: Boolean(r.directed),
    isClosed: Boolean(r.isClosed)
  }));
  return { intersections, roads };
}

function syncDbFromWorkerData(data) {
  db.exec('DELETE FROM roads; DELETE FROM intersections;');
  const insNode = db.prepare(`
    INSERT INTO intersections (id, name, shortName, type, x, y, lat, lon, zone, signalCycleSec, initialSignal, hasSignal)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `);
  for (const n of data.intersections) {
    insNode.run(
      n.id, n.name, n.shortName || n.name, n.type || 'signal',
      n.x, n.y, n.lat || 0, n.lon || 0, n.zone || 'Kharghar',
      n.signalCycleSec ?? 60, n.initialSignal || 'green', n.hasSignal ? 1 : 0
    );
  }
  const insRoad = db.prepare(`
    INSERT INTO roads (id, name, u, v, baseTime, travelTime, directed, roadType, isClosed, distanceKm, lanes)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
  `);
  for (const r of data.roads) {
    insRoad.run(
      r.id, r.name, r.u, r.v, r.baseTime, r.travelTime,
      r.directed ? 1 : 0, r.roadType || 'main', r.isClosed ? 1 : 0,
      r.distanceKm || 1.0, r.lanes || 2
    );
  }
}

seedDatabaseFromJson(false);

// Persistent C++ Worker Process (JSON-lines stdin/stdout)
class CppWorker {
  constructor() {
    this.proc = null;
    this.buffer = '';
    this.queue = Promise.resolve();
    this.pendingResolve = null;
    this.pendingReject = null;
  }

  start() {
    if (this.proc) return;
    this.proc = spawn(CLI_BIN, ['--worker', '--network', NETWORK_JSON_PATH], {
      cwd: ROOT,
      stdio: ['pipe', 'pipe', 'pipe']
    });
    this.proc.stdout.setEncoding('utf8');
    this.proc.stdout.on('data', (chunk) => {
      this.buffer += chunk;
      let nlIdx;
      while ((nlIdx = this.buffer.indexOf('\n')) !== -1) {
        const line = this.buffer.slice(0, nlIdx).trim();
        this.buffer = this.buffer.slice(nlIdx + 1);
        if (!line) continue;
        if (this.pendingResolve) {
          const resolve = this.pendingResolve;
          const reject = this.pendingReject;
          this.pendingResolve = null;
          this.pendingReject = null;
          try {
            resolve(JSON.parse(line));
          } catch (err) {
            reject(new Error(`Invalid worker JSON: ${err.message}`));
          }
        }
      }
    });
    this.proc.stderr.on('data', (d) => {
      console.error('[C++ worker stderr]', d.toString().trim());
    });
    this.proc.on('exit', (code) => {
      console.error(`[C++ worker exited with code ${code}]`);
      if (this.pendingReject) {
        this.pendingReject(new Error(`C++ worker exited (${code})`));
        this.pendingResolve = null;
        this.pendingReject = null;
      }
      this.proc = null;
    });
  }

  call(payload) {
    this.queue = this.queue.then(() => new Promise((resolve, reject) => {
      this.start();
      this.pendingResolve = resolve;
      this.pendingReject = reject;
      this.proc.stdin.write(`${JSON.stringify(payload)}\n`);
    }));
    return this.queue;
  }
}

const worker = new CppWorker();

async function initializeWorkerFromDb() {
  const network = readNetworkFromDb();
  const resp = await worker.call({ cmd: 'load_json', network });
  if (!resp.ok) {
    throw new Error(`Failed to initialize C++ worker from SQLite: ${resp.error}`);
  }
  return resp.data;
}

function computeDashboardMetrics(data) {
  const roads = data.roads || [];
  const intersections = data.intersections || [];
  const distribution = { free: 0, moderate: 0, heavy: 0, severe: 0, closed: 0 };
  let activeRoads = 0;
  let totalMinutes = 0;

  for (const r of roads) {
    const c = r.congestion || (r.isClosed ? 'closed' : 'free');
    if (distribution[c] !== undefined) distribution[c] += 1;
    if (!r.isClosed) {
      activeRoads += 1;
      totalMinutes += Number(r.travelTime || 0);
    }
  }

  const avgMinutes = activeRoads > 0 ? totalMinutes / activeRoads : 0;
  return {
    totalIntersections: intersections.length,
    totalRoads: roads.length,
    activeRoads,
    closedRoads: distribution.closed,
    congestedRoads: distribution.heavy + distribution.severe,
    averageTravelTimeMinutes: Number(avgMinutes.toFixed(2)),
    averageTravelTimeFormatted: formatDurationMinutes(avgMinutes),
    distribution
  };
}

function getRecentLogs() {
  const activity = db.prepare('SELECT * FROM activity_log ORDER BY id DESC LIMIT 20').all();
  const routes = db.prepare('SELECT * FROM route_history ORDER BY id DESC LIMIT 12').all();
  return { activity, routes };
}

function parseBenchmarkCsv() {
  if (!fs.existsSync(BENCH_CSV_PATH)) return [];
  const text = fs.readFileSync(BENCH_CSV_PATH, 'utf8').trim();
  if (!text) return [];
  const lines = text.split(/\r?\n/);
  const headers = lines[0].split(',');
  return lines.slice(1).filter(Boolean).map((line) => {
    const cols = [];
    let cur = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        inQuotes = !inQuotes;
      } else if (ch === ',' && !inQuotes) {
        cols.push(cur);
        cur = '';
      } else {
        cur += ch;
      }
    }
    cols.push(cur);
    const row = {};
    headers.forEach((h, idx) => {
      row[h.trim()] = cols[idx] !== undefined ? cols[idx].trim() : '';
    });
    return {
      dataset: row.dataset,
      vertices: Number(row.vertices),
      edges: Number(row.edges),
      density: Number(row.density),
      topology: row.topology,
      algorithm: row.algorithm,
      representation: row.representation,
      avgRuntimeUs: Number(row.avg_runtime_us),
      medianRuntimeUs: Number(row.median_runtime_us),
      avgOperations: Number(row.avg_operations),
      avgRelaxations: Number(row.avg_relaxations),
      graphMemoryBytes: Number(row.graph_memory_bytes),
      auxiliaryBytes: Number(row.auxiliary_bytes),
      correctnessOk: row.correctness_ok === 'PASS'
    };
  });
}

function runExecFile(bin, args) {
  return new Promise((resolve, reject) => {
    execFile(bin, args, { cwd: ROOT, maxBuffer: 1024 * 1024 * 4 }, (err, stdout, stderr) => {
      if (err && !stdout) return reject(new Error(stderr || err.message));
      resolve({ stdout, stderr, exitCode: err ? err.code : 0 });
    });
  });
}

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store'
  });
  res.end(body);
}

function readRequestBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 1024 * 1024) reject(new Error('Payload too large'));
    });
    req.on('end', () => {
      if (!raw.trim()) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(new Error('Invalid JSON body'));
      }
    });
    req.on('error', reject);
  });
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.csv': 'text/csv; charset=utf-8',
  '.pdf': 'application/pdf'
};

function serveStatic(reqPath, res) {
  let cleanPath = decodeURIComponent(reqPath.split('?')[0]);
  if (cleanPath === '/') cleanPath = '/index.html';

  const candidates = [
    path.join(ROOT, 'frontend', cleanPath),
    path.join(ROOT, cleanPath.replace(/^\/+/, ''))
  ];

  for (const target of candidates) {
    const resolved = path.resolve(target);
    if (!resolved.startsWith(ROOT)) continue;
    if (fs.existsSync(resolved) && fs.statSync(resolved).isFile()) {
      const ext = path.extname(resolved).toLowerCase();
      res.writeHead(200, { 'Content-Type': MIME_TYPES[ext] || 'application/octet-stream' });
      fs.createReadStream(resolved).pipe(res);
      return true;
    }
  }
  return false;
}

const server = http.createServer(async (req, res) => {
  const urlPath = (req.url || '/').split('?')[0];
  try {
    if (req.method === 'GET' && urlPath === '/api/health') {
      return sendJson(res, 200, { ok: true, service: 'Kharghar Traffic Congestion Analyzer', port: PORT });
    }

    if (req.method === 'GET' && urlPath === '/api/network') {
      const resp = await worker.call({ cmd: 'state' });
      if (!resp.ok) return sendJson(res, 500, { ok: false, error: resp.error });
      const metrics = computeDashboardMetrics(resp.data);
      const logs = getRecentLogs();
      return sendJson(res, 200, { ok: true, network: resp.data, metrics, ...logs });
    }

    if (req.method === 'POST' && urlPath === '/api/route') {
      const body = await readRequestBody(req);
      const src = Number(body.src);
      const dst = Number(body.dst);
      const algo = String(body.algo || 'dijkstra');
      if (!Number.isInteger(src) || !Number.isInteger(dst)) {
        return sendJson(res, 400, { ok: false, error: 'Source and destination must be valid integer vertex IDs.' });
      }
      if (algo === 'compare') {
        const resp = await worker.call({ cmd: 'compare', src, dst });
        if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
        const primary = resp.results[0];
        if (primary && primary.reachable) {
          const pathText = primary.pathNames.join(' -> ');
          db.prepare(`
            INSERT INTO route_history (timestamp, source_id, source_name, destination_id, destination_name, algorithm, total_minutes, formatted_duration, path_text, execution_time_us)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
          `).run(
            nowIso(), src, primary.pathNames[0] || String(src),
            dst, primary.pathNames[primary.pathNames.length - 1] || String(dst),
            'Comparison (All 3)', primary.totalMinutes, primary.formattedDuration,
            pathText, primary.executionTimeUs
          );
          logActivity('COMPARE', `Compared algorithms: ${primary.pathNames[0]} -> ${primary.pathNames[primary.pathNames.length - 1]}`,
            `Duration ${primary.formattedDuration} (${primary.totalMinutes} min)`);
        }
        return sendJson(res, 200, { ok: true, results: resp.results, ...getRecentLogs() });
      }

      const resp = await worker.call({ cmd: 'route', src, dst, algo });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      const r = resp.result;
      if (r.reachable) {
        const sName = r.pathNames[0] || String(src);
        const dName = r.pathNames[r.pathNames.length - 1] || String(dst);
        db.prepare(`
          INSERT INTO route_history (timestamp, source_id, source_name, destination_id, destination_name, algorithm, total_minutes, formatted_duration, path_text, execution_time_us)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        `).run(
          nowIso(), src, sName, dst, dName,
          `${r.algorithm} (${r.representation})`, r.totalMinutes, r.formattedDuration,
          r.pathNames.join(' -> '), r.executionTimeUs
        );
        logActivity('ROUTE', `Route calculated: ${sName} -> ${dName}`,
          `${r.algorithm} found ${r.formattedDuration} in ${r.executionTimeUs.toFixed(2)} us`);
      } else {
        logActivity('ROUTE_FAIL', `Unreachable route query (${src} -> ${dst})`,
          r.error || 'No open path between selected intersections.');
      }
      return sendJson(res, 200, { ok: true, result: r, ...getRecentLogs() });
    }

    if (req.method === 'POST' && urlPath === '/api/roads/update') {
      const body = await readRequestBody(req);
      const roadId = Number(body.roadId);
      const travelTime = Number(body.travelTime);
      if (!Number.isInteger(roadId) || !Number.isFinite(travelTime) || travelTime < 0.5 || travelTime > 300) {
        return sendJson(res, 400, { ok: false, error: 'Travel time must be between 0.5 and 300 minutes.' });
      }
      const resp = await worker.call({ cmd: 'update_road', roadId, travelTime });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      const road = resp.data.roads.find((r) => r.id === roadId);
      logActivity('TRAFFIC_UPDATE',
        `Updated ${road ? road.name : `Road #${roadId}`} to ${formatDurationMinutes(travelTime)}`,
        `Congestion level: ${road ? road.congestion.toUpperCase() : 'UPDATED'} (${travelTime} min)`);
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/roads/close') {
      const body = await readRequestBody(req);
      const roadId = Number(body.roadId);
      const resp = await worker.call({ cmd: 'close_road', roadId });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      const road = resp.data.roads.find((r) => r.id === roadId);
      logActivity('ROAD_CLOSED', `Closed road: ${road ? road.name : `Road #${roadId}`}`,
        'Edge removed from active shortest-path routing while preserving record.');
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/roads/reopen') {
      const body = await readRequestBody(req);
      const roadId = Number(body.roadId);
      const resp = await worker.call({ cmd: 'reopen_road', roadId });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      const road = resp.data.roads.find((r) => r.id === roadId);
      logActivity('ROAD_REOPENED', `Reopened road: ${road ? road.name : `Road #${roadId}`}`,
        `Restored travel time ${road ? formatDurationMinutes(road.travelTime) : ''}`);
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/roads/add') {
      const body = await readRequestBody(req);
      const u = Number(body.u);
      const v = Number(body.v);
      const travelTime = Number(body.travelTime);
      const baseTime = Number(body.baseTime || travelTime);
      const name = String(body.name || '').trim();
      if (!name || !Number.isInteger(u) || !Number.isInteger(v) || u === v ||
          !Number.isFinite(travelTime) || travelTime < 0.5 || travelTime > 300) {
        return sendJson(res, 400, { ok: false, error: 'Provide a valid road name, distinct intersections u/v, and travel time (0.5–300 min).' });
      }
      const resp = await worker.call({
        cmd: 'add_road',
        road: {
          name, u, v, baseTime, travelTime,
          directed: Boolean(body.directed),
          roadType: String(body.roadType || 'internal'),
          isClosed: false,
          distanceKm: Number(body.distanceKm || 1.5),
          lanes: Number(body.lanes || 2)
        }
      });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      logActivity('ROAD_ADDED', `Added road: ${name} (${u} ${body.directed ? '->' : '<->'} ${v})`,
        `Travel time: ${formatDurationMinutes(travelTime)}`);
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/roads/delete') {
      const body = await readRequestBody(req);
      const roadId = Number(body.roadId);
      const prev = db.prepare('SELECT name FROM roads WHERE id = ?').get(roadId);
      const resp = await worker.call({ cmd: 'remove_road', roadId });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      logActivity('ROAD_REMOVED', `Removed road: ${prev ? prev.name : `Road #${roadId}`}`,
        'Edge deleted from graph representations and SQLite.');
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/intersections/add') {
      const body = await readRequestBody(req);
      const name = String(body.name || '').trim();
      if (!name) return sendJson(res, 400, { ok: false, error: 'Intersection name is required.' });
      const resp = await worker.call({
        cmd: 'add_intersection',
        intersection: {
          name,
          shortName: String(body.shortName || name),
          type: String(body.type || 'signal'),
          x: Number(body.x || 520),
          y: Number(body.y || 310),
          lat: Number(body.lat || 19.045),
          lon: Number(body.lon || 73.065),
          zone: String(body.zone || 'Kharghar'),
          signalCycleSec: Number(body.signalCycleSec || 60),
          initialSignal: 'green',
          hasSignal: true
        }
      });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      logActivity('VERTEX_ADDED', `Added intersection: ${name}`, `Vertex ID #${resp.addedIntersectionId}`);
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/intersections/delete') {
      const body = await readRequestBody(req);
      const id = Number(body.id);
      const resp = await worker.call({ cmd: 'remove_intersection', id });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      syncDbFromWorkerData(resp.data);
      logActivity('VERTEX_REMOVED', `Removed intersection #${id}`, 'Vertex and incident edges removed.');
      return sendJson(res, 200, {
        ok: true, network: resp.data, metrics: computeDashboardMetrics(resp.data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/reset') {
      seedDatabaseFromJson(true);
      const data = await initializeWorkerFromDb();
      return sendJson(res, 200, {
        ok: true, network: data, metrics: computeDashboardMetrics(data), ...getRecentLogs()
      });
    }

    if (req.method === 'POST' && urlPath === '/api/negative-demo') {
      const body = await readRequestBody(req);
      const mode = String(body.mode || 'valid_negative');
      const resp = await worker.call({ cmd: 'negative_demo', mode });
      if (!resp.ok) return sendJson(res, 400, { ok: false, error: resp.error });
      return sendJson(res, 200, resp);
    }

    if (req.method === 'GET' && urlPath === '/api/benchmarks') {
      return sendJson(res, 200, { ok: true, rows: parseBenchmarkCsv() });
    }

    if (req.method === 'POST' && urlPath === '/api/benchmarks/run') {
      await runExecFile(CLI_BIN, ['--benchmark', '--csv', BENCH_CSV_PATH]);
      const pyBin = fs.existsSync(path.join(ROOT, '.venv', 'bin', 'python'))
        ? path.join(ROOT, '.venv', 'bin', 'python')
        : 'python3';
      const chartScript = path.join(ROOT, 'scripts', 'generate_charts.py');
      if (fs.existsSync(chartScript)) {
        await runExecFile(pyBin, [chartScript]).catch(() => {});
      }
      logActivity('BENCHMARK', 'Executed reproducible C++ benchmark suite',
        'Generated measured runtimes across 10–2000 vertices (sparse & dense).');
      return sendJson(res, 200, { ok: true, rows: parseBenchmarkCsv(), ...getRecentLogs() });
    }

    if (req.method === 'GET' && urlPath === '/api/benchmarks/csv') {
      if (!fs.existsSync(BENCH_CSV_PATH)) {
        return sendJson(res, 404, { ok: false, error: 'Benchmark CSV not generated yet.' });
      }
      res.writeHead(200, {
        'Content-Type': 'text/csv; charset=utf-8',
        'Content-Disposition': 'attachment; filename="kharghar_traffic_benchmarks.csv"'
      });
      return fs.createReadStream(BENCH_CSV_PATH).pipe(res);
    }

    if (req.method === 'GET' && urlPath === '/api/tests') {
      if (!fs.existsSync(TEST_JSON_PATH)) {
        await runExecFile(TEST_BIN, []);
      }
      const data = JSON.parse(fs.readFileSync(TEST_JSON_PATH, 'utf8'));
      return sendJson(res, 200, { ok: true, ...data });
    }

    if (req.method === 'POST' && urlPath === '/api/tests/run') {
      await runExecFile(TEST_BIN, []);
      const data = JSON.parse(fs.readFileSync(TEST_JSON_PATH, 'utf8'));
      logActivity('TESTS', `Ran automated C++ test suite (${data.passed}/${data.total} PASS)`,
        'Validated edge cases, closures, negative weights, and negative cycles.');
      return sendJson(res, 200, { ok: true, ...data, ...getRecentLogs() });
    }

    if (req.method === 'GET' && serveStatic(urlPath, res)) {
      return;
    }

    sendJson(res, 404, { ok: false, error: `Not found: ${urlPath}` });
  } catch (err) {
    console.error('[Server error]', err);
    sendJson(res, 500, { ok: false, error: err.message });
  }
});

initializeWorkerFromDb()
  .then(() => {
    server.listen(PORT, HOST, () => {
      console.log(`Kharghar Traffic Congestion Analyzer listening at http://${HOST}:${PORT}`);
    });
  })
  .catch((err) => {
    console.error('Failed to start server:', err);
    process.exit(1);
  });

import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const PORT = 3059;
const BASE = `http://127.0.0.1:${PORT}`;

async function waitForServer(timeoutMs = 10000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(`${BASE}/api/health`);
      if (res.ok) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error('Server did not start within timeout');
}

async function callApi(urlPath, method = 'GET', body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(`${BASE}${urlPath}`, opts);
  const text = await res.text();
  let json = null;
  try {
    json = JSON.parse(text);
  } catch {
    // non-json (e.g., CSV)
  }
  return { status: res.status, json, text };
}

async function run() {
  const serverProc = spawn('node', ['backend/server.js'], {
    cwd: ROOT,
    env: { ...process.env, PORT: String(PORT) },
    stdio: ['ignore', 'pipe', 'pipe']
  });

  try {
    await waitForServer();
    console.log('[1] Health check OK');

    // Reset to clean Kharghar state first
    const resetInit = await callApi('/api/reset', 'POST', {});
    assert.equal(resetInit.status, 200);
    assert.equal(resetInit.json.network.intersections.length, 19);
    assert.equal(resetInit.json.network.roads.length, 38);

    // Verify no Pune references in live network
    const serialized = JSON.stringify(resetInit.json.network).toLowerCase();
    assert.equal(serialized.includes('pune'), false, 'Network must not contain Pune');
    assert.equal(serialized.includes('kharghar'), true, 'Network must focus on Kharghar');
    console.log('[2] Kharghar network verified (19 intersections, 38 roads, zero Pune references)');

    // Route compare (Ghansoli 0 -> Panvel 18)
    const cmp = await callApi('/api/route', 'POST', { src: 0, dst: 18, algo: 'compare' });
    assert.equal(cmp.status, 200);
    assert.equal(cmp.json.results.length, 3);
    const [dList, dMat, bf] = cmp.json.results;
    assert.equal(dList.reachable, true);
    assert.equal(dMat.reachable, true);
    assert.equal(bf.reachable, true);
    assert.equal(Math.abs(dList.totalMinutes - dMat.totalMinutes) < 1e-6, true);
    assert.equal(Math.abs(dList.totalMinutes - bf.totalMinutes) < 1e-6, true);
    assert.equal(dList.formattedDuration, '0 hr 37 min');
    console.log('[3] Compare all 3 algorithms parity verified:', dList.formattedDuration);

    // Road closure rerouting check: Kharghar Stn (6) -> Utsav Chowk (10)
    const beforeClose = await callApi('/api/route', 'POST', { src: 6, dst: 10, algo: 'dijkstra' });
    assert.equal(beforeClose.json.result.totalMinutes, 4.5);
    const closedRes = await callApi('/api/roads/close', 'POST', { roadId: 15 });
    assert.equal(closedRes.status, 200);
    const afterClose = await callApi('/api/route', 'POST', { src: 6, dst: 10, algo: 'dijkstra' });
    assert.equal(afterClose.json.result.reachable, true);
    assert.equal(afterClose.json.result.totalMinutes > 4.5, true);
    const reopenRes = await callApi('/api/roads/reopen', 'POST', { roadId: 15 });
    assert.equal(reopenRes.status, 200);
    const afterReopen = await callApi('/api/route', 'POST', { src: 6, dst: 10, algo: 'dijkstra' });
    assert.equal(afterReopen.json.result.totalMinutes, 4.5);
    console.log('[4] Road closure and reopening rerouting verified');

    // Travel time update + validation check
    const badUpdate = await callApi('/api/roads/update', 'POST', { roadId: 15, travelTime: -5 });
    assert.equal(badUpdate.status, 400);
    const updRes = await callApi('/api/roads/update', 'POST', { roadId: 15, travelTime: 18.5 });
    assert.equal(updRes.status, 200);
    const updatedRoad = updRes.json.network.roads.find((r) => r.id === 15);
    assert.equal(updatedRoad.travelTime, 18.5);
    console.log('[5] Road travel time update & validation verified');

    // Add & remove road
    const addRes = await callApi('/api/roads/add', 'POST', {
      name: 'Test Kharghar Link',
      u: 7,
      v: 11,
      travelTime: 5.5,
      directed: false,
      roadType: 'internal'
    });
    assert.equal(addRes.status, 200);
    assert.equal(addRes.json.network.roads.length, 39);
    const added = addRes.json.network.roads.find((r) => r.name === 'Test Kharghar Link');
    assert.ok(added);
    const delRes = await callApi('/api/roads/delete', 'POST', { roadId: added.id });
    assert.equal(delRes.status, 200);
    assert.equal(delRes.json.network.roads.length, 38);
    console.log('[6] Road insertion and deletion verified');

    // Negative weight & negative cycle isolated validation
    const negValid = await callApi('/api/negative-demo', 'POST', { mode: 'valid_negative' });
    assert.equal(negValid.json.results[0].negativeWeightDetected, true);
    assert.equal(negValid.json.results[1].success, true);
    assert.equal(negValid.json.results[1].totalMinutes, 5);
    const negCycle = await callApi('/api/negative-demo', 'POST', { mode: 'negative_cycle' });
    assert.equal(negCycle.json.results[1].negativeCycleDetected, true);
    assert.equal(negCycle.json.results[1].reachable, false);
    console.log('[7] Negative-weight rejection and negative-cycle detection verified');

    // Benchmarks & CSV + Tests endpoints
    const bench = await callApi('/api/benchmarks');
    assert.equal(bench.status, 200);
    assert.equal(bench.json.rows.length > 30, true);
    const csvRes = await callApi('/api/benchmarks/csv');
    assert.equal(csvRes.status, 200);
    assert.equal(csvRes.text.includes('avg_runtime_us'), true);
    const testsRes = await callApi('/api/tests');
    assert.equal(testsRes.status, 200);
    assert.equal(testsRes.json.passed, testsRes.json.total);
    console.log(`[8] Benchmarks (${bench.json.rows.length} rows), CSV export, and C++ tests (${testsRes.json.passed}/${testsRes.json.total}) verified`);

    // Final reset to pristine default state
    await callApi('/api/reset', 'POST', {});
    console.log('ALL INTEGRATION TESTS PASSED.');
  } finally {
    serverProc.kill('SIGTERM');
  }
}

run().catch((err) => {
  console.error('Integration test failed:', err);
  process.exit(1);
});

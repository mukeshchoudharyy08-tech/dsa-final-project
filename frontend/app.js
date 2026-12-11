(function () {
  const PAGE_META = {
    dashboard: {
      title: 'Overview Dashboard',
      subtitle: 'Navi Mumbai / Kharghar simulated road-network status and recent routing updates.'
    },
    map: {
      title: 'Road Map & Route Finder',
      subtitle: 'Interactive Navi Mumbai / Kharghar weighted graph with Dijkstra & Bellman-Ford routing.'
    },
    traffic: {
      title: 'Traffic & Road Management',
      subtitle: 'Modify travel times, close/reopen roads, add connections, and persist to SQLite.'
    },
    algorithms: {
      title: 'Algorithms & Graph Structures',
      subtitle: 'Compare Dijkstra and Bellman-Ford on identical inputs and inspect synchronized data structures.'
    },
    benchmarks: {
      title: 'Benchmarks & Tests',
      subtitle: 'Reproducible C++ chrono measurements (10–2000 vertices) and 18 edge-case validations.'
    }
  };

  let state = {
    network: null,
    metrics: null,
    activity: [],
    routes: [],
    benchmarks: [],
    tests: null,
    activeStructTab: 'adjlist',
    currentRoute: null
  };

  let mapInstance = null;

  async function api(url, method = 'GET', body = null) {
    const opts = { method, headers: {} };
    if (body !== null) {
      opts.headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(url, opts);
    const data = await res.json();
    if (!res.ok || data.ok === false) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function congestionBadge(cong, isClosed) {
    const key = isClosed ? 'closed' : (cong || 'free');
    return `<span class="badge badge-${key}">${key}</span>`;
  }

  function switchPage(pageKey) {
    document.querySelectorAll('.nav-item').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.page === pageKey);
    });
    document.querySelectorAll('.page').forEach((sec) => {
      sec.classList.toggle('active', sec.id === `page-${pageKey}`);
    });
    const meta = PAGE_META[pageKey] || PAGE_META.dashboard;
    document.getElementById('pageTitle').textContent = meta.title;
    document.getElementById('pageSubtitle').textContent = meta.subtitle;

    if (pageKey === 'map' && mapInstance) {
      mapInstance.render();
    }
  }

  function populateSelectors() {
    if (!state.network) return;
    const nodes = state.network.intersections || [];
    const roads = state.network.roads || [];
    const nodeOpts = nodes
      .map((n) => `<option value="${n.id}">[${n.id}] ${escapeHtml(n.name)} (${escapeHtml(n.zone)})</option>`)
      .join('');

    ['routeSource', 'routeDest', 'addRoadU', 'addRoadV', 'cmpSource', 'cmpDest'].forEach((id) => {
      const sel = document.getElementById(id);
      if (!sel) return;
      const prev = sel.value;
      sel.innerHTML = nodeOpts;
      if (prev && nodes.some((n) => String(n.id) === prev)) {
        sel.value = prev;
      } else if (id === 'routeSource' || id === 'cmpSource' || id === 'addRoadU') {
        sel.value = nodes[0] ? String(nodes[0].id) : '';
      } else if (id === 'routeDest' || id === 'cmpDest') {
        const panvel = nodes.find((n) => n.name === 'Panvel') || nodes[nodes.length - 1];
        sel.value = panvel ? String(panvel.id) : '';
      } else if (id === 'addRoadV') {
        sel.value = nodes[1] ? String(nodes[1].id) : '';
      }
    });

    const roadSel = document.getElementById('mgmtRoadSelect');
    if (roadSel) {
      const prevRoad = roadSel.value;
      const nodeMap = new Map(nodes.map((n) => [n.id, n.shortName || n.name]));
      roadSel.innerHTML = roads
        .map((r) => {
          const arrow = r.directed ? '&rarr;' : '&harr;';
          return `<option value="${r.id}">[${r.id}] ${escapeHtml(r.name)} (${escapeHtml(nodeMap.get(r.u) || r.u)} ${arrow} ${escapeHtml(nodeMap.get(r.v) || r.v)})</option>`;
        })
        .join('');
      if (prevRoad && roads.some((r) => String(r.id) === prevRoad)) {
        roadSel.value = prevRoad;
      }
      syncSelectedRoadWeightInput();
    }
  }

  function syncSelectedRoadWeightInput() {
    if (!state.network) return;
    const roadId = Number(document.getElementById('mgmtRoadSelect').value);
    const road = state.network.roads.find((r) => r.id === roadId);
    if (road) {
      document.getElementById('mgmtTravelTime').value = road.travelTime;
    }
  }

  function renderDashboard() {
    const m = state.metrics;
    if (!m) return;
    document.getElementById('kpiIntersections').textContent = m.totalIntersections;
    document.getElementById('kpiTotalRoads').textContent = m.totalRoads;
    document.getElementById('kpiActiveRoads').textContent = m.activeRoads;
    document.getElementById('kpiClosedRoads').textContent = m.closedRoads;
    document.getElementById('kpiCongestedRoads').textContent = m.congestedRoads;
    document.getElementById('kpiAvgTime').textContent = m.averageTravelTimeFormatted;
    document.getElementById('kpiAvgTimeMin').textContent = `${m.averageTravelTimeMinutes} min mean across open roads`;

    const dist = m.distribution || {};
    const total = Math.max(1, m.totalRoads);
    const distRows = [
      { key: 'free', label: 'Free Flowing', color: '#16a34a', count: dist.free || 0 },
      { key: 'moderate', label: 'Moderate', color: '#eab308', count: dist.moderate || 0 },
      { key: 'heavy', label: 'Heavy', color: '#f97316', count: dist.heavy || 0 },
      { key: 'severe', label: 'Severe', color: '#dc2626', count: dist.severe || 0 },
      { key: 'closed', label: 'Closed', color: '#64748b', count: dist.closed || 0 }
    ];
    document.getElementById('trafficDistributionList').innerHTML = distRows
      .map((row) => {
        const pct = ((row.count / total) * 100).toFixed(1);
        return `
          <div class="dist-row">
            <span style="font-weight:600;display:flex;align-items:center;gap:6px;">
              <span class="dot" style="background:${row.color}"></span>${row.label}
            </span>
            <div class="dist-track">
              <div class="dist-fill" style="width:${pct}%;background:${row.color}"></div>
            </div>
            <span style="text-align:right;font-weight:600;">${row.count} (${pct}%)</span>
          </div>
        `;
      })
      .join('');

    const feedEl = document.getElementById('recentActivityList');
    if (!state.activity || !state.activity.length) {
      feedEl.innerHTML = '<div class="alert-box alert-info">No recent updates logged yet.</div>';
    } else {
      feedEl.innerHTML = state.activity
        .slice(0, 10)
        .map((a) => `
          <div class="feed-item">
            <div class="feed-top">
              <span class="badge badge-cyan">${escapeHtml(a.action_type)}</span>
              <span class="feed-meta">${new Date(a.timestamp).toLocaleTimeString()}</span>
            </div>
            <div class="feed-title">${escapeHtml(a.summary)}</div>
            ${a.details ? `<div class="feed-meta">${escapeHtml(a.details)}</div>` : ''}
          </div>
        `)
        .join('');
    }

    const rBody = document.getElementById('recentRoutesTableBody');
    if (!state.routes || !state.routes.length) {
      rBody.innerHTML = '<tr><td colspan="6" style="text-align:center;color:var(--text-muted)">Run a shortest-path query on the Kharghar Map to populate history.</td></tr>';
    } else {
      rBody.innerHTML = state.routes
        .map((r) => `
          <tr>
            <td><strong>${escapeHtml(r.source_name)}</strong></td>
            <td><strong>${escapeHtml(r.destination_name)}</strong></td>
            <td>${escapeHtml(r.algorithm)}</td>
            <td><strong>${escapeHtml(r.formatted_duration)}</strong></td>
            <td class="mono">${Number(r.execution_time_us).toFixed(2)} &mu;s</td>
            <td>${escapeHtml(r.path_text)}</td>
          </tr>
        `)
        .join('');
    }
  }

  function renderRouteResult(r) {
    const box = document.getElementById('routeResultContent');
    const sub = document.getElementById('routeSummarySubtitle');
    if (!r) {
      sub.textContent = 'Select source, destination, and algorithm, then click Calculate Route.';
      box.innerHTML = '';
      return;
    }

    if (!r.success || !r.reachable) {
      sub.textContent = `${r.algorithm} (${r.representation})`;
      box.innerHTML = `
        <div class="alert-box alert-error">
          <strong>Route Unavailable:</strong> ${escapeHtml(r.error || 'Destination is unreachable from the selected source under current road closures and one-way constraints.')}
        </div>
        <div class="detail-kv">
          <span class="detail-k">Execution Time</span><span class="detail-v mono">${r.executionTimeUs.toFixed(2)} &mu;s</span>
          <span class="detail-k">Operations</span><span class="detail-v">${r.operations}</span>
        </div>
      `;
      return;
    }

    sub.textContent = `${r.algorithm} • ${r.representation}`;
    const segHtml = (r.segments || [])
      .map((s, idx) => `
        <div class="segment-item">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
            <strong>${idx + 1}. ${escapeHtml(s.roadName)}</strong>
            ${congestionBadge(s.congestion, false)}
          </div>
          <div style="margin-top:3px;color:var(--text-muted);">
            ${escapeHtml(s.fromName)} &rarr; ${escapeHtml(s.toName)} (${s.directed ? 'One-Way' : 'Two-Way'})
          </div>
          <div style="margin-top:2px;font-weight:700;color:var(--dark-cyan);">
            ${escapeHtml(s.formattedDuration)} <span style="font-weight:400;color:var(--text-muted)">(${s.weightMinutes} min)</span>
          </div>
        </div>
      `)
      .join('');

    box.innerHTML = `
      <div class="detail-kv">
        <span class="detail-k">Total Duration</span>
        <span class="detail-v" style="font-size:15px;color:var(--dark-cyan)">${escapeHtml(r.formattedDuration)}</span>
        <span class="detail-k">Internal Weight</span>
        <span class="detail-v">${r.totalMinutes.toFixed(2)} min</span>
        <span class="detail-k">Algorithm Time</span>
        <span class="detail-v mono">${r.executionTimeUs.toFixed(2)} &mu;s</span>
        <span class="detail-k">Relax / Ops</span>
        <span class="detail-v">${r.relaxations} relaxations • ${r.operations} ops</span>
        <span class="detail-k">Path</span>
        <span class="detail-v">${r.pathNames.map(escapeHtml).join(' &rarr; ')}</span>
      </div>
      <div class="segment-list">${segHtml}</div>
    `;
  }

  function renderIntersectionInspector(node) {
    const box = document.getElementById('mapInspectorContent');
    if (!state.network || !node) return;
    const nodeMap = new Map(state.network.intersections.map((n) => [n.id, n.shortName || n.name]));
    const connected = state.network.roads.filter((r) => r.u === node.id || r.v === node.id);

    const connHtml = connected
      .map((r) => {
        const otherId = r.u === node.id ? r.v : r.u;
        const dirHint = r.directed ? (r.u === node.id ? 'Outgoing &rarr;' : 'Incoming &larr;') : 'Two-Way &harr;';
        return `
          <div class="segment-item" style="border-left-color:var(--dark-cyan)">
            <div style="display:flex;justify-content:space-between;gap:6px;">
              <strong>[${r.id}] ${escapeHtml(r.name)}</strong>
              ${congestionBadge(r.congestion, r.isClosed)}
            </div>
            <div style="font-size:11.5px;color:var(--text-muted);margin-top:2px;">
              ${dirHint} ${escapeHtml(nodeMap.get(otherId) || otherId)} • ${window.formatDurationMinutes(r.travelTime)}
            </div>
          </div>
        `;
      })
      .join('');

    box.innerHTML = `
      <div class="detail-kv">
        <span class="detail-k">Intersection</span><span class="detail-v">${escapeHtml(node.name)}</span>
        <span class="detail-k">Vertex ID</span><span class="detail-v mono">${node.id}</span>
        <span class="detail-k">Zone / Type</span><span class="detail-v">${escapeHtml(node.zone)} (${escapeHtml(node.type)})</span>
        <span class="detail-k">Approx Coords</span><span class="detail-v mono">${Number(node.lat).toFixed(3)}, ${Number(node.lon).toFixed(3)}</span>
        <span class="detail-k">Signal Sim</span><span class="detail-v">${node.hasSignal ? `${node.signalCycleSec}s cycle (simulated)` : 'Unsignalized'}</span>
      </div>
      <div style="font-size:12px;font-weight:700;margin:8px 0 6px;">Connected Roads (${connected.length})</div>
      <div class="segment-list">${connHtml}</div>
    `;
  }

  function renderRoadInspector(road) {
    const box = document.getElementById('mapInspectorContent');
    if (!state.network || !road) return;
    const nodeMap = new Map(state.network.intersections.map((n) => [n.id, n.name]));
    box.innerHTML = `
      <div class="detail-kv">
        <span class="detail-k">Road Name</span><span class="detail-v">${escapeHtml(road.name)}</span>
        <span class="detail-k">Road ID</span><span class="detail-v mono">${road.id}</span>
        <span class="detail-k">Endpoints</span><span class="detail-v">${escapeHtml(nodeMap.get(road.u))} ${road.directed ? '&rarr;' : '&harr;'} ${escapeHtml(nodeMap.get(road.v))}</span>
        <span class="detail-k">Travel Weight</span><span class="detail-v">${window.formatDurationMinutes(road.travelTime)} (${road.travelTime} min)</span>
        <span class="detail-k">Base Time</span><span class="detail-v">${window.formatDurationMinutes(road.baseTime)}</span>
        <span class="detail-k">Road Type</span><span class="detail-v">${escapeHtml(road.roadType)} (${road.lanes} lanes, ${road.distanceKm} km)</span>
        <span class="detail-k">Direction</span><span class="detail-v">${road.directed ? 'One-Way (Directed)' : 'Two-Way (Undirected)'}</span>
        <span class="detail-k">Traffic Status</span><span class="detail-v">${congestionBadge(road.congestion, road.isClosed)}</span>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;">
        <button class="btn btn-outline btn-sm" id="inspQuickSpike">Spike +6 min</button>
        ${road.isClosed
          ? `<button class="btn btn-secondary btn-sm" id="inspQuickToggle">Reopen Road</button>`
          : `<button class="btn btn-danger btn-sm" id="inspQuickToggle">Close Road</button>`}
      </div>
    `;

    document.getElementById('inspQuickSpike').addEventListener('click', async () => {
      await handleRoadUpdate(road.id, Number((road.travelTime + 6).toFixed(1)));
    });
    document.getElementById('inspQuickToggle').addEventListener('click', async () => {
      if (road.isClosed) await handleRoadReopen(road.id);
      else await handleRoadClose(road.id);
    });
  }

  function renderTrafficTable() {
    if (!state.network) return;
    const filter = (document.getElementById('roadFilterInput').value || '').trim().toLowerCase();
    const nodeMap = new Map(state.network.intersections.map((n) => [n.id, n.shortName || n.name]));
    const rows = state.network.roads.filter((r) => {
      if (!filter) return true;
      const uName = (nodeMap.get(r.u) || '').toLowerCase();
      const vName = (nodeMap.get(r.v) || '').toLowerCase();
      return r.name.toLowerCase().includes(filter) || uName.includes(filter) || vName.includes(filter) || r.roadType.includes(filter);
    });

    const tbody = document.getElementById('mgmtRoadsTableBody');
    tbody.innerHTML = rows
      .map((r) => `
        <tr>
          <td class="mono">${r.id}</td>
          <td><strong>${escapeHtml(r.name)}</strong></td>
          <td>${escapeHtml(nodeMap.get(r.u))} ${r.directed ? '&rarr;' : '&harr;'} ${escapeHtml(nodeMap.get(r.v))}</td>
          <td>${escapeHtml(r.roadType)} <span style="color:var(--text-muted)">(${r.directed ? '1-way' : '2-way'})</span></td>
          <td>
            <strong>${window.formatDurationMinutes(r.travelTime)}</strong>
            <div style="font-size:11px;color:var(--text-muted)">${r.travelTime} min (base ${r.baseTime}m)</div>
          </td>
          <td>${congestionBadge(r.congestion, r.isClosed)}</td>
          <td style="white-space:nowrap;">
            ${r.isClosed
              ? `<button class="btn btn-secondary btn-sm" data-action="reopen" data-id="${r.id}">Reopen</button>`
              : `<button class="btn btn-outline btn-sm" data-action="close" data-id="${r.id}">Close</button>`}
            <button class="btn btn-danger btn-sm" data-action="delete" data-id="${r.id}">Remove</button>
          </td>
        </tr>
      `)
      .join('');

    tbody.querySelectorAll('button[data-action]').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const id = Number(btn.dataset.id);
        const action = btn.dataset.action;
        if (action === 'close') await handleRoadClose(id);
        else if (action === 'reopen') await handleRoadReopen(id);
        else if (action === 'delete') await handleRoadDelete(id);
      });
    });
  }

  function renderMemorySummary() {
    if (!state.network || !state.network.memoryStats) return;
    const m = state.network.memoryStats;
    const rows = [
      ['Adjacency List', 'O(V + E)', `${m.adjListBytes} bytes`, 'Dijkstra (Binary Min-Heap)'],
      ['Adjacency Matrix', 'O(V^2)', `${m.adjMatrixBytes} bytes`, 'Dijkstra (Matrix Comparison)'],
      ['Edge List', 'O(V + E)', `${m.edgeListBytes} bytes`, 'Bellman-Ford & Edge Updates']
    ];
    document.getElementById('memorySummaryTableBody').innerHTML = rows
      .map(([name, space, bytes, used]) => `
        <tr>
          <td><strong>${name}</strong></td>
          <td class="mono">${space}</td>
          <td class="mono">${bytes}</td>
          <td>${used}</td>
        </tr>
      `)
      .join('');
  }

  function renderStructurePreview() {
    if (!state.network) return;
    const box = document.getElementById('structurePreviewBox');
    const tab = state.activeStructTab;

    if (tab === 'adjlist') {
      const list = state.network.adjacencyListView || [];
      box.textContent = list
        .map((row) => {
          const nbrs = row.neighbors
            .map((nb) => `${nb.toName}(#${nb.toId}, road=${nb.roadId}, w=${nb.weight}m${nb.directed ? ', 1-way' : ''})`)
            .join('  ->  ');
          return `[${String(row.id).padStart(2, ' ')}] ${row.name.padEnd(25, ' ')} : ${nbrs || '(no open outgoing edges)'}`;
        })
        .join('\n');
    } else if (tab === 'matrix') {
      const mat = state.network.adjacencyMatrixView || [];
      const nodes = state.network.intersections || [];
      const header = '      ' + nodes.map((n) => String(n.id).padStart(5, ' ')).join(' ');
      const lines = mat.map((row, idx) => {
        const prefix = String(nodes[idx] ? nodes[idx].id : idx).padStart(4, ' ') + ' |';
        const vals = row.map((v) => (v === null ? '  INF' : String(Number(v).toFixed(1)).padStart(5, ' '))).join(' ');
        return prefix + vals;
      });
      box.textContent = header + '\n' + '-'.repeat(header.length) + '\n' + lines.join('\n');
    } else {
      const edges = state.network.edgeListView || [];
      box.textContent =
        `Total open directed edge entries: ${edges.length}\n\n` +
        edges
          .map((e, i) => `${String(i + 1).padStart(2, ' ')}. Road #${String(e.roadId).padStart(2, ' ')}: [${e.uId}] ${e.uName} -> [${e.vId}] ${e.vName}  (weight = ${e.weight} min / ${window.formatDurationMinutes(e.weight)})`)
          .join('\n');
    }
  }

  async function runComparison() {
    const src = Number(document.getElementById('cmpSource').value);
    const dst = Number(document.getElementById('cmpDest').value);
    const data = await api('/api/route', 'POST', { src, dst, algo: 'compare' });
    const tbody = document.getElementById('algoComparisonTableBody');
    tbody.innerHTML = (data.results || [])
      .map((r) => `
        <tr>
          <td><strong>${escapeHtml(r.algorithm)}</strong></td>
          <td>${escapeHtml(r.representation)}</td>
          <td>${r.reachable ? r.pathNames.map(escapeHtml).join(' &rarr; ') : `<span style="color:#991b1b">${escapeHtml(r.error || 'Unreachable')}</span>`}</td>
          <td><strong>${escapeHtml(r.formattedDuration)}</strong></td>
          <td class="mono">${r.executionTimeUs.toFixed(2)} &mu;s</td>
          <td>${r.relaxations}</td>
          <td>${r.operations}</td>
          <td class="mono">${escapeHtml(r.theoreticalTimeComplexity)}</td>
          <td class="mono">${escapeHtml(r.auxiliarySpaceComplexity)}</td>
        </tr>
      `)
      .join('');
    state.activity = data.activity || state.activity;
    state.routes = data.routes || state.routes;
    renderDashboard();
  }

  function renderBenchmarks() {
    const tbody = document.getElementById('benchmarkTableBody');
    if (!state.benchmarks || !state.benchmarks.length) {
      tbody.innerHTML = '<tr><td colspan="13" style="text-align:center">No benchmark rows found. Click Re-run C++ Benchmarks.</td></tr>';
      return;
    }
    tbody.innerHTML = state.benchmarks
      .map((r) => `
        <tr>
          <td><strong>${escapeHtml(r.dataset)}</strong></td>
          <td>${r.vertices}</td>
          <td>${r.edges}</td>
          <td class="mono">${r.density.toFixed(4)}</td>
          <td>${escapeHtml(r.topology)}</td>
          <td>${escapeHtml(r.algorithm)}</td>
          <td>${escapeHtml(r.representation)}</td>
          <td class="mono">${r.avgRuntimeUs.toFixed(2)}</td>
          <td class="mono">${r.medianRuntimeUs.toFixed(2)}</td>
          <td>${r.avgOperations}</td>
          <td>${r.avgRelaxations}</td>
          <td class="mono">${r.graphMemoryBytes}</td>
          <td><span class="badge ${r.correctnessOk ? 'badge-pass' : 'badge-fail'}">${r.correctnessOk ? 'PASS' : 'FAIL'}</span></td>
        </tr>
      `)
      .join('');
  }

  function renderTests() {
    if (!state.tests) return;
    document.getElementById('testSummaryText').textContent =
      `${state.tests.passed} / ${state.tests.total} automated C++ correctness & edge-case tests passed.`;
    document.getElementById('testsTableBody').innerHTML = (state.tests.tests || [])
      .map((t) => `
        <tr>
          <td class="mono">${t.id}</td>
          <td><strong>${escapeHtml(t.name)}</strong></td>
          <td>${escapeHtml(t.category)}</td>
          <td>${escapeHtml(t.input)}</td>
          <td>${escapeHtml(t.expected)}</td>
          <td>${escapeHtml(t.actual)}</td>
          <td><span class="badge ${t.status === 'PASS' ? 'badge-pass' : 'badge-fail'}">${escapeHtml(t.status)}</span></td>
        </tr>
      `)
      .join('');
  }

  async function refreshAll() {
    const [netRes, benchRes, testRes] = await Promise.all([
      api('/api/network'),
      api('/api/benchmarks'),
      api('/api/tests')
    ]);
    state.network = netRes.network;
    state.metrics = netRes.metrics;
    state.activity = netRes.activity;
    state.routes = netRes.routes;
    state.benchmarks = benchRes.rows || [];
    state.tests = testRes;

    populateSelectors();
    renderDashboard();
    renderTrafficTable();
    renderMemorySummary();
    renderStructurePreview();
    renderBenchmarks();
    renderTests();
    if (mapInstance) mapInstance.setData(state.network);
  }

  function applyNetworkUpdate(res) {
    state.network = res.network;
    state.metrics = res.metrics;
    if (res.activity) state.activity = res.activity;
    if (res.routes) state.routes = res.routes;
    populateSelectors();
    renderDashboard();
    renderTrafficTable();
    renderMemorySummary();
    renderStructurePreview();
    if (mapInstance) {
      mapInstance.setData(state.network);
      if (state.currentRoute) {
        calculateRoute().catch(() => {});
      }
    }
  }

  function showMgmtFeedback(msg, isError = false) {
    const el = document.getElementById('mgmtFeedback');
    el.innerHTML = `<div class="alert-box ${isError ? 'alert-error' : 'alert-info'}">${escapeHtml(msg)}</div>`;
  }

  async function calculateRoute() {
    const src = Number(document.getElementById('routeSource').value);
    const dst = Number(document.getElementById('routeDest').value);
    const algo = document.getElementById('routeAlgo').value;
    const res = await api('/api/route', 'POST', { src, dst, algo });
    state.currentRoute = res.result;
    if (res.activity) state.activity = res.activity;
    if (res.routes) state.routes = res.routes;
    renderRouteResult(res.result);
    renderDashboard();
    if (mapInstance) mapInstance.setRoute(res.result);
  }

  async function handleRoadUpdate(roadId, travelTime) {
    try {
      const res = await api('/api/roads/update', 'POST', { roadId, travelTime });
      applyNetworkUpdate(res);
      showMgmtFeedback(`Updated road #${roadId} to ${window.formatDurationMinutes(travelTime)} (${travelTime} min).`);
      const updatedRoad = res.network.roads.find((r) => r.id === roadId);
      if (updatedRoad && mapInstance && mapInstance.selectedType === 'road' && mapInstance.selectedId === roadId) {
        renderRoadInspector(updatedRoad);
      }
    } catch (err) {
      showMgmtFeedback(err.message, true);
    }
  }

  async function handleRoadClose(roadId) {
    try {
      const res = await api('/api/roads/close', 'POST', { roadId });
      applyNetworkUpdate(res);
      showMgmtFeedback(`Closed road #${roadId}. Subsequent routes will bypass it.`);
      const updatedRoad = res.network.roads.find((r) => r.id === roadId);
      if (updatedRoad && mapInstance && mapInstance.selectedType === 'road' && mapInstance.selectedId === roadId) {
        renderRoadInspector(updatedRoad);
      }
    } catch (err) {
      showMgmtFeedback(err.message, true);
    }
  }

  async function handleRoadReopen(roadId) {
    try {
      const res = await api('/api/roads/reopen', 'POST', { roadId });
      applyNetworkUpdate(res);
      showMgmtFeedback(`Reopened road #${roadId}. Road is available for routing again.`);
      const updatedRoad = res.network.roads.find((r) => r.id === roadId);
      if (updatedRoad && mapInstance && mapInstance.selectedType === 'road' && mapInstance.selectedId === roadId) {
        renderRoadInspector(updatedRoad);
      }
    } catch (err) {
      showMgmtFeedback(err.message, true);
    }
  }

  async function handleRoadDelete(roadId) {
    try {
      const res = await api('/api/roads/delete', 'POST', { roadId });
      applyNetworkUpdate(res);
      showMgmtFeedback(`Removed road #${roadId} from the graph and database.`);
    } catch (err) {
      showMgmtFeedback(err.message, true);
    }
  }

  function bindEvents() {
    document.querySelectorAll('.nav-item').forEach((btn) => {
      btn.addEventListener('click', () => switchPage(btn.dataset.page));
    });
    document.getElementById('btnQuickMap').addEventListener('click', () => switchPage('map'));
    document.getElementById('btnDashGoAlgorithms').addEventListener('click', () => switchPage('algorithms'));
    document.getElementById('btnRefreshAll').addEventListener('click', () => refreshAll());

    // Route bar
    document.getElementById('btnCalculateRoute').addEventListener('click', () => calculateRoute());
    document.getElementById('btnClearRoute').addEventListener('click', () => {
      state.currentRoute = null;
      renderRouteResult(null);
      if (mapInstance) mapInstance.setRoute(null);
    });
    document.getElementById('btnSwapRoute').addEventListener('click', () => {
      const s = document.getElementById('routeSource');
      const d = document.getElementById('routeDest');
      const tmp = s.value;
      s.value = d.value;
      d.value = tmp;
    });

    // Map controls
    document.getElementById('btnZoomIn').addEventListener('click', () => mapInstance.zoomIn());
    document.getElementById('btnZoomOut').addEventListener('click', () => mapInstance.zoomOut());
    document.getElementById('btnResetView').addEventListener('click', () => mapInstance.resetView());
    document.getElementById('btnFitNetwork').addEventListener('click', () => mapInstance.fitNetwork());

    // Traffic management
    document.getElementById('mgmtRoadSelect').addEventListener('change', syncSelectedRoadWeightInput);
    document.getElementById('roadFilterInput').addEventListener('input', renderTrafficTable);
    document.querySelectorAll('.preset-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const roadId = Number(document.getElementById('mgmtRoadSelect').value);
        const road = state.network && state.network.roads.find((r) => r.id === roadId);
        if (!road) return;
        const mult = Number(btn.dataset.mult);
        document.getElementById('mgmtTravelTime').value = Math.max(0.5, Number((road.baseTime * mult).toFixed(1)));
      });
    });

    document.getElementById('btnUpdateRoad').addEventListener('click', async () => {
      const roadId = Number(document.getElementById('mgmtRoadSelect').value);
      const travelTime = Number(document.getElementById('mgmtTravelTime').value);
      await handleRoadUpdate(roadId, travelTime);
    });
    document.getElementById('btnCloseRoad').addEventListener('click', async () => {
      const roadId = Number(document.getElementById('mgmtRoadSelect').value);
      await handleRoadClose(roadId);
    });
    document.getElementById('btnReopenRoad').addEventListener('click', async () => {
      const roadId = Number(document.getElementById('mgmtRoadSelect').value);
      await handleRoadReopen(roadId);
    });
    document.getElementById('btnAddRoad').addEventListener('click', async () => {
      try {
        const name = document.getElementById('addRoadName').value.trim();
        const u = Number(document.getElementById('addRoadU').value);
        const v = Number(document.getElementById('addRoadV').value);
        const travelTime = Number(document.getElementById('addRoadTime').value);
        const directed = document.getElementById('addRoadDirected').value === 'true';
        const roadType = document.getElementById('addRoadType').value;
        const res = await api('/api/roads/add', 'POST', { name, u, v, travelTime, baseTime: travelTime, directed, roadType });
        applyNetworkUpdate(res);
        document.getElementById('addRoadName').value = '';
        showMgmtFeedback(`Added road "${name}" (${window.formatDurationMinutes(travelTime)}).`);
      } catch (err) {
        showMgmtFeedback(err.message, true);
      }
    });
    document.getElementById('btnResetNetwork').addEventListener('click', async () => {
      try {
        const res = await api('/api/reset', 'POST', {});
        state.currentRoute = null;
        renderRouteResult(null);
        if (mapInstance) mapInstance.setRoute(null);
        applyNetworkUpdate(res);
        showMgmtFeedback('Simulation reset to default Navi Mumbai / Kharghar road network.');
      } catch (err) {
        showMgmtFeedback(err.message, true);
      }
    });

    // Algorithms & Structures
    document.getElementById('btnRunComparison').addEventListener('click', () => runComparison());
    document.querySelectorAll('.tab-btn[data-struct]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.tab-btn[data-struct]').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        state.activeStructTab = btn.dataset.struct;
        renderStructurePreview();
      });
    });

    async function runNegDemo(mode) {
      const data = await api('/api/negative-demo', 'POST', { mode });
      const out = document.getElementById('negativeDemoOutput');
      out.innerHTML = (data.results || [])
        .map((r) => `
          <div class="alert-box ${r.success ? 'alert-info' : 'alert-error'}">
            <strong>${escapeHtml(r.algorithm)}:</strong>
            ${r.success
              ? `Path = ${r.pathNames.map(escapeHtml).join(' &rarr; ')} | Cost = ${r.totalMinutes} min`
              : escapeHtml(r.error)}
          </div>
        `)
        .join('');
    }
    document.getElementById('btnNegValidDemo').addEventListener('click', () => runNegDemo('valid_negative'));
    document.getElementById('btnNegCycleDemo').addEventListener('click', () => runNegDemo('negative_cycle'));

    // Benchmarks & Tests
    document.getElementById('btnRunBenchmarks').addEventListener('click', async (e) => {
      const btn = e.currentTarget;
      btn.disabled = true;
      btn.textContent = 'Running C++ Benchmarks...';
      try {
        const res = await api('/api/benchmarks/run', 'POST', {});
        state.benchmarks = res.rows || [];
        if (res.activity) state.activity = res.activity;
        renderBenchmarks();
        renderDashboard();
        const ts = Date.now();
        ['chartImg1', 'chartImg2', 'chartImg3', 'chartImg4'].forEach((id) => {
          const img = document.getElementById(id);
          if (img) img.src = img.src.split('?')[0] + `?t=${ts}`;
        });
      } finally {
        btn.disabled = false;
        btn.textContent = 'Re-run C++ Benchmarks';
      }
    });

    document.getElementById('btnRunTests').addEventListener('click', async (e) => {
      const btn = e.currentTarget;
      btn.disabled = true;
      btn.textContent = 'Running Tests...';
      try {
        const res = await api('/api/tests/run', 'POST', {});
        state.tests = res;
        if (res.activity) state.activity = res.activity;
        renderTests();
        renderDashboard();
      } finally {
        btn.disabled = false;
        btn.textContent = 'Re-run Test Suite';
      }
    });
  }

  async function init() {
    mapInstance = new window.KhargharMap(
      document.getElementById('khargharMap'),
      document.getElementById('mapViewport'),
      document.getElementById('mapTooltip'),
      {
        onSelectIntersection: (node) => renderIntersectionInspector(node),
        onSelectRoad: (road) => renderRoadInspector(road)
      }
    );

    bindEvents();
    await refreshAll();
    // Run initial algorithm comparison & route so the page is rich immediately
    await runComparison().catch(() => {});

    const params = new URLSearchParams(window.location.search);
    const initialPage = params.get('page');
    if (initialPage && PAGE_META[initialPage]) {
      switchPage(initialPage);
    }
    if (params.get('autoroute') === '1') {
      await calculateRoute().catch(() => {});
    }
    if (params.get('scroll') === 'tests') {
      document.querySelectorAll('#page-benchmarks .grid-2').forEach((g) => {
        g.style.display = 'none';
      });
    } else if (params.get('scroll') === 'onlytests') {
      const cards = document.querySelectorAll('#page-benchmarks > .card');
      if (cards[0]) cards[0].style.display = 'none';
    }
  }

  window.addEventListener('DOMContentLoaded', init);
})();

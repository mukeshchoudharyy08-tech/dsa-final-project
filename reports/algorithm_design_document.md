# Algorithm Design Document — Case Study No. 51
## Real-Time Traffic Congestion Analyzer (Navi Mumbai / Kharghar)

---

## 1. Problem Definition
Urban mobility teams receive fluctuating travel times across road segments due to congestion, incidents, and lane closures, and must compute the minimum-travel-time route between any two intersections.

This investigation models the **Navi Mumbai / Kharghar** road network as a weighted mixed (directed and undirected) graph $G = (V, E, w)$ where:
- **Vertices ($V$)** represent road intersections, flyover hubs, roundabouts, and junctions (`19` locations including `Kharghar Railway Station`, `Utsav Chowk`, `Central Park`, `Hiranandani Complex`, `Sector 7`, `Sector 12`, `Sector 20`, `Sector 35`, `Little World Mall`, `Taloja Link Road`, `CBD Belapur`, `Nerul`, `Seawoods`, `Vashi`, `Kopar Khairane`, `Ghansoli`, `Taloja`, `Kalamboli`, and `Panvel`).
- **Edges ($E$)** represent road segments (`38` logical roads expanded to open directed edges based on one-way/two-way rules).
- **Edge weights ($w(u, v)$)** represent simulated road-segment travel time in **minutes** (non-negative for realistic road traffic).

---

## 2. Explicit Input & Output Specification

### Input Format
1. **Network Graph Definition** (`data/kharghar_network.json` / SQLite `traffic_network.db` / CLI custom input):
   - `intersections[]`: `{ id, name, shortName, type, x, y, lat, lon, zone, signalCycleSec, initialSignal, hasSignal }`
   - `roads[]`: `{ id, name, u, v, baseTime, travelTime, directed, roadType, isClosed, distanceKm, lanes }`
2. **Route Query**: `(sourceId, destinationId, algorithm)` where `algorithm ∈ {dijkstra, matrix, bellman}`.
3. **Dynamic Traffic Update**: `(roadId, newTravelTime)` or `(roadId, close | reopen)` or graph mutation `(add | remove vertex/edge)`.

### Expected Output Format
1. **Reachable Route**:
   - `totalMinutes` (internal floating-point minutes) and `formattedDuration` (`X hr YY min [ZZ sec]`, e.g., `0 hr 37 min`).
   - Ordered vertex sequence `pathIds` & `pathNames` and segment-by-segment `segments[]` breakdown.
   - Algorithmic instrumentation: `executionTimeUs` (microseconds via `std::chrono::steady_clock`), `relaxations`, `operations`, `auxiliaryBytes`.
2. **Unreachable / Invalid / Safeguard States**:
   - Disconnected or one-way blocked destination $\rightarrow$ `reachable = false`, `formattedDuration = "Unreachable"`.
   - Negative edge weight in Dijkstra $\rightarrow$ `success = false`, `negativeWeightDetected = true` (explicit rejection).
   - Reachable negative cycle affecting destination in Bellman-Ford $\rightarrow$ `success = false`, `negativeCycleDetected = true`, `dstAffectedByNegativeCycle = true` (no finite path reported).

---

## 3. Assumptions, Constraints & Success Criteria

### Assumptions
- Travel times in the Kharghar model are **simulated academic model weights** (non-negative minutes), not live GPS/sensor streams.
- Indian left-hand traffic conventions apply; one-way roads (`directed = true`) permit traversal only along $u \rightarrow v$, while two-way roads (`directed = false`) expand symmetrically into $u \rightarrow v$ and $v \rightarrow u$.
- Road closure sets `isClosed = true`, excluding the edge from shortest-path relaxation while retaining its record ID and metadata for reopening.
- Traffic signals are simulated independently for visual context and are not claimed as live adaptive signal control.

### Constraints
- All road-management updates validate `0.5 <= travelTime <= 300` minutes.
- Negative weights are permitted only inside isolated algorithm-validation tests (`--negative-test` / `/api/negative-demo`), never in normal road traffic updates.
- Graph mutations synchronize all three representations (`Adjacency List`, `Adjacency Matrix`, `Edge List`) and SQLite persistence atomically.

### Success Criteria
- Exact shortest-path cost parity between Dijkstra (List), Dijkstra (Matrix), and Bellman-Ford on all non-negative graphs.
- 100% pass rate across all 18 deterministic correctness and boundary tests (`tests/test_suite.cpp`).
- Reproducible timing separation between graph generation and algorithm execution across 10–2000 vertices.

---

## 4. Data-Structure Justification

| Structure | Implementation (`src/traffic_engine.hpp`) | Space | Used By | Justification |
|---|---|---|---|---|
| **Adjacency List** | `std::vector<std::vector<AdjEntry>>` | $O(V + E)$ | Dijkstra (Min-Heap) | Urban road networks are sparse ($E \approx 2V\text{--}4V$); iterating only outgoing neighbors avoids scanning $V$ empty cells per vertex. |
| **Adjacency Matrix** | `std::vector<std::vector<MatrixCell>>` | $O(V^2)$ | Dijkstra (Matrix) | Provides $O(1)$ edge lookup, useful for academic comparison and dense graphs, but wastes quadratic memory on large sparse road maps ($24\text{ MB}$ vs $164\text{ KB}$ at $V=1000$). |
| **Edge List** | `std::vector<RoadEdge>` & `std::vector<DirectedEdge>` | $O(V + E)$ | Bellman-Ford, SQLite sync | Flat contiguous storage of all directed edges allows linear-cache-friendly passes in Bellman-Ford and preserves closed-road metadata independently. |
| **Min-Heap (PQ)** | `std::priority_queue<HeapNode, vector, greater>` | $O(V + E)$ | Dijkstra (List) | Extracts the minimum-distance frontier vertex in $O(\log V)$ without scanning all $V$ vertices. |
| **Distance & Parent Arrays** | `std::vector<double> dist`, `std::vector<int> parentIdx, parentRoad` | $O(V)$ | All algorithms | $O(1)$ indexed updates and deterministic path + exact edge-ID reconstruction (important when duplicate parallel roads exist). |

---

## 5. Pseudocode

### A. Dijkstra's Algorithm (Adjacency List + Binary Min-Heap)
```text
DIJKSTRA_ADJ_LIST(G, src, dst):
  if src or dst invalid: return ERROR
  for each open road r in G.roads:
    if r.travelTime < 0: return REJECT("Negative edge weight detected")

  dist[0..V-1] = +INF; parentIdx[0..V-1] = -1; parentRoad[0..V-1] = -1
  dist[src] = 0
  PQ = min_priority_queue()
  PQ.push((0, src))

  while PQ is not empty:
    (d, u) = PQ.pop_min()
    if d > dist[u]: continue          // stale heap entry
    if u == dst: break                // target settled early

    for each open edge (v, roadId, w) in G.adjList[u]:
      if dist[u] + w < dist[v]:
        dist[v] = dist[u] + w
        parentIdx[v] = u
        parentRoad[v] = roadId
        PQ.push((dist[v], v))

  return RECONSTRUCT_PATH(src, dst, dist, parentIdx, parentRoad)
```

### B. Bellman-Ford Algorithm (Edge List + Early Stopping + Cycle BFS)
```text
BELLMAN_FORD(G, src, dst):
  if src or dst invalid: return ERROR
  dist[0..V-1] = +INF; parentIdx[0..V-1] = -1; parentRoad[0..V-1] = -1
  dist[src] = 0

  for pass = 1 to V - 1:
    updated = false
    for each open directed edge (u, v, roadId, w) in G.directedEdges:
      if dist[u] != +INF and dist[u] + w < dist[v]:
        dist[v] = dist[u] + w
        parentIdx[v] = u
        parentRoad[v] = roadId
        updated = true
    if not updated: break             // early termination

  // V-th pass: reachable negative-cycle detection
  inCycleReach[0..V-1] = false; Q = empty_queue()
  for each open directed edge (u, v, roadId, w) in G.directedEdges:
    if dist[u] != +INF and dist[u] + w < dist[v]:
      negativeCycleDetected = true
      if not inCycleReach[v]:
        inCycleReach[v] = true; Q.push(v)

  while Q not empty:                  // propagate cycle reachability
    cur = Q.pop()
    for each (nbr, ...) in G.adjList[cur]:
      if not inCycleReach[nbr]:
        inCycleReach[nbr] = true; Q.push(nbr)

  if inCycleReach[dst]:
    return UNDEFINED("Reachable negative cycle affects destination")
  return RECONSTRUCT_PATH(src, dst, dist, parentIdx, parentRoad)
```

---

## 6. Correctness Reasoning
1. **Dijkstra Loop Invariant**: When vertex $u$ is popped from the min-heap with non-stale distance `dist[u]`, every remaining unvisited vertex $x$ has `dist[x] >= dist[u]`. Because all open edge weights satisfy $w \ge 0$, no future path passing through an unvisited vertex $x$ can yield a total weight strictly less than `dist[u]`. Thus `dist[u]` is final upon settlement.
2. **Bellman-Ford Loop Invariant**: After $k$ complete relaxation passes, `dist[v]` holds at most the shortest walk weight from `src` to `v` using at most $k$ edges. Any simple path has at most $V - 1$ edges, so $V - 1$ passes suffice unless a negative-weight cycle is reachable.
3. **Early Termination**: If pass $k$ performs zero relaxations, then pass $k+1$ would also perform zero relaxations; terminating early preserves exact correctness while speeding up practical graphs.
4. **Negative-Cycle Safeguard**: A relaxation occurring on the $V$-th pass implies a reachable negative-weight cycle. Propagating reachability via BFS ensures that if `dst` can be reached from that cycle, no finite shortest path is falsely returned.

---

## 7. Complexity Analysis (Verified Against Implementation)
- **Dijkstra (Adjacency List + Binary Min-Heap)**:
  - Time: $O((V + E) \log V)$ because each vertex is settled once and each open directed edge triggers at most one heap push of size $O(E)$ with $\log E \le \log V^2 = 2\log V$.
  - Auxiliary Space: $O(V + E)$ for `adjList_` plus $O(V)$ for `dist`, `parentIdx`, `parentRoad` and $O(E)$ worst-case stale heap entries.
- **Dijkstra (Adjacency Matrix)**:
  - Time: $O(V^2)$ — $V$ iterations each scanning $V$ vertices for the unvisited minimum and $V$ matrix columns for relaxation.
  - Auxiliary Space: $O(V^2)$ for the `MatrixCell` grid plus $O(V)$ working arrays.
- **Bellman-Ford (Edge List)**:
  - Time: $O(V \cdot E)$ worst-case ($V - 1$ passes over $E$ directed edges), often $O(k \cdot E)$ with $k \ll V$ in practice due to early termination.
  - Auxiliary Space: $O(V + E)$ for `directedEdges_` and $O(V)$ for `dist`, `parentIdx`, `parentRoad`, and BFS `inCycleReach`.

#include "json_mini.hpp"
#include "traffic_engine.hpp"

#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string>
#include <vector>

using namespace traffic;

namespace {

json_mini::Value pathResultToJson(const PathResult& r) {
  json_mini::Value o = json_mini::Value::make_obj();
  o.obj_val["success"] = json_mini::Value::make_bool(r.success);
  o.obj_val["reachable"] = json_mini::Value::make_bool(r.reachable);
  o.obj_val["negativeWeightDetected"] = json_mini::Value::make_bool(r.negativeWeightDetected);
  o.obj_val["negativeCycleDetected"] = json_mini::Value::make_bool(r.negativeCycleDetected);
  o.obj_val["dstAffectedByNegativeCycle"] = json_mini::Value::make_bool(r.dstAffectedByNegativeCycle);
  o.obj_val["algorithm"] = json_mini::Value::make_str(r.algorithm);
  o.obj_val["representation"] = json_mini::Value::make_str(r.representation);
  o.obj_val["theoreticalTimeComplexity"] = json_mini::Value::make_str(r.theoreticalTimeComplexity);
  o.obj_val["auxiliarySpaceComplexity"] = json_mini::Value::make_str(r.auxiliarySpaceComplexity);
  o.obj_val["sourceId"] = json_mini::Value::make_num(r.sourceId);
  o.obj_val["destinationId"] = json_mini::Value::make_num(r.destinationId);
  o.obj_val["totalMinutes"] = json_mini::Value::make_num(r.totalMinutes);
  o.obj_val["formattedDuration"] = json_mini::Value::make_str(r.formattedDuration);
  o.obj_val["executionTimeUs"] = json_mini::Value::make_num(r.executionTimeUs);
  o.obj_val["relaxations"] = json_mini::Value::make_num(static_cast<double>(r.relaxations));
  o.obj_val["operations"] = json_mini::Value::make_num(static_cast<double>(r.operations));
  o.obj_val["passesExecuted"] = json_mini::Value::make_num(r.passesExecuted);
  o.obj_val["auxiliaryBytes"] = json_mini::Value::make_num(static_cast<double>(r.auxiliaryBytes));
  o.obj_val["error"] = json_mini::Value::make_str(r.error);

  json_mini::Value ids = json_mini::Value::make_arr();
  for (int id : r.pathIds) ids.arr_val.push_back(json_mini::Value::make_num(id));
  o.obj_val["pathIds"] = std::move(ids);

  json_mini::Value names = json_mini::Value::make_arr();
  for (const auto& nm : r.pathNames) names.arr_val.push_back(json_mini::Value::make_str(nm));
  o.obj_val["pathNames"] = std::move(names);

  json_mini::Value segs = json_mini::Value::make_arr();
  for (const auto& s : r.segments) {
    json_mini::Value so = json_mini::Value::make_obj();
    so.obj_val["roadId"] = json_mini::Value::make_num(s.roadId);
    so.obj_val["roadName"] = json_mini::Value::make_str(s.roadName);
    so.obj_val["fromId"] = json_mini::Value::make_num(s.fromId);
    so.obj_val["fromName"] = json_mini::Value::make_str(s.fromName);
    so.obj_val["toId"] = json_mini::Value::make_num(s.toId);
    so.obj_val["toName"] = json_mini::Value::make_str(s.toName);
    so.obj_val["weightMinutes"] = json_mini::Value::make_num(s.weightMinutes);
    so.obj_val["formattedDuration"] = json_mini::Value::make_str(s.formattedDuration);
    so.obj_val["roadType"] = json_mini::Value::make_str(s.roadType);
    so.obj_val["directed"] = json_mini::Value::make_bool(s.directed);
    so.obj_val["congestion"] = json_mini::Value::make_str(s.congestion);
    segs.arr_val.push_back(std::move(so));
  }
  o.obj_val["segments"] = std::move(segs);
  return o;
}

json_mini::Value graphStateToJson(const TrafficGraph& g) {
  json_mini::Value root = json_mini::parse(g.toJsonString());
  MemoryStats mem = g.memoryStats();
  json_mini::Value m = json_mini::Value::make_obj();
  m.obj_val["vertices"] = json_mini::Value::make_num(static_cast<double>(mem.vertices));
  m.obj_val["logicalEdges"] = json_mini::Value::make_num(static_cast<double>(mem.logicalEdges));
  m.obj_val["directedExpandedEdges"] = json_mini::Value::make_num(static_cast<double>(mem.directedExpandedEdges));
  m.obj_val["adjListBytes"] = json_mini::Value::make_num(static_cast<double>(mem.adjListBytes));
  m.obj_val["adjMatrixBytes"] = json_mini::Value::make_num(static_cast<double>(mem.adjMatrixBytes));
  m.obj_val["edgeListBytes"] = json_mini::Value::make_num(static_cast<double>(mem.edgeListBytes));
  root.obj_val["memoryStats"] = std::move(m);

  // Adjacency list view
  json_mini::Value adjOut = json_mini::Value::make_arr();
  const auto& nodes = g.intersections();
  const auto& adj = g.adjList();
  for (size_t i = 0; i < nodes.size(); ++i) {
    json_mini::Value row = json_mini::Value::make_obj();
    row.obj_val["id"] = json_mini::Value::make_num(nodes[i].id);
    row.obj_val["name"] = json_mini::Value::make_str(nodes[i].name);
    json_mini::Value nbrs = json_mini::Value::make_arr();
    for (const auto& e : adj[i]) {
      json_mini::Value no = json_mini::Value::make_obj();
      no.obj_val["toId"] = json_mini::Value::make_num(nodes[e.toIdx].id);
      no.obj_val["toName"] = json_mini::Value::make_str(nodes[e.toIdx].shortName);
      no.obj_val["roadId"] = json_mini::Value::make_num(e.roadId);
      no.obj_val["weight"] = json_mini::Value::make_num(e.weight);
      no.obj_val["directed"] = json_mini::Value::make_bool(e.directed);
      nbrs.arr_val.push_back(std::move(no));
    }
    row.obj_val["neighbors"] = std::move(nbrs);
    adjOut.arr_val.push_back(std::move(row));
  }
  root.obj_val["adjacencyListView"] = std::move(adjOut);

  // Adjacency matrix view
  json_mini::Value matOut = json_mini::Value::make_arr();
  const auto& mat = g.adjMatrix();
  for (size_t i = 0; i < mat.size(); ++i) {
    json_mini::Value row = json_mini::Value::make_arr();
    for (size_t j = 0; j < mat[i].size(); ++j) {
      if (mat[i][j].hasEdge) {
        row.arr_val.push_back(json_mini::Value::make_num(mat[i][j].weight));
      } else if (i == j) {
        row.arr_val.push_back(json_mini::Value::make_num(0));
      } else {
        row.arr_val.push_back(json_mini::Value::make_null());
      }
    }
    matOut.arr_val.push_back(std::move(row));
  }
  root.obj_val["adjacencyMatrixView"] = std::move(matOut);

  // Directed Edge List view
  json_mini::Value elOut = json_mini::Value::make_arr();
  for (const auto& e : g.directedEdges()) {
    json_mini::Value eo = json_mini::Value::make_obj();
    eo.obj_val["uId"] = json_mini::Value::make_num(nodes[e.uIdx].id);
    eo.obj_val["uName"] = json_mini::Value::make_str(nodes[e.uIdx].shortName);
    eo.obj_val["vId"] = json_mini::Value::make_num(nodes[e.vIdx].id);
    eo.obj_val["vName"] = json_mini::Value::make_str(nodes[e.vIdx].shortName);
    eo.obj_val["roadId"] = json_mini::Value::make_num(e.roadId);
    eo.obj_val["weight"] = json_mini::Value::make_num(e.weight);
    elOut.arr_val.push_back(std::move(eo));
  }
  root.obj_val["edgeListView"] = std::move(elOut);

  return root;
}

void printPathResult(const PathResult& r) {
  std::cout << "\n[" << r.algorithm << " | " << r.representation << "]\n";
  std::cout << "  Complexity  : Time " << r.theoreticalTimeComplexity
            << " | Aux Space " << r.auxiliarySpaceComplexity << "\n";
  if (!r.error.empty()) {
    std::cout << "  Status      : ERROR - " << r.error << "\n";
    std::cout << "  Exec Time   : " << std::fixed << std::setprecision(2) << r.executionTimeUs << " us\n";
    return;
  }
  if (!r.reachable) {
    std::cout << "  Status      : UNREACHABLE (no open path from " << r.sourceId << " to " << r.destinationId << ")\n";
    std::cout << "  Exec Time   : " << std::fixed << std::setprecision(2) << r.executionTimeUs << " us\n";
    return;
  }
  std::cout << "  Travel Time : " << r.formattedDuration << " (" << std::fixed << std::setprecision(2)
            << r.totalMinutes << " min)\n";
  std::cout << "  Exec Time   : " << std::fixed << std::setprecision(2) << r.executionTimeUs
            << " us | Relaxations: " << r.relaxations << " | Operations: " << r.operations << "\n";
  std::cout << "  Route       : ";
  for (size_t i = 0; i < r.pathNames.size(); ++i) {
    if (i > 0) std::cout << " -> ";
    std::cout << r.pathNames[i] << " (" << r.pathIds[i] << ")";
  }
  std::cout << "\n";
  for (const auto& s : r.segments) {
    std::cout << "    * [" << s.roadId << "] " << s.roadName << " ("
              << (s.directed ? "One-Way" : "Two-Way") << ", " << s.roadType << "): "
              << s.fromName << " -> " << s.toName << " | " << s.formattedDuration
              << " (" << s.weightMinutes << " min, " << s.congestion << ")\n";
  }
}

void printPseudocode() {
  std::cout << "\n=== ALGORITHM PSEUDOCODE & CORRECTNESS ===\n\n"
            << "1. DIJKSTRA (Adjacency List + Binary Min-Heap) — Time: O((V+E) log V)\n"
            << "   - Precondition: All open edge weights w(u,v) >= 0.\n"
            << "   - Init dist[s]=0, dist[v]=INF, parent[v]=-1; push (0, s) into min-heap.\n"
            << "   - While heap not empty:\n"
            << "       (d, u) = pop_min(); if d > dist[u] continue; if u == dst break;\n"
            << "       For each open edge (u, v, w) in Adj[u]:\n"
            << "         if dist[u] + w < dist[v]: dist[v]=dist[u]+w; parent[v]=u; push(dist[v], v)\n"
            << "   - Correctness Invariant: Because weights >= 0, once u is popped with minimal\n"
            << "     tentative distance, no remaining path via unvisited vertices can be shorter.\n\n"
            << "2. BELLMAN-FORD (Edge List) — Time: O(V * E)\n"
            << "   - Init dist[s]=0, dist[v]=INF.\n"
            << "   - Repeat up to V-1 passes:\n"
            << "       updated = false\n"
            << "       For each open directed edge (u, v, w):\n"
            << "         if dist[u] != INF and dist[u] + w < dist[v]:\n"
            << "           dist[v] = dist[u] + w; parent[v] = u; updated = true\n"
            << "       if not updated: break  // early termination\n"
            << "   - V-th pass: Any edge still relaxable marks a reachable negative cycle.\n"
            << "     Propagate via BFS to flag vertices whose shortest path is undefined (-INF).\n";
}

void printInspect(const TrafficGraph& g) {
  MemoryStats m = g.memoryStats();
  std::cout << "=== NAVI MUMBAI / KHARGHAR GRAPH INSPECTION ===\n";
  std::cout << "Intersections (V)       : " << m.vertices << "\n";
  std::cout << "Road Records (Logical E): " << m.logicalEdges << "\n";
  std::cout << "Open Directed Edges     : " << m.directedExpandedEdges << "\n";
  std::cout << "Memory - Adj List       : " << m.adjListBytes << " bytes  [O(V + E)]\n";
  std::cout << "Memory - Adj Matrix     : " << m.adjMatrixBytes << " bytes  [O(V^2)]\n";
  std::cout << "Memory - Edge List      : " << m.edgeListBytes << " bytes  [O(V + E)]\n\n";

  std::cout << "Intersections:\n";
  for (const auto& n : g.intersections()) {
    std::cout << "  [" << std::setw(2) << n.id << "] " << std::left << std::setw(26) << n.name
              << " (" << n.zone << ", " << n.type << ")\n";
  }
  std::cout << "\nRoads:\n";
  for (const auto& r : g.roads()) {
    std::string status = r.isClosed ? "CLOSED" : classifyCongestion(r.baseTime, r.travelTime, r.isClosed);
    std::cout << "  [" << std::setw(2) << r.id << "] " << std::left << std::setw(36) << r.name
              << " " << r.u << (r.directed ? " -> " : " <-> ") << r.v
              << " | " << formatDurationMinutes(r.travelTime)
              << " (" << r.travelTime << "m) [" << status << "]\n";
  }
}

void runInteractiveMenu(TrafficGraph& g) {
  while (true) {
    std::cout << "\n==========================================================\n"
              << " CASE STUDY 51: KHARGHAR TRAFFIC CONGESTION ANALYZER (CLI)\n"
              << "==========================================================\n"
              << " 1. Inspect Graph, Adjacency List, Matrix & Edge List\n"
              << " 2. Calculate Shortest Path (Dijkstra List / Matrix / Bellman-Ford)\n"
              << " 3. Compare All Algorithms (Identical Graph)\n"
              << " 4. Update Road Travel Time (Simulate Congestion)\n"
              << " 5. Close or Reopen a Road\n"
              << " 6. Add or Remove Intersection / Road (Graph Mutation)\n"
              << " 7. Enter Custom Graph (Directed/Undirected, Manual Input)\n"
              << " 8. Negative-Weight & Negative-Cycle Validation Experiment\n"
              << " 9. Run Reproducible Benchmark Suite -> CSV\n"
              << "10. Show Pseudocode & Correctness Reasoning\n"
              << " 0. Exit\n"
              << "Select option: ";

    int choice = -1;
    if (!(std::cin >> choice)) {
      std::cin.clear();
      std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
      continue;
    }

    if (choice == 0) break;

    if (choice == 1) {
      printInspect(g);
    } else if (choice == 2) {
      int s, d, a;
      std::cout << "Source vertex ID: ";
      std::cin >> s;
      std::cout << "Destination vertex ID: ";
      std::cin >> d;
      std::cout << "Algorithm (1=Dijkstra AdjList, 2=Dijkstra AdjMatrix, 3=Bellman-Ford): ";
      std::cin >> a;
      if (a == 1) printPathResult(g.dijkstraAdjList(s, d));
      else if (a == 2) printPathResult(g.dijkstraAdjMatrix(s, d));
      else printPathResult(g.bellmanFord(s, d));
    } else if (choice == 3) {
      int s, d;
      std::cout << "Source vertex ID: ";
      std::cin >> s;
      std::cout << "Destination vertex ID: ";
      std::cin >> d;
      printPathResult(g.dijkstraAdjList(s, d));
      printPathResult(g.dijkstraAdjMatrix(s, d));
      printPathResult(g.bellmanFord(s, d));
    } else if (choice == 4) {
      int rId;
      double wt;
      std::cout << "Road ID: ";
      std::cin >> rId;
      std::cout << "New travel time (minutes): ";
      std::cin >> wt;
      std::string err;
      if (g.updateRoadWeight(rId, wt, err)) {
        std::cout << "Updated road " << rId << " to " << formatDurationMinutes(wt) << ".\n";
      } else {
        std::cout << "Error: " << err << "\n";
      }
    } else if (choice == 5) {
      int rId, op;
      std::cout << "Road ID: ";
      std::cin >> rId;
      std::cout << "1=Close road, 2=Reopen road: ";
      std::cin >> op;
      std::string err;
      bool ok = (op == 1) ? g.closeRoad(rId, err) : g.reopenRoad(rId, err);
      std::cout << (ok ? "Success.\n" : ("Error: " + err + "\n"));
    } else if (choice == 6) {
      int op;
      std::cout << "1=Add Vertex, 2=Remove Vertex, 3=Add Road, 4=Remove Road: ";
      std::cin >> op;
      std::string err;
      if (op == 1) {
        Intersection node;
        node.id = g.nextIntersectionId();
        std::cout << "Assigned ID " << node.id << ". Enter name (single line): ";
        std::cin.ignore();
        std::getline(std::cin, node.name);
        node.shortName = node.name;
        std::cout << (g.addIntersection(node, err) ? "Added.\n" : ("Error: " + err + "\n"));
      } else if (op == 2) {
        int id;
        std::cout << "Vertex ID to remove: ";
        std::cin >> id;
        std::cout << (g.removeIntersection(id, err) ? "Removed.\n" : ("Error: " + err + "\n"));
      } else if (op == 3) {
        RoadEdge r;
        r.id = g.nextRoadId();
        int dirFlag = 0;
        std::cout << "Assigned Road ID " << r.id << ". Enter u v travelTime directed(1/0): ";
        std::cin >> r.u >> r.v >> r.travelTime >> dirFlag;
        r.baseTime = r.travelTime;
        r.directed = (dirFlag == 1);
        r.name = "Custom Road " + std::to_string(r.id);
        std::cout << (g.addRoad(r, err) ? "Added.\n" : ("Error: " + err + "\n"));
      } else if (op == 4) {
        int rId;
        std::cout << "Road ID to remove: ";
        std::cin >> rId;
        std::cout << (g.removeRoad(rId, err) ? "Removed.\n" : ("Error: " + err + "\n"));
      }
    } else if (choice == 7) {
      int V, E;
      std::cout << "Enter number of vertices V and edges E: ";
      std::cin >> V >> E;
      TrafficGraph custom(true);
      std::string err;
      for (int i = 0; i < V; ++i) {
        custom.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i),
                                "signal", 0, 0, 0, 0, "Custom", 60, "green", true}, err);
      }
      std::cout << "Enter " << E << " edges as: u v weight directed(1/0)\n";
      for (int i = 0; i < E; ++i) {
        int u, v, dFlag;
        double w;
        std::cin >> u >> v >> w >> dFlag;
        custom.addRoad({i + 1, "E" + std::to_string(i + 1), u, v, w, w, dFlag == 1,
                        "main", false, 1.0, 2}, err, true);
      }
      g = std::move(custom);
      std::cout << "Custom graph loaded (" << g.vertexCount() << " vertices, " << g.roadCount() << " roads).\n";
    } else if (choice == 8) {
      TrafficGraph negG(true);
      std::string err;
      for (int i = 0; i < 4; ++i) {
        negG.addIntersection({i, "Node " + std::to_string(i), "N" + std::to_string(i),
                              "signal", 0, 0, 0, 0, "Validation", 60, "green", true}, err);
      }
      negG.addRoad({1, "A->B", 0, 1, 5.0, 5.0, true, "main", false, 1.0, 2}, err, true);
      negG.addRoad({2, "A->C", 0, 2, 6.0, 6.0, true, "main", false, 1.0, 2}, err, true);
      negG.addRoad({3, "C->B (Negative Validation)", 2, 1, 2.0, -3.0, true, "oneway", false, 1.0, 2}, err, true);
      negG.addRoad({4, "B->D", 1, 3, 2.0, 2.0, true, "main", false, 1.0, 2}, err, true);
      std::cout << "\n--- Part A: Valid Negative Edge Weight (No Cycle) ---\n";
      printPathResult(negG.dijkstraAdjList(0, 3));
      printPathResult(negG.bellmanFord(0, 3));

      negG.addRoad({5, "B->C (Creates Negative Cycle)", 1, 2, 1.0, -2.0, true, "oneway", false, 1.0, 2}, err, true);
      std::cout << "\n--- Part B: Reachable Negative Cycle (B <-> C sum = -5) ---\n";
      printPathResult(negG.bellmanFord(0, 3));
    } else if (choice == 9) {
      auto rows = runBenchmarkSuite("data/benchmark_results.csv");
      std::cout << "\nBenchmark complete (" << rows.size() << " rows saved to data/benchmark_results.csv).\n";
      for (const auto& r : rows) {
        std::cout << std::left << std::setw(14) << r.datasetLabel
                  << " | " << std::setw(12) << r.algorithm
                  << " | " << std::setw(16) << r.representation
                  << " | avg=" << std::setw(8) << std::fixed << std::setprecision(2) << r.avgRuntimeUs << "us"
                  << " | med=" << std::setw(8) << r.medianRuntimeUs << "us"
                  << " | ops=" << r.avgOperations << "\n";
      }
    } else if (choice == 10) {
      printPseudocode();
    }
  }
}

int runWorkerLoop(TrafficGraph& g) {
  std::string line;
  while (std::getline(std::cin, line)) {
    if (line.empty()) continue;
    json_mini::Value resp = json_mini::Value::make_obj();
    try {
      json_mini::Value req = json_mini::parse(line);
      std::string cmd = req.get("cmd").as_str();

      if (cmd == "state") {
        resp.obj_val["ok"] = json_mini::Value::make_bool(true);
        resp.obj_val["data"] = graphStateToJson(g);
      } else if (cmd == "load_json") {
        std::string payload = json_mini::dump(req.get("network"));
        std::string err;
        bool ok = g.loadFromJsonString(payload, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) resp.obj_val["data"] = graphStateToJson(g);
        else resp.obj_val["error"] = json_mini::Value::make_str(err);
      } else if (cmd == "route") {
        int src = static_cast<int>(req.get("src").as_int(-1));
        int dst = static_cast<int>(req.get("dst").as_int(-1));
        std::string algo = req.get("algo").as_str("dijkstra");
        PathResult pr;
        if (algo == "matrix") pr = g.dijkstraAdjMatrix(src, dst);
        else if (algo == "bellman") pr = g.bellmanFord(src, dst);
        else pr = g.dijkstraAdjList(src, dst);
        resp.obj_val["ok"] = json_mini::Value::make_bool(true);
        resp.obj_val["result"] = pathResultToJson(pr);
      } else if (cmd == "compare") {
        int src = static_cast<int>(req.get("src").as_int(-1));
        int dst = static_cast<int>(req.get("dst").as_int(-1));
        json_mini::Value arr = json_mini::Value::make_arr();
        arr.arr_val.push_back(pathResultToJson(g.dijkstraAdjList(src, dst)));
        arr.arr_val.push_back(pathResultToJson(g.dijkstraAdjMatrix(src, dst)));
        arr.arr_val.push_back(pathResultToJson(g.bellmanFord(src, dst)));
        resp.obj_val["ok"] = json_mini::Value::make_bool(true);
        resp.obj_val["results"] = std::move(arr);
      } else if (cmd == "update_road") {
        int rId = static_cast<int>(req.get("roadId").as_int(-1));
        double w = req.get("travelTime").as_num(-1.0);
        std::string err;
        bool ok = g.updateRoadWeight(rId, w, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) resp.obj_val["data"] = graphStateToJson(g);
        else resp.obj_val["error"] = json_mini::Value::make_str(err);
      } else if (cmd == "close_road") {
        int rId = static_cast<int>(req.get("roadId").as_int(-1));
        std::string err;
        bool ok = g.closeRoad(rId, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) resp.obj_val["data"] = graphStateToJson(g);
        else resp.obj_val["error"] = json_mini::Value::make_str(err);
      } else if (cmd == "reopen_road") {
        int rId = static_cast<int>(req.get("roadId").as_int(-1));
        std::string err;
        bool ok = g.reopenRoad(rId, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) resp.obj_val["data"] = graphStateToJson(g);
        else resp.obj_val["error"] = json_mini::Value::make_str(err);
      } else if (cmd == "add_road") {
        const auto& ro = req.get("road");
        RoadEdge r;
        r.id = ro.has("id") ? static_cast<int>(ro.get("id").as_int(g.nextRoadId())) : g.nextRoadId();
        r.name = ro.get("name").as_str("New Kharghar Link");
        r.u = static_cast<int>(ro.get("u").as_int(-1));
        r.v = static_cast<int>(ro.get("v").as_int(-1));
        r.baseTime = ro.get("baseTime").as_num(3.0);
        r.travelTime = ro.get("travelTime").as_num(r.baseTime);
        r.directed = ro.get("directed").as_bool(false);
        r.roadType = ro.get("roadType").as_str("internal");
        r.isClosed = ro.get("isClosed").as_bool(false);
        r.distanceKm = ro.get("distanceKm").as_num(1.5);
        r.lanes = static_cast<int>(ro.get("lanes").as_int(2));
        std::string err;
        bool ok = g.addRoad(r, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) {
          resp.obj_val["addedRoadId"] = json_mini::Value::make_num(r.id);
          resp.obj_val["data"] = graphStateToJson(g);
        } else {
          resp.obj_val["error"] = json_mini::Value::make_str(err);
        }
      } else if (cmd == "remove_road") {
        int rId = static_cast<int>(req.get("roadId").as_int(-1));
        std::string err;
        bool ok = g.removeRoad(rId, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) resp.obj_val["data"] = graphStateToJson(g);
        else resp.obj_val["error"] = json_mini::Value::make_str(err);
      } else if (cmd == "add_intersection") {
        const auto& no = req.get("intersection");
        Intersection node;
        node.id = no.has("id") ? static_cast<int>(no.get("id").as_int(g.nextIntersectionId())) : g.nextIntersectionId();
        node.name = no.get("name").as_str();
        node.shortName = no.get("shortName").as_str(node.name);
        node.type = no.get("type").as_str("signal");
        node.x = no.get("x").as_num(500.0);
        node.y = no.get("y").as_num(300.0);
        node.lat = no.get("lat").as_num(19.045);
        node.lon = no.get("lon").as_num(73.065);
        node.zone = no.get("zone").as_str("Kharghar Custom");
        node.signalCycleSec = static_cast<int>(no.get("signalCycleSec").as_int(60));
        node.initialSignal = no.get("initialSignal").as_str("green");
        node.hasSignal = no.has("hasSignal") ? no.get("hasSignal").as_bool(true) : true;
        std::string err;
        bool ok = g.addIntersection(node, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) {
          resp.obj_val["addedIntersectionId"] = json_mini::Value::make_num(node.id);
          resp.obj_val["data"] = graphStateToJson(g);
        } else {
          resp.obj_val["error"] = json_mini::Value::make_str(err);
        }
      } else if (cmd == "remove_intersection") {
        int id = static_cast<int>(req.get("id").as_int(-1));
        std::string err;
        bool ok = g.removeIntersection(id, err);
        resp.obj_val["ok"] = json_mini::Value::make_bool(ok);
        if (ok) resp.obj_val["data"] = graphStateToJson(g);
        else resp.obj_val["error"] = json_mini::Value::make_str(err);
      } else if (cmd == "negative_demo") {
        std::string mode = req.get("mode").as_str("valid_negative");
        TrafficGraph negG(true);
        std::string err;
        for (int i = 0; i < 4; ++i) {
          negG.addIntersection({i, "Validation Node " + std::to_string(i), "V" + std::to_string(i),
                                "signal", 0, 0, 0, 0, "Algorithm Validation", 60, "green", true}, err);
        }
        negG.addRoad({1, "V0->V1", 0, 1, 5.0, 5.0, true, "main", false, 1.0, 2}, err, true);
        negG.addRoad({2, "V0->V2", 0, 2, 6.0, 6.0, true, "main", false, 1.0, 2}, err, true);
        negG.addRoad({3, "V2->V1 (w=-3)", 2, 1, 2.0, -3.0, true, "oneway", false, 1.0, 2}, err, true);
        negG.addRoad({4, "V1->V3", 1, 3, 2.0, 2.0, true, "main", false, 1.0, 2}, err, true);
        if (mode == "negative_cycle") {
          negG.addRoad({5, "V1->V2 (w=-2 cycle)", 1, 2, 1.0, -2.0, true, "oneway", false, 1.0, 2}, err, true);
        }
        json_mini::Value arr = json_mini::Value::make_arr();
        arr.arr_val.push_back(pathResultToJson(negG.dijkstraAdjList(0, 3)));
        arr.arr_val.push_back(pathResultToJson(negG.bellmanFord(0, 3)));
        resp.obj_val["ok"] = json_mini::Value::make_bool(true);
        resp.obj_val["mode"] = json_mini::Value::make_str(mode);
        resp.obj_val["results"] = std::move(arr);
      } else {
        resp.obj_val["ok"] = json_mini::Value::make_bool(false);
        resp.obj_val["error"] = json_mini::Value::make_str("Unknown worker command: " + cmd);
      }
    } catch (const std::exception& ex) {
      resp.obj_val["ok"] = json_mini::Value::make_bool(false);
      resp.obj_val["error"] = json_mini::Value::make_str(ex.what());
    }
    std::cout << json_mini::dump(resp) << std::endl;
  }
  return 0;
}

}  // namespace

int main(int argc, char** argv) {
  std::string networkPath = "data/kharghar_network.json";
  std::string mode = "help";
  int argSrc = -1;
  int argDst = -1;
  std::string algo = "dijkstra";
  int mutRoadId = -1;
  double mutWeight = 0.0;
  std::string csvPath = "data/benchmark_results.csv";

  for (int i = 1; i < argc; ++i) {
    std::string a = argv[i];
    if (a == "--network" && i + 1 < argc) {
      networkPath = argv[++i];
    } else if (a == "--inspect") {
      mode = "inspect";
    } else if (a == "--route" && i + 2 < argc) {
      mode = "route";
      argSrc = std::stoi(argv[++i]);
      argDst = std::stoi(argv[++i]);
    } else if (a == "--algo" && i + 1 < argc) {
      algo = argv[++i];
    } else if (a == "--compare" && i + 2 < argc) {
      mode = "compare";
      argSrc = std::stoi(argv[++i]);
      argDst = std::stoi(argv[++i]);
    } else if (a == "--update" && i + 2 < argc) {
      mode = "update";
      mutRoadId = std::stoi(argv[++i]);
      mutWeight = std::stod(argv[++i]);
    } else if (a == "--close" && i + 1 < argc) {
      mode = "close";
      mutRoadId = std::stoi(argv[++i]);
    } else if (a == "--reopen" && i + 1 < argc) {
      mode = "reopen";
      mutRoadId = std::stoi(argv[++i]);
    } else if (a == "--pseudocode") {
      mode = "pseudocode";
    } else if (a == "--benchmark") {
      mode = "benchmark";
    } else if (a == "--csv" && i + 1 < argc) {
      csvPath = argv[++i];
    } else if (a == "--interactive") {
      mode = "interactive";
    } else if (a == "--worker") {
      mode = "worker";
    }
  }

  TrafficGraph g(true);
  std::string err;
  if (mode != "benchmark" && mode != "pseudocode") {
    if (!g.loadFromJsonFile(networkPath, err)) {
      std::cerr << "Error loading network: " << err << "\n";
      return 1;
    }
  }

  if (mode == "worker") return runWorkerLoop(g);
  if (mode == "inspect") {
    printInspect(g);
    return 0;
  }
  if (mode == "pseudocode") {
    printPseudocode();
    return 0;
  }
  if (mode == "route") {
    if (algo == "matrix") printPathResult(g.dijkstraAdjMatrix(argSrc, argDst));
    else if (algo == "bellman") printPathResult(g.bellmanFord(argSrc, argDst));
    else printPathResult(g.dijkstraAdjList(argSrc, argDst));
    return 0;
  }
  if (mode == "compare") {
    printPathResult(g.dijkstraAdjList(argSrc, argDst));
    printPathResult(g.dijkstraAdjMatrix(argSrc, argDst));
    printPathResult(g.bellmanFord(argSrc, argDst));
    return 0;
  }
  if (mode == "update") {
    if (!g.updateRoadWeight(mutRoadId, mutWeight, err)) {
      std::cerr << "Update failed: " << err << "\n";
      return 1;
    }
    std::cout << "Updated road " << mutRoadId << " to " << formatDurationMinutes(mutWeight) << "\n";
    return 0;
  }
  if (mode == "close") {
    if (!g.closeRoad(mutRoadId, err)) {
      std::cerr << "Close failed: " << err << "\n";
      return 1;
    }
    std::cout << "Closed road " << mutRoadId << "\n";
    return 0;
  }
  if (mode == "reopen") {
    if (!g.reopenRoad(mutRoadId, err)) {
      std::cerr << "Reopen failed: " << err << "\n";
      return 1;
    }
    std::cout << "Reopened road " << mutRoadId << "\n";
    return 0;
  }
  if (mode == "benchmark") {
    auto rows = runBenchmarkSuite(csvPath);
    std::cout << "Ran " << rows.size() << " reproducible benchmark configurations -> " << csvPath << "\n";
    for (const auto& r : rows) {
      std::cout << std::left << std::setw(14) << r.datasetLabel
                << " | " << std::setw(12) << r.algorithm
                << " | " << std::setw(16) << r.representation
                << " | avg=" << std::setw(9) << std::fixed << std::setprecision(2) << r.avgRuntimeUs << "us"
                << " | med=" << std::setw(9) << r.medianRuntimeUs << "us"
                << " | ops=" << std::setw(8) << r.avgOperations
                << " | mem=" << r.graphMemoryBytes << "B"
                << " | " << (r.correctnessOk ? "PASS" : "FAIL") << "\n";
    }
    return 0;
  }
  if (mode == "interactive") {
    runInteractiveMenu(g);
    return 0;
  }

  std::cout << "Usage: traffic_cli [--network path] [--inspect | --route s d [--algo dijkstra|matrix|bellman] | "
               "--compare s d | --update id w | --close id | --reopen id | --benchmark [--csv path] | "
               "--pseudocode | --interactive | --worker]\n";
  return 0;
}

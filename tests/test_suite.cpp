#include "json_mini.hpp"
#include "traffic_engine.hpp"

#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace traffic;

namespace {

struct TestCaseRecord {
  int id = 0;
  std::string name;
  std::string category;
  std::string inputSummary;
  std::string expectedOutput;
  std::string actualOutput;
  bool passed = false;
};

bool approx(double a, double b) { return std::fabs(a - b) < 1e-6; }

std::string pathToStr(const std::vector<int>& ids) {
  std::ostringstream ss;
  ss << "[";
  for (size_t i = 0; i < ids.size(); ++i) {
    if (i > 0) ss << "->";
    ss << ids[i];
  }
  ss << "]";
  return ss.str();
}

}  // namespace

int main() {
  std::vector<TestCaseRecord> records;
  std::string err;

  auto addTest = [&](int id, const std::string& name, const std::string& cat,
                     const std::string& input, const std::string& expected,
                     const std::string& actual, bool pass) {
    records.push_back({id, name, cat, input, expected, actual, pass});
  };

  // 1. Empty graph
  {
    TrafficGraph g;
    auto d = g.dijkstraAdjList(0, 1);
    auto b = g.bellmanFord(0, 1);
    bool pass = !d.success && !b.success && !d.reachable && !b.reachable;
    addTest(1, "Empty graph input", "Boundary", "V=0, E=0, query(0->1)",
            "Both algorithms fail gracefully with error",
            "Dijkstra err='" + d.error + "', BF err='" + b.error + "'", pass);
  }

  // 2. Single vertex (reachable to self, invalid other)
  {
    TrafficGraph g;
    g.addIntersection({0, "Single", "S", "signal", 0, 0, 0, 0, "Test", 60, "green", true}, err);
    auto dSelf = g.dijkstraAdjList(0, 0);
    auto bSelf = g.bellmanFord(0, 0);
    bool pass = dSelf.success && dSelf.reachable && approx(dSelf.totalMinutes, 0.0) &&
                bSelf.success && bSelf.reachable && approx(bSelf.totalMinutes, 0.0);
    addTest(2, "Single vertex graph", "Boundary", "V=1 (id=0), E=0, query(0->0)",
            "Reachable cost=0.0, path=[0]",
            "Dijkstra cost=" + std::to_string(dSelf.totalMinutes) + " path=" + pathToStr(dSelf.pathIds), pass);
  }

  // 3. Source equals destination on Kharghar network
  {
    TrafficGraph g;
    g.loadFromJsonFile("data/kharghar_network.json", err);
    auto d = g.dijkstraAdjList(6, 6);
    auto m = g.dijkstraAdjMatrix(6, 6);
    auto b = g.bellmanFord(6, 6);
    bool pass = d.reachable && m.reachable && b.reachable &&
                approx(d.totalMinutes, 0.0) && d.pathIds == std::vector<int>{6};
    addTest(3, "Source equals destination", "Identity", "Kharghar query(6->6)",
            "Cost=0.0 min, path=[6]",
            "Cost=" + std::to_string(d.totalMinutes) + " min, path=" + pathToStr(d.pathIds), pass);
  }

  // 4. Disconnected graph
  {
    TrafficGraph g;
    for (int i = 0; i < 4; ++i)
      g.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "R1", 0, 1, 3.0, 3.0, false, "main", false, 1, 2}, err);
    g.addRoad({2, "R2", 2, 3, 4.0, 4.0, false, "main", false, 1, 2}, err);
    auto d = g.dijkstraAdjList(0, 3);
    auto b = g.bellmanFord(0, 3);
    bool pass = d.success && !d.reachable && b.success && !b.reachable;
    addTest(4, "Disconnected components", "Connectivity", "Edges (0-1), (2-3), query(0->3)",
            "Unreachable in both Dijkstra & Bellman-Ford",
            "Dijkstra reachable=" + std::string(d.reachable ? "true" : "false") +
                ", BF reachable=" + std::string(b.reachable ? "true" : "false"), pass);
  }

  // 5. Unreachable destination via one-way constraint
  {
    TrafficGraph g;
    for (int i = 0; i < 3; ++i)
      g.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "OneWay 0->1", 0, 1, 2.0, 2.0, true, "oneway", false, 1, 2}, err);
    g.addRoad({2, "OneWay 2->1", 2, 1, 2.0, 2.0, true, "oneway", false, 1, 2}, err);
    auto d = g.dijkstraAdjList(0, 2);
    auto b = g.bellmanFord(0, 2);
    bool pass = d.success && !d.reachable && b.success && !b.reachable;
    addTest(5, "Unreachable destination (one-way)", "Directed", "0->1, 2->1, query(0->2)",
            "Unreachable because 2->1 cannot be traversed in reverse",
            "Dijkstra=" + d.formattedDuration + ", BF=" + b.formattedDuration, pass);
  }

  // 6. Equal-cost paths
  {
    TrafficGraph g;
    for (int i = 0; i < 4; ++i)
      g.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "Top1", 0, 1, 5.0, 5.0, true, "main", false, 1, 2}, err);
    g.addRoad({2, "Top2", 1, 3, 5.0, 5.0, true, "main", false, 1, 2}, err);
    g.addRoad({3, "Bot1", 0, 2, 4.0, 4.0, true, "main", false, 1, 2}, err);
    g.addRoad({4, "Bot2", 2, 3, 6.0, 6.0, true, "main", false, 1, 2}, err);
    auto d = g.dijkstraAdjList(0, 3);
    auto m = g.dijkstraAdjMatrix(0, 3);
    auto b = g.bellmanFord(0, 3);
    bool pass = d.reachable && approx(d.totalMinutes, 10.0) &&
                approx(m.totalMinutes, 10.0) && approx(b.totalMinutes, 10.0);
    addTest(6, "Equal-cost alternative paths", "Correctness", "0->1->3 (10m) vs 0->2->3 (10m)",
            "All algorithms return minimum cost 10.0 min",
            "List=" + std::to_string(d.totalMinutes) + ", Matrix=" + std::to_string(m.totalMinutes) +
                ", BF=" + std::to_string(b.totalMinutes) + " path=" + pathToStr(d.pathIds), pass);
  }

  // 7. Duplicate / parallel edges
  {
    TrafficGraph g;
    g.addIntersection({0, "A", "A", "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addIntersection({1, "B", "B", "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "Slow Main", 0, 1, 12.0, 12.0, false, "main", false, 2, 4}, err);
    g.addRoad({2, "Fast Flyover", 0, 1, 4.5, 4.5, true, "flyover", false, 2, 2}, err);
    auto d = g.dijkstraAdjList(0, 1);
    auto m = g.dijkstraAdjMatrix(0, 1);
    auto b = g.bellmanFord(0, 1);
    bool pass = approx(d.totalMinutes, 4.5) && approx(m.totalMinutes, 4.5) &&
                approx(b.totalMinutes, 4.5) && d.segments.size() == 1 && d.segments[0].roadId == 2;
    addTest(7, "Duplicate/parallel edges", "Edge Cases", "Two edges 0->1: 12.0m and 4.5m",
            "Selects faster parallel edge (id=2, 4.5 min)",
            "Selected roadId=" + std::to_string(d.segments.empty() ? -1 : d.segments[0].roadId) +
                ", cost=" + std::to_string(d.totalMinutes), pass);
  }

  // 8. Zero-weight edges
  {
    TrafficGraph g;
    for (int i = 0; i < 3; ++i)
      g.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "Free Link 1", 0, 1, 0.0, 0.0, true, "internal", false, 0.1, 2}, err);
    g.addRoad({2, "Free Link 2", 1, 2, 0.0, 0.0, true, "internal", false, 0.1, 2}, err);
    auto d = g.dijkstraAdjList(0, 2);
    auto b = g.bellmanFord(0, 2);
    bool pass = d.reachable && b.reachable && approx(d.totalMinutes, 0.0) && approx(b.totalMinutes, 0.0);
    addTest(8, "Zero-weight edges", "Boundary", "0->1 (0m), 1->2 (0m), query(0->2)",
            "Reachable with 0.0 min cost",
            "Dijkstra=" + std::to_string(d.totalMinutes) + ", BF=" + std::to_string(b.totalMinutes), pass);
  }

  // 9. One-way roads (forward vs reverse)
  {
    TrafficGraph g;
    g.loadFromJsonFile("data/kharghar_network.json", err);
    // In Kharghar network, road 6 is Nerul (3) -> CBD Belapur (5) one-way (5.0m), road 9 is CBD Belapur (5) -> Hiranandani (8) one-way
    auto fwd = g.dijkstraAdjList(3, 5);
    // Close two-way alternatives around Nerul-CBD to verify one-way road 6 works forward, and test isolated one-way
    TrafficGraph ow;
    ow.addIntersection({0, "X", "X", "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    ow.addIntersection({1, "Y", "Y", "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    ow.addRoad({1, "OneWay X->Y", 0, 1, 3.5, 3.5, true, "oneway", false, 1, 2}, err);
    auto rFwd = ow.dijkstraAdjList(0, 1);
    auto rRev = ow.dijkstraAdjList(1, 0);
    bool pass = fwd.reachable && rFwd.reachable && approx(rFwd.totalMinutes, 3.5) && !rRev.reachable;
    addTest(9, "One-way road enforcement", "Directed", "One-way X->Y (3.5m): test 0->1 and 1->0",
            "0->1 reachable (3.5m); 1->0 unreachable",
            "0->1 cost=" + std::to_string(rFwd.totalMinutes) + ", 1->0 reachable=" +
                (rRev.reachable ? "true" : "false"), pass);
  }

  // 10. Closed roads + 11. Road reopening
  {
    TrafficGraph g;
    for (int i = 0; i < 3; ++i)
      g.addIntersection({i, "N" + std::to_string(i), "N" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "Direct", 0, 2, 2.0, 2.0, false, "main", false, 1, 2}, err);
    g.addRoad({2, "Detour1", 0, 1, 4.0, 4.0, false, "main", false, 2, 2}, err);
    g.addRoad({3, "Detour2", 1, 2, 4.0, 4.0, false, "main", false, 2, 2}, err);
    auto before = g.dijkstraAdjList(0, 2);
    g.closeRoad(1, err);
    auto duringClose = g.dijkstraAdjList(0, 2);
    bool roadStillExists = (g.findRoad(1) != nullptr && g.findRoad(1)->isClosed);
    g.reopenRoad(1, err);
    auto afterReopen = g.dijkstraAdjList(0, 2);

    bool passClose = approx(before.totalMinutes, 2.0) && approx(duringClose.totalMinutes, 8.0) &&
                     duringClose.pathIds == std::vector<int>{0, 1, 2} && roadStillExists;
    addTest(10, "Road closure rerouting & identity preservation", "Traffic Control",
            "Close road 1 (0-2, 2m); detour 0-1-2 costs 8m",
            "Reroutes to [0->1->2] (8.0m) while preserving road record",
            "Path=" + pathToStr(duringClose.pathIds) + " cost=" + std::to_string(duringClose.totalMinutes) +
                " preserved=" + (roadStillExists ? "yes" : "no"), passClose);

    bool passReopen = afterReopen.reachable && approx(afterReopen.totalMinutes, 2.0) &&
                      afterReopen.pathIds == std::vector<int>{0, 2};
    addTest(11, "Road reopening restores optimal route", "Traffic Control",
            "Reopen road 1 (0-2, 2m) and recalculate 0->2",
            "Restores direct route [0->2] (2.0m)",
            "Path=" + pathToStr(afterReopen.pathIds) + " cost=" + std::to_string(afterReopen.totalMinutes), passReopen);
  }

  // 12. Invalid vertex IDs
  {
    TrafficGraph g;
    g.loadFromJsonFile("data/kharghar_network.json", err);
    auto dNeg = g.dijkstraAdjList(-5, 6);
    auto dOob = g.dijkstraAdjList(0, 999);
    auto bOob = g.bellmanFord(0, 999);
    bool pass = !dNeg.success && !dOob.success && !bOob.success;
    addTest(12, "Invalid vertex IDs", "Validation", "Query (-5->6) and (0->999) on V=19 graph",
            "Cleanly rejected with validation error",
            "Err='" + dOob.error + "'", pass);
  }

  // 13. Negative edge weights (Dijkstra rejects, Bellman-Ford solves)
  {
    TrafficGraph g;
    for (int i = 0; i < 4; ++i)
      g.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "E1", 0, 1, 5.0, 5.0, true, "main", false, 1, 2}, err, true);
    g.addRoad({2, "E2", 0, 2, 6.0, 6.0, true, "main", false, 1, 2}, err, true);
    g.addRoad({3, "E3", 2, 1, 2.0, -3.0, true, "oneway", false, 1, 2}, err, true);
    g.addRoad({4, "E4", 1, 3, 2.0, 2.0, true, "main", false, 1, 2}, err, true);
    auto d = g.dijkstraAdjList(0, 3);
    auto b = g.bellmanFord(0, 3);
    bool pass = !d.success && d.negativeWeightDetected && b.success && b.reachable &&
                !b.negativeCycleDetected && approx(b.totalMinutes, 5.0) &&
                b.pathIds == std::vector<int>{0, 2, 1, 3};
    addTest(13, "Negative edge weight handling", "Algorithm Rules",
            "0->1(5), 0->2(6), 2->1(-3), 1->3(2); query(0->3)",
            "Dijkstra rejects negative weight; BF returns [0->2->1->3] cost=5.0",
            "Dijkstra rejected=" + std::string(d.negativeWeightDetected ? "true" : "false") +
                ", BF path=" + pathToStr(b.pathIds) + " cost=" + std::to_string(b.totalMinutes), pass);
  }

  // 14. Reachable negative cycle detection
  {
    TrafficGraph g;
    for (int i = 0; i < 4; ++i)
      g.addIntersection({i, "V" + std::to_string(i), "V" + std::to_string(i), "signal", 0, 0, 0, 0, "T", 60, "green", true}, err);
    g.addRoad({1, "E1", 0, 1, 4.0, 4.0, true, "main", false, 1, 2}, err, true);
    g.addRoad({2, "E2", 1, 2, 1.0, -3.0, true, "oneway", false, 1, 2}, err, true);
    g.addRoad({3, "E3", 2, 1, 1.0, -2.0, true, "oneway", false, 1, 2}, err, true);
    g.addRoad({4, "E4", 2, 3, 3.0, 3.0, true, "main", false, 1, 2}, err, true);
    auto b = g.bellmanFord(0, 3);
    bool pass = !b.success && !b.reachable && b.negativeCycleDetected && b.dstAffectedByNegativeCycle;
    addTest(14, "Reachable negative cycle detection", "Algorithm Rules",
            "0->1(4), cycle 1->2(-3)->1(-2), 2->3(3); query(0->3)",
            "Bellman-Ford detects negative cycle and refuses finite path",
            "negCycle=" + std::string(b.negativeCycleDetected ? "true" : "false") +
                ", reachable=" + (b.reachable ? "true" : "false") + ", status='" + b.formattedDuration + "'", pass);
  }

  // 15. Boundary graph size (V=1000 linear chain)
  {
    TrafficGraph g(false);  // disable O(V^2) matrix for large V=1000 chain
    for (int i = 0; i < 1000; ++i) {
      g.addIntersection({i, "N" + std::to_string(i), "N" + std::to_string(i), "signal", 0, 0, 0, 0, "B", 60, "green", true}, err);
    }
    for (int i = 0; i < 999; ++i) {
      g.addRoad({i + 1, "C" + std::to_string(i), i, i + 1, 1.5, 1.5, true, "main", false, 1, 2}, err);
    }
    auto d = g.dijkstraAdjList(0, 999);
    auto b = g.bellmanFord(0, 999);
    bool pass = d.reachable && b.reachable && approx(d.totalMinutes, 1498.5) && approx(b.totalMinutes, 1498.5);
    addTest(15, "Boundary large chain (V=1000, E=999)", "Scalability",
            "Directed chain 0->1->...->999 (1.5m/edge)",
            "Both return cost=1498.5 min (999 hops)",
            "Dijkstra=" + std::to_string(d.totalMinutes) + "m (" + std::to_string(d.executionTimeUs) +
                "us), BF=" + std::to_string(b.totalMinutes) + "m (" + std::to_string(b.executionTimeUs) + "us)", pass);
  }

  // 16. Traffic-weight updates shift optimal route
  {
    TrafficGraph g;
    g.loadFromJsonFile("data/kharghar_network.json", err);
    auto initial = g.dijkstraAdjList(6, 10);  // Kharghar Station -> Utsav Chowk (road 15 underpass = 4.5m)
    double origCost = initial.totalMinutes;
    g.updateRoadWeight(15, 25.0, err);  // severe congestion on underpass
    auto congested = g.dijkstraAdjList(6, 10);
    g.updateRoadWeight(15, 4.5, err);
    auto restored = g.dijkstraAdjList(6, 10);
    bool pass = approx(origCost, 4.5) && congested.reachable && congested.totalMinutes > 4.5 &&
                congested.totalMinutes < 25.0 && approx(restored.totalMinutes, 4.5);
    addTest(16, "Traffic weight update rerouting", "Dynamic Traffic",
            "Kharghar Stn(6)->Utsav Chowk(10): spike road 15 from 4.5m to 25m",
            "Reroutes around road 15 (<25m) then restores to 4.5m",
            "Initial=" + std::to_string(origCost) + "m, Congested=" + std::to_string(congested.totalMinutes) +
                "m via " + pathToStr(congested.pathIds) + ", Restored=" + std::to_string(restored.totalMinutes) + "m", pass);
  }

  // 17. Vertex & Edge insertion/deletion synchronization
  {
    TrafficGraph g;
    g.loadFromJsonFile("data/kharghar_network.json", err);
    int vBefore = g.vertexCount();
    int eBefore = g.roadCount();
    int newVId = g.nextIntersectionId();
    g.addIntersection({newVId, "Kharghar Golf Course", "Golf Course", "junction", 600, 150, 19.06, 73.07, "Test", 45, "green", true}, err);
    int newRId = g.nextRoadId();
    g.addRoad({newRId, "Golf Link", 12, newVId, 2.0, 2.0, false, "internal", false, 1, 2}, err);
    auto reachNew = g.dijkstraAdjList(11, newVId);
    g.removeRoad(newRId, err);
    g.removeIntersection(newVId, err);
    bool pass = reachNew.reachable && g.vertexCount() == vBefore && g.roadCount() == eBefore;
    addTest(17, "Vertex & Edge insertion/deletion sync", "Graph Mutation",
            "Insert vertex & road -> route -> delete road & vertex",
            "New vertex reachable, then graph restored to V=" + std::to_string(vBefore) + ", E=" + std::to_string(eBefore),
            "Reachable=" + std::string(reachNew.reachable ? "true" : "false") +
                ", Final V=" + std::to_string(g.vertexCount()) + ", E=" + std::to_string(g.roadCount()), pass);
  }

  // 18. Kharghar end-to-end consistency (Dijkstra List == Matrix == Bellman-Ford)
  {
    TrafficGraph g;
    g.loadFromJsonFile("data/kharghar_network.json", err);
    auto dl = g.dijkstraAdjList(0, 18);
    auto dm = g.dijkstraAdjMatrix(0, 18);
    auto bf = g.bellmanFord(0, 18);
    bool pass = dl.reachable && dm.reachable && bf.reachable &&
                approx(dl.totalMinutes, dm.totalMinutes) && approx(dl.totalMinutes, bf.totalMinutes);
    addTest(18, "Kharghar network cross-algorithm parity", "End-to-End Parity",
            "Ghansoli (0) -> Panvel (18) across all 3 implementations",
            "Exact cost parity across Dijkstra List, Matrix, and Bellman-Ford",
            "List=" + dl.formattedDuration + ", Matrix=" + dm.formattedDuration +
                ", BF=" + bf.formattedDuration, pass);
  }

  int passedCount = 0;
  for (const auto& r : records) {
    if (r.passed) ++passedCount;
    std::cout << "[" << (r.passed ? "PASS" : "FAIL") << "] #" << std::setw(2) << r.id
              << " " << r.name << "\n"
              << "       Input   : " << r.inputSummary << "\n"
              << "       Expected: " << r.expectedOutput << "\n"
              << "       Actual  : " << r.actualOutput << "\n";
  }
  std::cout << "\nSummary: " << passedCount << " / " << records.size() << " tests passed.\n";

  // Write JSON & CSV test artifacts
  json_mini::Value root = json_mini::Value::make_obj();
  root.obj_val["total"] = json_mini::Value::make_num(static_cast<double>(records.size()));
  root.obj_val["passed"] = json_mini::Value::make_num(passedCount);
  root.obj_val["failed"] = json_mini::Value::make_num(static_cast<double>(records.size()) - passedCount);
  json_mini::Value arr = json_mini::Value::make_arr();
  for (const auto& r : records) {
    json_mini::Value o = json_mini::Value::make_obj();
    o.obj_val["id"] = json_mini::Value::make_num(r.id);
    o.obj_val["name"] = json_mini::Value::make_str(r.name);
    o.obj_val["category"] = json_mini::Value::make_str(r.category);
    o.obj_val["input"] = json_mini::Value::make_str(r.inputSummary);
    o.obj_val["expected"] = json_mini::Value::make_str(r.expectedOutput);
    o.obj_val["actual"] = json_mini::Value::make_str(r.actualOutput);
    o.obj_val["status"] = json_mini::Value::make_str(r.passed ? "PASS" : "FAIL");
    arr.arr_val.push_back(std::move(o));
  }
  root.obj_val["tests"] = std::move(arr);

  std::ofstream jf("data/test_results.json");
  if (jf) jf << json_mini::dump(root) << "\n";

  std::ofstream cf("data/test_results.csv");
  if (cf) {
    cf << "id,name,category,input,expected,actual,status\n";
    for (const auto& r : records) {
      auto esc = [](std::string s) {
        std::string out = "\"";
        for (char c : s) {
          if (c == '"') out += "\"\"";
          else out += c;
        }
        out += "\"";
        return out;
      };
      cf << r.id << "," << esc(r.name) << "," << esc(r.category) << ","
         << esc(r.inputSummary) << "," << esc(r.expectedOutput) << ","
         << esc(r.actualOutput) << "," << (r.passed ? "PASS" : "FAIL") << "\n";
    }
  }

  return (passedCount == static_cast<int>(records.size())) ? 0 : 1;
}

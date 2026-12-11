#include "traffic_engine.hpp"
#include "json_mini.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <limits>
#include <queue>
#include <random>
#include <set>
#include <sstream>
#include <utility>

namespace traffic {

namespace {
constexpr double kInf = std::numeric_limits<double>::infinity();
constexpr double kEps = 1e-9;

struct HeapNode {
  double dist;
  int idx;
  bool operator>(const HeapNode& other) const {
    if (dist != other.dist) return dist > other.dist;
    return idx > other.idx;
  }
};
}  // namespace

std::string formatDurationMinutes(double minutes) {
  if (!std::isfinite(minutes) || minutes < 0.0) {
    return "N/A";
  }
  long long totalSec = std::llround(minutes * 60.0);
  long long hrs = totalSec / 3600;
  long long rem = totalSec % 3600;
  long long mins = rem / 60;
  long long secs = rem % 60;

  std::ostringstream out;
  out << hrs << " hr " << std::setw(2) << std::setfill('0') << mins << " min";
  if (secs > 0) {
    out << " " << std::setw(2) << std::setfill('0') << secs << " sec";
  }
  return out.str();
}

std::string classifyCongestion(double baseTime, double travelTime, bool isClosed) {
  if (isClosed) return "closed";
  if (travelTime < 0.0) return "free";
  double denom = baseTime > 0.1 ? baseTime : 1.0;
  double ratio = travelTime / denom;
  if (ratio <= 1.25) return "free";
  if (ratio <= 1.60) return "moderate";
  if (ratio <= 2.10) return "heavy";
  return "severe";
}

TrafficGraph::TrafficGraph(bool enableMatrix) : enableMatrix_(enableMatrix) {}

void TrafficGraph::clear() {
  intersections_.clear();
  roads_.clear();
  idToIdx_.clear();
  roadIdToPos_.clear();
  adjList_.clear();
  adjMatrix_.clear();
  directedEdges_.clear();
}

void TrafficGraph::setMatrixEnabled(bool enabled) {
  if (enableMatrix_ != enabled) {
    enableMatrix_ = enabled;
    if (!batchMode_) rebuildRepresentations();
  }
}

void TrafficGraph::setBatchMode(bool enabled) {
  batchMode_ = enabled;
  if (!batchMode_) {
    rebuildRepresentations();
  }
}

void TrafficGraph::finalizeBatch() {
  batchMode_ = false;
  rebuildRepresentations();
}

bool TrafficGraph::hasIntersection(int id) const {
  return idToIdx_.find(id) != idToIdx_.end();
}

const Intersection* TrafficGraph::findIntersection(int id) const {
  auto it = idToIdx_.find(id);
  if (it == idToIdx_.end()) return nullptr;
  return &intersections_[it->second];
}

const RoadEdge* TrafficGraph::findRoad(int roadId) const {
  auto it = roadIdToPos_.find(roadId);
  if (it == roadIdToPos_.end()) return nullptr;
  return &roads_[it->second];
}

int TrafficGraph::nextIntersectionId() const {
  int maxId = -1;
  for (const auto& node : intersections_) {
    if (node.id > maxId) maxId = node.id;
  }
  return maxId + 1;
}

int TrafficGraph::nextRoadId() const {
  int maxId = 0;
  for (const auto& road : roads_) {
    if (road.id > maxId) maxId = road.id;
  }
  return maxId + 1;
}

void TrafficGraph::rebuildRepresentations() {
  const int n = static_cast<int>(intersections_.size());
  idToIdx_.clear();
  for (int i = 0; i < n; ++i) {
    idToIdx_[intersections_[i].id] = i;
  }
  roadIdToPos_.clear();
  for (size_t i = 0; i < roads_.size(); ++i) {
    roadIdToPos_[roads_[i].id] = i;
  }

  adjList_.assign(n, {});
  directedEdges_.clear();
  if (enableMatrix_) {
    adjMatrix_.assign(n, std::vector<MatrixCell>(n));
  } else {
    adjMatrix_.clear();
  }

  for (const auto& r : roads_) {
    if (r.isClosed) continue;
    auto itU = idToIdx_.find(r.u);
    auto itV = idToIdx_.find(r.v);
    if (itU == idToIdx_.end() || itV == idToIdx_.end()) continue;
    int uIdx = itU->second;
    int vIdx = itV->second;

    adjList_[uIdx].push_back({vIdx, r.id, r.travelTime, r.directed});
    directedEdges_.push_back({uIdx, vIdx, r.id, r.travelTime});
    if (enableMatrix_) {
      auto& cell = adjMatrix_[uIdx][vIdx];
      if (!cell.hasEdge || r.travelTime < cell.weight) {
        cell.hasEdge = true;
        cell.weight = r.travelTime;
        cell.roadId = r.id;
      }
    }

    if (!r.directed && uIdx != vIdx) {
      adjList_[vIdx].push_back({uIdx, r.id, r.travelTime, false});
      directedEdges_.push_back({vIdx, uIdx, r.id, r.travelTime});
      if (enableMatrix_) {
        auto& cellRev = adjMatrix_[vIdx][uIdx];
        if (!cellRev.hasEdge || r.travelTime < cellRev.weight) {
          cellRev.hasEdge = true;
          cellRev.weight = r.travelTime;
          cellRev.roadId = r.id;
        }
      }
    }
  }
}

bool TrafficGraph::addIntersection(const Intersection& node, std::string& errOut) {
  if (node.id < 0) {
    errOut = "Intersection ID must be non-negative.";
    return false;
  }
  if (hasIntersection(node.id)) {
    errOut = "Intersection ID already exists.";
    return false;
  }
  if (node.name.empty()) {
    errOut = "Intersection name cannot be empty.";
    return false;
  }
  intersections_.push_back(node);
  idToIdx_[node.id] = static_cast<int>(intersections_.size()) - 1;
  if (!batchMode_) rebuildRepresentations();
  return true;
}

bool TrafficGraph::removeIntersection(int id, std::string& errOut) {
  if (!hasIntersection(id)) {
    errOut = "Intersection ID not found.";
    return false;
  }
  intersections_.erase(
      std::remove_if(intersections_.begin(), intersections_.end(),
                     [id](const Intersection& n) { return n.id == id; }),
      intersections_.end());
  roads_.erase(
      std::remove_if(roads_.begin(), roads_.end(),
                     [id](const RoadEdge& r) { return r.u == id || r.v == id; }),
      roads_.end());
  rebuildRepresentations();
  return true;
}

bool TrafficGraph::addRoad(const RoadEdge& road, std::string& errOut, bool allowNegative) {
  if (road.id <= 0) {
    errOut = "Road ID must be positive.";
    return false;
  }
  if (roadIdToPos_.find(road.id) != roadIdToPos_.end()) {
    errOut = "Road ID already exists.";
    return false;
  }
  if (!hasIntersection(road.u) || !hasIntersection(road.v)) {
    errOut = "Source or destination intersection does not exist.";
    return false;
  }
  if (!std::isfinite(road.travelTime) || (!allowNegative && road.travelTime < 0.0)) {
    errOut = "Travel time must be finite and non-negative.";
    return false;
  }
  if (!std::isfinite(road.baseTime) || (!allowNegative && road.baseTime < 0.0)) {
    errOut = "Base travel time must be finite and non-negative.";
    return false;
  }
  roads_.push_back(road);
  roadIdToPos_[road.id] = roads_.size() - 1;
  if (!batchMode_) rebuildRepresentations();
  return true;
}

bool TrafficGraph::removeRoad(int roadId, std::string& errOut) {
  if (roadIdToPos_.find(roadId) == roadIdToPos_.end()) {
    errOut = "Road ID not found.";
    return false;
  }
  roads_.erase(
      std::remove_if(roads_.begin(), roads_.end(),
                     [roadId](const RoadEdge& r) { return r.id == roadId; }),
      roads_.end());
  rebuildRepresentations();
  return true;
}

bool TrafficGraph::updateRoadWeight(int roadId, double newTravelTime, std::string& errOut, bool allowNegative) {
  auto it = roadIdToPos_.find(roadId);
  if (it == roadIdToPos_.end()) {
    errOut = "Road ID not found.";
    return false;
  }
  if (!std::isfinite(newTravelTime) || (!allowNegative && newTravelTime < 0.0)) {
    errOut = "Travel time must be finite and non-negative.";
    return false;
  }
  roads_[it->second].travelTime = newTravelTime;
  rebuildRepresentations();
  return true;
}

bool TrafficGraph::closeRoad(int roadId, std::string& errOut) {
  auto it = roadIdToPos_.find(roadId);
  if (it == roadIdToPos_.end()) {
    errOut = "Road ID not found.";
    return false;
  }
  roads_[it->second].isClosed = true;
  rebuildRepresentations();
  return true;
}

bool TrafficGraph::reopenRoad(int roadId, std::string& errOut) {
  auto it = roadIdToPos_.find(roadId);
  if (it == roadIdToPos_.end()) {
    errOut = "Road ID not found.";
    return false;
  }
  roads_[it->second].isClosed = false;
  rebuildRepresentations();
  return true;
}

bool TrafficGraph::loadFromJsonFile(const std::string& path, std::string& errOut) {
  std::ifstream in(path);
  if (!in) {
    errOut = "Failed to open network JSON file: " + path;
    return false;
  }
  std::ostringstream ss;
  ss << in.rdbuf();
  return loadFromJsonString(ss.str(), errOut);
}

bool TrafficGraph::loadFromJsonString(const std::string& jsonStr, std::string& errOut) {
  try {
    json_mini::Value root = json_mini::parse(jsonStr);
    if (!root.is_obj()) {
      errOut = "Root JSON must be an object.";
      return false;
    }

    TrafficGraph temp(enableMatrix_);
    temp.setBatchMode(true);
    const auto& nodes = root.get("intersections");
    if (!nodes.is_arr()) {
      errOut = "Missing 'intersections' array.";
      return false;
    }
    for (const auto& item : nodes.arr_val) {
      Intersection node;
      node.id = static_cast<int>(item.get("id").as_int(-1));
      node.name = item.get("name").as_str();
      node.shortName = item.get("shortName").as_str(node.name);
      node.type = item.get("type").as_str("signal");
      node.x = item.get("x").as_num(0.0);
      node.y = item.get("y").as_num(0.0);
      node.lat = item.get("lat").as_num(0.0);
      node.lon = item.get("lon").as_num(0.0);
      node.zone = item.get("zone").as_str();
      node.signalCycleSec = static_cast<int>(item.get("signalCycleSec").as_int(60));
      node.initialSignal = item.get("initialSignal").as_str("green");
      node.hasSignal = item.has("hasSignal") ? item.get("hasSignal").as_bool(true) : true;
      if (!temp.addIntersection(node, errOut)) return false;
    }

    const auto& edges = root.get("roads");
    if (!edges.is_arr()) {
      errOut = "Missing 'roads' array.";
      return false;
    }
    for (const auto& item : edges.arr_val) {
      RoadEdge r;
      r.id = static_cast<int>(item.get("id").as_int(-1));
      r.name = item.get("name").as_str();
      r.u = static_cast<int>(item.get("u").as_int(-1));
      r.v = static_cast<int>(item.get("v").as_int(-1));
      r.baseTime = item.get("baseTime").as_num(1.0);
      r.travelTime = item.get("travelTime").as_num(r.baseTime);
      r.directed = item.get("directed").as_bool(false);
      r.roadType = item.get("roadType").as_str("main");
      r.isClosed = item.get("isClosed").as_bool(false);
      r.distanceKm = item.get("distanceKm").as_num(1.0);
      r.lanes = static_cast<int>(item.get("lanes").as_int(2));
      bool allowNeg = item.get("allowNegative").as_bool(false);
      if (!temp.addRoad(r, errOut, allowNeg)) return false;
    }

    temp.finalizeBatch();
    *this = std::move(temp);
    return true;
  } catch (const std::exception& ex) {
    errOut = std::string("JSON parse error: ") + ex.what();
    return false;
  }
}

std::string TrafficGraph::toJsonString() const {
  json_mini::Value root = json_mini::Value::make_obj();
  json_mini::Value nodes = json_mini::Value::make_arr();
  for (const auto& n : intersections_) {
    json_mini::Value o = json_mini::Value::make_obj();
    o.obj_val["id"] = json_mini::Value::make_num(n.id);
    o.obj_val["name"] = json_mini::Value::make_str(n.name);
    o.obj_val["shortName"] = json_mini::Value::make_str(n.shortName);
    o.obj_val["type"] = json_mini::Value::make_str(n.type);
    o.obj_val["x"] = json_mini::Value::make_num(n.x);
    o.obj_val["y"] = json_mini::Value::make_num(n.y);
    o.obj_val["lat"] = json_mini::Value::make_num(n.lat);
    o.obj_val["lon"] = json_mini::Value::make_num(n.lon);
    o.obj_val["zone"] = json_mini::Value::make_str(n.zone);
    o.obj_val["signalCycleSec"] = json_mini::Value::make_num(n.signalCycleSec);
    o.obj_val["initialSignal"] = json_mini::Value::make_str(n.initialSignal);
    o.obj_val["hasSignal"] = json_mini::Value::make_bool(n.hasSignal);
    nodes.arr_val.push_back(std::move(o));
  }

  json_mini::Value edges = json_mini::Value::make_arr();
  for (const auto& r : roads_) {
    json_mini::Value o = json_mini::Value::make_obj();
    o.obj_val["id"] = json_mini::Value::make_num(r.id);
    o.obj_val["name"] = json_mini::Value::make_str(r.name);
    o.obj_val["u"] = json_mini::Value::make_num(r.u);
    o.obj_val["v"] = json_mini::Value::make_num(r.v);
    o.obj_val["baseTime"] = json_mini::Value::make_num(r.baseTime);
    o.obj_val["travelTime"] = json_mini::Value::make_num(r.travelTime);
    o.obj_val["directed"] = json_mini::Value::make_bool(r.directed);
    o.obj_val["roadType"] = json_mini::Value::make_str(r.roadType);
    o.obj_val["isClosed"] = json_mini::Value::make_bool(r.isClosed);
    o.obj_val["distanceKm"] = json_mini::Value::make_num(r.distanceKm);
    o.obj_val["lanes"] = json_mini::Value::make_num(r.lanes);
    o.obj_val["congestion"] = json_mini::Value::make_str(
        classifyCongestion(r.baseTime, r.travelTime, r.isClosed));
    edges.arr_val.push_back(std::move(o));
  }

  root.obj_val["intersections"] = std::move(nodes);
  root.obj_val["roads"] = std::move(edges);
  return json_mini::dump(root);
}

MemoryStats TrafficGraph::memoryStats() const {
  MemoryStats m;
  m.vertices = intersections_.size();
  m.logicalEdges = roads_.size();
  m.directedExpandedEdges = directedEdges_.size();

  size_t adjEntries = 0;
  for (const auto& list : adjList_) adjEntries += list.size();
  m.adjListBytes = intersections_.size() * sizeof(std::vector<AdjEntry>) +
                   adjEntries * sizeof(AdjEntry);

  if (enableMatrix_) {
    m.adjMatrixBytes = intersections_.size() * sizeof(std::vector<MatrixCell>) +
                       intersections_.size() * intersections_.size() * sizeof(MatrixCell);
  } else {
    m.adjMatrixBytes = 0;
  }

  m.edgeListBytes = roads_.size() * sizeof(RoadEdge) +
                    directedEdges_.size() * sizeof(DirectedEdge);
  return m;
}

const RoadEdge* TrafficGraph::findBestOpenRoadBetween(int uIdx, int vIdx, int preferredRoadId) const {
  if (preferredRoadId > 0) {
    const RoadEdge* pref = findRoad(preferredRoadId);
    if (pref && !pref->isClosed) return pref;
  }
  int uId = intersections_[uIdx].id;
  int vId = intersections_[vIdx].id;
  const RoadEdge* best = nullptr;
  for (const auto& r : roads_) {
    if (r.isClosed) continue;
    bool matches = (r.u == uId && r.v == vId) || (!r.directed && r.u == vId && r.v == uId);
    if (matches && (!best || r.travelTime < best->travelTime)) {
      best = &r;
    }
  }
  return best;
}

void TrafficGraph::populatePath(PathResult& res, int srcIdx, int dstIdx,
                                const std::vector<double>& dist,
                                const std::vector<int>& parentIdx,
                                const std::vector<int>& parentRoad) const {
  if (!std::isfinite(dist[dstIdx])) {
    res.reachable = false;
    res.totalMinutes = 0.0;
    res.formattedDuration = "Unreachable";
    return;
  }
  res.reachable = true;
  res.totalMinutes = dist[dstIdx];
  res.formattedDuration = formatDurationMinutes(res.totalMinutes);

  std::vector<int> revVertices;
  std::vector<int> revRoads;
  int cur = dstIdx;
  int guard = 0;
  const int maxHops = static_cast<int>(intersections_.size()) + 2;
  while (cur != -1 && guard <= maxHops) {
    revVertices.push_back(cur);
    if (cur == srcIdx) break;
    revRoads.push_back(parentRoad[cur]);
    cur = parentIdx[cur];
    ++guard;
  }

  std::reverse(revVertices.begin(), revVertices.end());
  std::reverse(revRoads.begin(), revRoads.end());

  for (int vIdx : revVertices) {
    res.pathIds.push_back(intersections_[vIdx].id);
    res.pathNames.push_back(intersections_[vIdx].name);
  }

  for (size_t i = 0; i + 1 < revVertices.size(); ++i) {
    int uIdx = revVertices[i];
    int vIdx = revVertices[i + 1];
    int rId = (i < revRoads.size()) ? revRoads[i] : -1;
    const RoadEdge* edge = findBestOpenRoadBetween(uIdx, vIdx, rId);
    RouteSegment seg;
    seg.fromId = intersections_[uIdx].id;
    seg.fromName = intersections_[uIdx].name;
    seg.toId = intersections_[vIdx].id;
    seg.toName = intersections_[vIdx].name;
    if (edge) {
      seg.roadId = edge->id;
      seg.roadName = edge->name;
      seg.weightMinutes = edge->travelTime;
      seg.formattedDuration = formatDurationMinutes(edge->travelTime);
      seg.roadType = edge->roadType;
      seg.directed = edge->directed;
      seg.congestion = classifyCongestion(edge->baseTime, edge->travelTime, edge->isClosed);
    }
    res.segments.push_back(std::move(seg));
  }
}

PathResult TrafficGraph::dijkstraAdjList(int srcId, int dstId) const {
  PathResult res;
  res.algorithm = "Dijkstra";
  res.representation = "Adjacency List + Binary Min-Heap";
  res.theoreticalTimeComplexity = "O((V + E) log V)";
  res.auxiliarySpaceComplexity = "O(V + E)";
  res.sourceId = srcId;
  res.destinationId = dstId;

  auto t0 = std::chrono::steady_clock::now();

  if (intersections_.empty()) {
    res.error = "Graph is empty (0 intersections).";
    res.formattedDuration = "Unreachable";
    return res;
  }
  auto itS = idToIdx_.find(srcId);
  auto itD = idToIdx_.find(dstId);
  if (itS == idToIdx_.end() || itD == idToIdx_.end()) {
    res.error = "Invalid source or destination intersection ID.";
    res.formattedDuration = "Unreachable";
    return res;
  }

  for (const auto& r : roads_) {
    if (!r.isClosed && r.travelTime < 0.0) {
      res.negativeWeightDetected = true;
      res.error = "Dijkstra's algorithm rejects negative edge weights (found road ID " +
                  std::to_string(r.id) + " with weight " + std::to_string(r.travelTime) + ").";
      res.formattedDuration = "Rejected";
      auto t1 = std::chrono::steady_clock::now();
      res.executionTimeUs = std::chrono::duration<double, std::micro>(t1 - t0).count();
      return res;
    }
  }

  const int n = static_cast<int>(intersections_.size());
  const int srcIdx = itS->second;
  const int dstIdx = itD->second;

  std::vector<double> dist(n, kInf);
  std::vector<int> parentIdx(n, -1);
  std::vector<int> parentRoad(n, -1);
  std::priority_queue<HeapNode, std::vector<HeapNode>, std::greater<HeapNode>> pq;

  dist[srcIdx] = 0.0;
  pq.push({0.0, srcIdx});
  res.operations += 1;

  while (!pq.empty()) {
    HeapNode top = pq.top();
    pq.pop();
    res.operations += 1;

    if (top.dist > dist[top.idx] + kEps) continue;
    if (top.idx == dstIdx) break;

    for (const auto& e : adjList_[top.idx]) {
      res.operations += 1;
      double cand = dist[top.idx] + e.weight;
      if (cand + kEps < dist[e.toIdx]) {
        dist[e.toIdx] = cand;
        parentIdx[e.toIdx] = top.idx;
        parentRoad[e.toIdx] = e.roadId;
        pq.push({cand, e.toIdx});
        res.relaxations += 1;
        res.operations += 1;
      }
    }
  }

  auto t1 = std::chrono::steady_clock::now();
  res.executionTimeUs = std::chrono::duration<double, std::micro>(t1 - t0).count();
  res.success = true;
  res.auxiliaryBytes = n * (sizeof(double) + 2 * sizeof(int)) + (n * sizeof(HeapNode));
  populatePath(res, srcIdx, dstIdx, dist, parentIdx, parentRoad);
  return res;
}

PathResult TrafficGraph::dijkstraAdjMatrix(int srcId, int dstId) const {
  PathResult res;
  res.algorithm = "Dijkstra (Matrix)";
  res.representation = "Adjacency Matrix";
  res.theoreticalTimeComplexity = "O(V^2)";
  res.auxiliarySpaceComplexity = "O(V^2)";
  res.sourceId = srcId;
  res.destinationId = dstId;

  auto t0 = std::chrono::steady_clock::now();

  if (!enableMatrix_) {
    res.error = "Adjacency Matrix representation is disabled for this graph instance.";
    res.formattedDuration = "Unavailable";
    return res;
  }
  if (intersections_.empty()) {
    res.error = "Graph is empty (0 intersections).";
    res.formattedDuration = "Unreachable";
    return res;
  }
  auto itS = idToIdx_.find(srcId);
  auto itD = idToIdx_.find(dstId);
  if (itS == idToIdx_.end() || itD == idToIdx_.end()) {
    res.error = "Invalid source or destination intersection ID.";
    res.formattedDuration = "Unreachable";
    return res;
  }

  for (const auto& r : roads_) {
    if (!r.isClosed && r.travelTime < 0.0) {
      res.negativeWeightDetected = true;
      res.error = "Dijkstra's algorithm rejects negative edge weights.";
      res.formattedDuration = "Rejected";
      auto t1 = std::chrono::steady_clock::now();
      res.executionTimeUs = std::chrono::duration<double, std::micro>(t1 - t0).count();
      return res;
    }
  }

  const int n = static_cast<int>(intersections_.size());
  const int srcIdx = itS->second;
  const int dstIdx = itD->second;

  std::vector<double> dist(n, kInf);
  std::vector<int> parentIdx(n, -1);
  std::vector<int> parentRoad(n, -1);
  std::vector<bool> visited(n, false);

  dist[srcIdx] = 0.0;

  for (int step = 0; step < n; ++step) {
    int u = -1;
    double best = kInf;
    for (int i = 0; i < n; ++i) {
      res.operations += 1;
      if (!visited[i] && dist[i] < best) {
        best = dist[i];
        u = i;
      }
    }
    if (u == -1 || !std::isfinite(best)) break;
    visited[u] = true;
    if (u == dstIdx) break;

    for (int v = 0; v < n; ++v) {
      res.operations += 1;
      const auto& cell = adjMatrix_[u][v];
      if (!cell.hasEdge) continue;
      double cand = dist[u] + cell.weight;
      if (cand + kEps < dist[v]) {
        dist[v] = cand;
        parentIdx[v] = u;
        parentRoad[v] = cell.roadId;
        res.relaxations += 1;
      }
    }
  }

  auto t1 = std::chrono::steady_clock::now();
  res.executionTimeUs = std::chrono::duration<double, std::micro>(t1 - t0).count();
  res.success = true;
  res.auxiliaryBytes = n * (sizeof(double) + 2 * sizeof(int) + sizeof(bool));
  populatePath(res, srcIdx, dstIdx, dist, parentIdx, parentRoad);
  return res;
}

PathResult TrafficGraph::bellmanFord(int srcId, int dstId) const {
  PathResult res;
  res.algorithm = "Bellman-Ford";
  res.representation = "Edge List";
  res.theoreticalTimeComplexity = "O(V * E)";
  res.auxiliarySpaceComplexity = "O(V + E)";
  res.sourceId = srcId;
  res.destinationId = dstId;

  auto t0 = std::chrono::steady_clock::now();

  if (intersections_.empty()) {
    res.error = "Graph is empty (0 intersections).";
    res.formattedDuration = "Unreachable";
    return res;
  }
  auto itS = idToIdx_.find(srcId);
  auto itD = idToIdx_.find(dstId);
  if (itS == idToIdx_.end() || itD == idToIdx_.end()) {
    res.error = "Invalid source or destination intersection ID.";
    res.formattedDuration = "Unreachable";
    return res;
  }

  const int n = static_cast<int>(intersections_.size());
  const int srcIdx = itS->second;
  const int dstIdx = itD->second;

  std::vector<double> dist(n, kInf);
  std::vector<int> parentIdx(n, -1);
  std::vector<int> parentRoad(n, -1);
  dist[srcIdx] = 0.0;

  for (int pass = 1; pass <= n - 1; ++pass) {
    bool updated = false;
    res.passesExecuted = pass;
    for (const auto& e : directedEdges_) {
      res.operations += 1;
      if (!std::isfinite(dist[e.uIdx])) continue;
      double cand = dist[e.uIdx] + e.weight;
      if (cand + kEps < dist[e.vIdx]) {
        dist[e.vIdx] = cand;
        parentIdx[e.vIdx] = e.uIdx;
        parentRoad[e.vIdx] = e.roadId;
        res.relaxations += 1;
        updated = true;
      }
    }
    if (!updated) break;
  }

  // V-th pass: check for negative-weight cycles reachable from source
  std::vector<bool> inCycleReach(n, false);
  std::queue<int> bfsQ;
  for (const auto& e : directedEdges_) {
    res.operations += 1;
    if (!std::isfinite(dist[e.uIdx])) continue;
    if (dist[e.uIdx] + e.weight + kEps < dist[e.vIdx]) {
      res.negativeCycleDetected = true;
      if (!inCycleReach[e.vIdx]) {
        inCycleReach[e.vIdx] = true;
        bfsQ.push(e.vIdx);
      }
    }
  }

  while (!bfsQ.empty()) {
    int cur = bfsQ.front();
    bfsQ.pop();
    for (const auto& adj : adjList_[cur]) {
      if (!inCycleReach[adj.toIdx]) {
        inCycleReach[adj.toIdx] = true;
        bfsQ.push(adj.toIdx);
      }
    }
  }

  auto t1 = std::chrono::steady_clock::now();
  res.executionTimeUs = std::chrono::duration<double, std::micro>(t1 - t0).count();
  res.auxiliaryBytes = n * (sizeof(double) + 2 * sizeof(int) + sizeof(bool));

  if (inCycleReach[dstIdx]) {
    res.dstAffectedByNegativeCycle = true;
    res.reachable = false;
    res.success = false;
    res.totalMinutes = 0.0;
    res.formattedDuration = "Undefined (Negative Cycle)";
    res.error = "Reachable negative-weight cycle affects destination; shortest path is undefined.";
    return res;
  }

  res.success = true;
  populatePath(res, srcIdx, dstIdx, dist, parentIdx, parentRoad);
  return res;
}

namespace {
TrafficGraph generateRandomGraph(int numVertices, int targetEdges, bool enableMatrix, std::mt19937& rng) {
  TrafficGraph g(enableMatrix);
  g.setBatchMode(true);
  std::string err;
  for (int i = 0; i < numVertices; ++i) {
    Intersection node;
    node.id = i;
    node.name = "V" + std::to_string(i);
    node.shortName = node.name;
    g.addIntersection(node, err);
  }

  std::uniform_real_distribution<double> weightDist(1.0, 25.0);
  std::uniform_int_distribution<int> dirDist(0, 3);
  std::vector<uint8_t> used(static_cast<size_t>(numVertices) * numVertices, 0);
  auto markUsed = [&](int a, int b) { used[static_cast<size_t>(a) * numVertices + b] = 1; };
  auto isUsed = [&](int a, int b) { return used[static_cast<size_t>(a) * numVertices + b] != 0; };
  int roadId = 1;

  // Ensure spanning connectivity backbone
  for (int i = 0; i + 1 < numVertices && roadId <= targetEdges; ++i) {
    double w = std::round(weightDist(rng) * 10.0) / 10.0;
    RoadEdge r{roadId++, "E" + std::to_string(roadId), i, i + 1, w, w, false, "main", false, 1.0, 2};
    g.addRoad(r, err);
    markUsed(i, i + 1);
    markUsed(i + 1, i);
  }

  std::uniform_int_distribution<int> vDist(0, numVertices - 1);
  int attempts = 0;
  int maxAttempts = targetEdges * 12 + 100;
  while (g.roadCount() < targetEdges && attempts < maxAttempts) {
    ++attempts;
    int u = vDist(rng);
    int v = vDist(rng);
    if (u == v || isUsed(u, v)) continue;
    double w = std::round(weightDist(rng) * 10.0) / 10.0;
    bool directed = (dirDist(rng) == 0);
    RoadEdge r{roadId++, "E" + std::to_string(roadId), u, v, w, w, directed, "main", false, 1.0, 2};
    g.addRoad(r, err);
    markUsed(u, v);
    if (!directed) markUsed(v, u);
  }
  g.finalizeBatch();
  return g;
}

template <typename Fn>
BenchmarkRow measureAlgo(const std::string& label, const TrafficGraph& g, int targetEdges,
                         double density, const std::string& topology,
                         const std::string& algoName, const std::string& reprName,
                         size_t graphMemBytes, int src, int dst, int repeats, Fn fn,
                         double referenceCost, bool hasReference) {
  std::vector<double> runtimes;
  long long totalOps = 0;
  long long totalRelax = 0;
  size_t auxBytes = 0;
  bool ok = true;

  // Warm-up call (not recorded)
  PathResult warm = fn(src, dst);
  if (hasReference && warm.reachable && std::fabs(warm.totalMinutes - referenceCost) > 1e-6) {
    ok = false;
  }

  for (int r = 0; r < repeats; ++r) {
    PathResult res = fn(src, dst);
    runtimes.push_back(res.executionTimeUs);
    totalOps += res.operations;
    totalRelax += res.relaxations;
    auxBytes = res.auxiliaryBytes;
    if (!res.success) ok = false;
    if (hasReference && res.reachable && std::fabs(res.totalMinutes - referenceCost) > 1e-6) {
      ok = false;
    }
  }

  std::sort(runtimes.begin(), runtimes.end());
  double sum = 0.0;
  for (double t : runtimes) sum += t;

  BenchmarkRow row;
  row.datasetLabel = label;
  row.vertices = g.vertexCount();
  row.edges = g.roadCount();
  row.density = density;
  row.topology = topology;
  row.algorithm = algoName;
  row.representation = reprName;
  row.avgRuntimeUs = sum / static_cast<double>(repeats);
  row.medianRuntimeUs = runtimes[repeats / 2];
  row.avgOperations = totalOps / repeats;
  row.avgRelaxations = totalRelax / repeats;
  row.graphMemoryBytes = graphMemBytes;
  row.auxiliaryBytes = auxBytes;
  row.correctnessOk = ok;
  (void)targetEdges;
  return row;
}
}  // namespace

std::vector<BenchmarkRow> runBenchmarkSuite(const std::string& csvOutPath, unsigned int seed) {
  std::mt19937 rng(seed);
  std::vector<BenchmarkRow> rows;
  const int repeats = 5;

  struct Config {
    std::string label;
    int V;
    int E;
    std::string topology;
    bool runMatrix;
    bool runBellman;
  };

  std::vector<Config> configs = {
      {"V=10 Sparse", 10, 22, "sparse", true, true},
      {"V=25 Sparse", 25, 65, "sparse", true, true},
      {"V=50 Sparse", 50, 150, "sparse", true, true},
      {"V=100 Sparse", 100, 320, "sparse", true, true},
      {"V=250 Sparse", 250, 800, "sparse", true, true},
      {"V=500 Sparse", 500, 1600, "sparse", true, true},
      {"V=1000 Sparse", 1000, 3200, "sparse", true, true},
      {"V=2000 Sparse", 2000, 6500, "sparse", false, true},
      {"V=25 Dense", 25, 220, "dense", true, true},
      {"V=50 Dense", 50, 900, "dense", true, true},
      {"V=100 Dense", 100, 3600, "dense", true, true},
      {"V=250 Dense", 250, 18000, "dense", true, true},
      {"V=500 Dense", 500, 50000, "dense", true, true},
  };

  for (const auto& cfg : configs) {
    TrafficGraph g = generateRandomGraph(cfg.V, cfg.E, cfg.runMatrix, rng);
    MemoryStats mem = g.memoryStats();
    double maxLogical = static_cast<double>(cfg.V) * static_cast<double>(cfg.V - 1) / 2.0;
    double density = maxLogical > 0.0 ? static_cast<double>(g.roadCount()) / maxLogical : 0.0;
    int src = 0;
    int dst = cfg.V - 1;

    PathResult ref = g.dijkstraAdjList(src, dst);
    double refCost = ref.totalMinutes;
    bool hasRef = ref.reachable;

    rows.push_back(measureAlgo(
        cfg.label, g, cfg.E, density, cfg.topology,
        "Dijkstra", "Adjacency List", mem.adjListBytes, src, dst, repeats,
        [&](int s, int d) { return g.dijkstraAdjList(s, d); }, refCost, hasRef));

    if (cfg.runMatrix) {
      rows.push_back(measureAlgo(
          cfg.label, g, cfg.E, density, cfg.topology,
          "Dijkstra", "Adjacency Matrix", mem.adjMatrixBytes, src, dst, repeats,
          [&](int s, int d) { return g.dijkstraAdjMatrix(s, d); }, refCost, hasRef));
    }

    if (cfg.runBellman) {
      rows.push_back(measureAlgo(
          cfg.label, g, cfg.E, density, cfg.topology,
          "Bellman-Ford", "Edge List", mem.edgeListBytes, src, dst, repeats,
          [&](int s, int d) { return g.bellmanFord(s, d); }, refCost, hasRef));
    }
  }

  if (!csvOutPath.empty()) {
    std::ofstream out(csvOutPath);
    if (out) {
      out << "dataset,vertices,edges,density,topology,algorithm,representation,"
             "avg_runtime_us,median_runtime_us,avg_operations,avg_relaxations,"
             "graph_memory_bytes,auxiliary_bytes,correctness_ok\n";
      for (const auto& r : rows) {
        out << '"' << r.datasetLabel << '"' << ','
            << r.vertices << ','
            << r.edges << ','
            << std::fixed << std::setprecision(4) << r.density << ','
            << r.topology << ','
            << r.algorithm << ','
            << r.representation << ','
            << std::fixed << std::setprecision(2) << r.avgRuntimeUs << ','
            << std::fixed << std::setprecision(2) << r.medianRuntimeUs << ','
            << r.avgOperations << ','
            << r.avgRelaxations << ','
            << r.graphMemoryBytes << ','
            << r.auxiliaryBytes << ','
            << (r.correctnessOk ? "PASS" : "FAIL") << '\n';
      }
    }
  }

  return rows;
}

}  // namespace traffic

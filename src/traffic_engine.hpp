#pragma once

#include <string>
#include <unordered_map>
#include <vector>

namespace traffic {

struct Intersection {
  int id = 0;
  std::string name;
  std::string shortName;
  std::string type = "signal";
  double x = 0.0;
  double y = 0.0;
  double lat = 0.0;
  double lon = 0.0;
  std::string zone;
  int signalCycleSec = 60;
  std::string initialSignal = "green";
  bool hasSignal = true;
};

struct RoadEdge {
  int id = 0;
  std::string name;
  int u = 0;
  int v = 0;
  double baseTime = 1.0;
  double travelTime = 1.0;
  bool directed = false;
  std::string roadType = "main";
  bool isClosed = false;
  double distanceKm = 1.0;
  int lanes = 2;
};

struct AdjEntry {
  int toIdx = -1;
  int roadId = -1;
  double weight = 0.0;
  bool directed = false;
};

struct MatrixCell {
  bool hasEdge = false;
  double weight = 0.0;
  int roadId = -1;
};

struct DirectedEdge {
  int uIdx = -1;
  int vIdx = -1;
  int roadId = -1;
  double weight = 0.0;
};

struct RouteSegment {
  int roadId = -1;
  std::string roadName;
  int fromId = -1;
  std::string fromName;
  int toId = -1;
  std::string toName;
  double weightMinutes = 0.0;
  std::string formattedDuration;
  std::string roadType;
  bool directed = false;
  std::string congestion;
};

struct PathResult {
  bool success = false;
  bool reachable = false;
  bool negativeWeightDetected = false;
  bool negativeCycleDetected = false;
  bool dstAffectedByNegativeCycle = false;
  std::string algorithm;
  std::string representation;
  std::string theoreticalTimeComplexity;
  std::string auxiliarySpaceComplexity;
  int sourceId = -1;
  int destinationId = -1;
  double totalMinutes = 0.0;
  std::string formattedDuration;
  std::vector<int> pathIds;
  std::vector<std::string> pathNames;
  std::vector<RouteSegment> segments;
  double executionTimeUs = 0.0;
  long long relaxations = 0;
  long long operations = 0;
  int passesExecuted = 0;
  size_t auxiliaryBytes = 0;
  std::string error;
};

struct MemoryStats {
  size_t vertices = 0;
  size_t logicalEdges = 0;
  size_t directedExpandedEdges = 0;
  size_t adjListBytes = 0;
  size_t adjMatrixBytes = 0;
  size_t edgeListBytes = 0;
};

struct BenchmarkRow {
  std::string datasetLabel;
  int vertices = 0;
  int edges = 0;
  double density = 0.0;
  std::string topology;  // "sparse" or "dense"
  std::string algorithm;
  std::string representation;
  double avgRuntimeUs = 0.0;
  double medianRuntimeUs = 0.0;
  long long avgOperations = 0;
  long long avgRelaxations = 0;
  size_t graphMemoryBytes = 0;
  size_t auxiliaryBytes = 0;
  bool correctnessOk = true;
  std::string notes;
};

std::string formatDurationMinutes(double minutes);
std::string classifyCongestion(double baseTime, double travelTime, bool isClosed);

class TrafficGraph {
 public:
  explicit TrafficGraph(bool enableMatrix = true);

  void clear();
  void setMatrixEnabled(bool enabled);
  void setBatchMode(bool enabled);
  bool isMatrixEnabled() const { return enableMatrix_; }

  bool loadFromJsonFile(const std::string& path, std::string& errOut);
  bool loadFromJsonString(const std::string& jsonStr, std::string& errOut);
  std::string toJsonString() const;

  bool hasIntersection(int id) const;
  int vertexCount() const { return static_cast<int>(intersections_.size()); }
  int roadCount() const { return static_cast<int>(roads_.size()); }
  int openDirectedEdgeCount() const { return static_cast<int>(directedEdges_.size()); }

  const std::vector<Intersection>& intersections() const { return intersections_; }
  const std::vector<RoadEdge>& roads() const { return roads_; }
  const std::vector<std::vector<AdjEntry>>& adjList() const { return adjList_; }
  const std::vector<std::vector<MatrixCell>>& adjMatrix() const { return adjMatrix_; }
  const std::vector<DirectedEdge>& directedEdges() const { return directedEdges_; }

  bool addIntersection(const Intersection& node, std::string& errOut);
  bool removeIntersection(int id, std::string& errOut);

  bool addRoad(const RoadEdge& road, std::string& errOut, bool allowNegative = false);
  void finalizeBatch();
  bool removeRoad(int roadId, std::string& errOut);
  bool updateRoadWeight(int roadId, double newTravelTime, std::string& errOut, bool allowNegative = false);
  bool closeRoad(int roadId, std::string& errOut);
  bool reopenRoad(int roadId, std::string& errOut);

  int nextIntersectionId() const;
  int nextRoadId() const;
  const Intersection* findIntersection(int id) const;
  const RoadEdge* findRoad(int roadId) const;

  MemoryStats memoryStats() const;

  PathResult dijkstraAdjList(int srcId, int dstId) const;
  PathResult dijkstraAdjMatrix(int srcId, int dstId) const;
  PathResult bellmanFord(int srcId, int dstId) const;

 private:
  bool enableMatrix_ = true;
  bool batchMode_ = false;
  std::vector<Intersection> intersections_;
  std::vector<RoadEdge> roads_;
  std::unordered_map<int, int> idToIdx_;
  std::unordered_map<int, size_t> roadIdToPos_;

  std::vector<std::vector<AdjEntry>> adjList_;
  std::vector<std::vector<MatrixCell>> adjMatrix_;
  std::vector<DirectedEdge> directedEdges_;

  void rebuildRepresentations();
  const RoadEdge* findBestOpenRoadBetween(int uIdx, int vIdx, int preferredRoadId) const;
  void populatePath(PathResult& res, int srcIdx, int dstIdx,
                    const std::vector<double>& dist,
                    const std::vector<int>& parentIdx,
                    const std::vector<int>& parentRoad) const;
};

std::vector<BenchmarkRow> runBenchmarkSuite(const std::string& csvOutPath = "", unsigned int seed = 2026051U);

}  // namespace traffic

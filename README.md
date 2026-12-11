# Real-Time Traffic Congestion Analyzer (Case Study No. 51 — Navi Mumbai / Kharghar)

An academic **Data Structures & Algorithms (DSA)** investigation and full-stack urban mobility platform modeling a **Navi Mumbai / Kharghar** road network as a weighted mixed (directed & undirected) graph.

> **Disclaimer:** Geographic coordinates are approximate schematic placements and road travel times in `data/kharghar_network.json` are simulated academic model weights for Case Study No. 51, not live GPS or traffic-signal feeds.

---

## Design System & Travel-Time Conventions
- **Colour Palette:** Mint Cream (`#F2FFF6`), Tea Green (`#CAFFDE`), Sky Aqua (`#25C5E9`), Dark Cyan (`#238689`), Ink Black (`#022225`).
- **Traffic Indicators:** Green (`Free`), Yellow (`Moderate`), Orange (`Heavy`), Red (`Severe`), Grey (`Closed`), Sky Aqua (`Selected Route`).
- **Duration Format:** Road weights are stored internally in **minutes** and displayed across the UI, map, activity feed, CLI, and reports in **`hr / min / sec`** (e.g., `42.5 min` = `0 hr 42 min 30 sec`, `65 min` = `1 hr 05 min`). Benchmark compute timings are reported in **microseconds (`µs`)**.

---

## Project Structure
```text
├── Makefile
├── README.md
├── requirements.txt
├── backend/
│   └── server.js                          # Node.js HTTP server + node:sqlite + C++ IPC worker
├── bin/
│   ├── traffic_cli                        # Compiled C++17 CLI + benchmark runner + JSON worker
│   └── test_suite                         # Compiled C++17 automated edge-case test suite
├── data/
│   ├── kharghar_network.json              # Authoritative 19-intersection, 38-road Kharghar model
│   ├── traffic_network.db                 # SQLite database (intersections, roads, logs, routes)
│   ├── benchmark_results.csv              # Measured C++ chrono benchmark dataset (38 configs)
│   ├── test_results.json                  # Automated 18-test validation report (JSON)
│   └── test_results.csv                   # Automated 18-test validation report (CSV)
├── frontend/
│   ├── index.html                         # 5-section Mint Cream web application
│   ├── styles.css                         # Strict Mint Cream / Tea Green / Sky Aqua / Ink Black CSS
│   ├── map.js                             # Interactive SVG Kharghar map (pan/zoom/signals/inspect)
│   └── app.js                             # Frontend state, routing, management, benchmarks UI
├── graphs/
│   ├── chart_1_dijkstra_vs_bellman_ford.png
│   ├── chart_2_list_vs_matrix.png
│   ├── chart_3_sparse_vs_dense.png
│   └── chart_4_memory_usage.png
├── presentation/
│   ├── Traffic_Analyzer_Project_And_Viva_Guide.pdf   # 14-section study & Hinglish Viva PDF
│   └── case_study_51_presentation.pptx               # 4-slide academic presentation
├── reports/
│   ├── algorithm_design_document.md       # Problem spec, pseudocode, proofs, complexity
│   ├── analytical_report.html / .pdf      # 5–7 page measured benchmark analytical report
│   ├── viva_guide.html                    # Source HTML for Viva Guide PDF
│   └── screenshots/                       # Genuine captures of the running web UI
├── scripts/
│   ├── generate_charts.py                 # Matplotlib chart generator from benchmark_results.csv
│   ├── generate_analytical_report.py      # Analytical PDF report builder
│   ├── generate_pptx.py                   # 4-slide PPTX generator
│   └── generate_viva_guide_pdf.py         # Viva Guide PDF builder
├── src/
│   ├── json_mini.hpp                      # Zero-dependency C++17 JSON parser/serializer
│   ├── traffic_engine.hpp                 # TrafficGraph & algorithm declarations
│   ├── traffic_engine.cpp                 # Synchronized List/Matrix/EdgeList, Dijkstra, Bellman-Ford, Benchmarks
│   └── main_cli.cpp                       # CLI experiment & JSON-lines worker
└── tests/
    ├── test_suite.cpp                     # 18 deterministic C++ correctness & boundary tests
    └── integration_test.mjs               # Full-stack API, SQLite & C++ integration verifier
```

---

## Setup, Build & Execution Commands

### 1. Build C++ Engine & Test Suite
```bash
make all
```

### 2. Run Automated C++ Correctness Suite (18 Edge-Case Tests)
```bash
make test
```

### 3. Run Reproducible C++ Benchmarks & Generate Charts
```bash
make benchmark
.venv/bin/python scripts/generate_charts.py
```

### 4. Run Command-Line Experiment (CLI)
```bash
./bin/traffic_cli --inspect
./bin/traffic_cli --route 0 18 --algo dijkstra
./bin/traffic_cli --compare 0 18
./bin/traffic_cli --interactive
```

### 5. Start Web Application (Node.js + SQLite + C++ Worker)
```bash
node backend/server.js
# Open http://127.0.0.1:3051 (or PORT=3052 node backend/server.js)
```

### 6. Run End-to-End Integration Tests
```bash
node tests/integration_test.mjs
```

### 7. Regenerate Reports & Presentation Deliverables
```bash
.venv/bin/python scripts/generate_analytical_report.py
.venv/bin/python scripts/generate_pptx.py
.venv/bin/python scripts/generate_viva_guide_pdf.py
```

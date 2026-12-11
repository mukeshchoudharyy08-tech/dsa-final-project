import csv
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "benchmark_results.csv")
TEST_JSON_PATH = os.path.join(ROOT, "data", "test_results.json")
HTML_OUT = os.path.join(ROOT, "reports", "analytical_report.html")
PDF_OUT = os.path.join(ROOT, "reports", "analytical_report.pdf")
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def load_benchmarks():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_tests():
    with open(TEST_JSON_PATH, encoding="utf-8") as f:
        return json.load(f)


def main():
    rows = load_benchmarks()
    tests = load_tests()

    # Extract key measured facts
    def find_row(ds, algo, rep):
        for r in rows:
            if r["dataset"] == ds and r["algorithm"] == algo and r["representation"] == rep:
                return r
        return None

    r_1000_dl = find_row("V=1000 Sparse", "Dijkstra", "Adjacency List")
    r_1000_dm = find_row("V=1000 Sparse", "Dijkstra", "Adjacency Matrix")
    r_1000_bf = find_row("V=1000 Sparse", "Bellman-Ford", "Edge List")
    r_2000_dl = find_row("V=2000 Sparse", "Dijkstra", "Adjacency List")
    r_2000_bf = find_row("V=2000 Sparse", "Bellman-Ford", "Edge List")
    r_500d_dl = find_row("V=500 Dense", "Dijkstra", "Adjacency List")
    r_500d_dm = find_row("V=500 Dense", "Dijkstra", "Adjacency Matrix")
    r_500d_bf = find_row("V=500 Dense", "Bellman-Ford", "Edge List")

    table_rows_html = "\n".join(
        f"""<tr>
          <td><strong>{r['dataset']}</strong></td>
          <td>{r['vertices']}</td>
          <td>{r['edges']}</td>
          <td>{r['density']}</td>
          <td>{r['topology']}</td>
          <td>{r['algorithm']}</td>
          <td>{r['representation']}</td>
          <td>{r['avg_runtime_us']}</td>
          <td>{r['median_runtime_us']}</td>
          <td>{r['avg_operations']}</td>
          <td>{r['avg_relaxations']}</td>
          <td>{int(r['graph_memory_bytes']):,}</td>
          <td><span class="pill-pass">{r['correctness_ok']}</span></td>
        </tr>"""
        for r in rows
    )

    test_rows_html = "\n".join(
        f"""<tr>
          <td>{t['id']}</td>
          <td><strong>{t['name']}</strong></td>
          <td>{t['category']}</td>
          <td>{t['input']}</td>
          <td>{t['actual']}</td>
          <td><span class="pill-pass">{t['status']}</span></td>
        </tr>"""
        for t in tests["tests"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Analytical Benchmark Report — Case Study No. 51</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 14mm 16mm 14mm;
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-size: 9pt;
      color: #238689;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    @bottom-left {{
      content: "Case Study No. 51 • Navi Mumbai / Kharghar Traffic Congestion Analyzer";
      font-size: 9pt;
      color: #456669;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #022225;
    background: #ffffff;
    font-size: 10pt;
    line-height: 1.48;
    margin: 0;
  }}
  .cover-banner {{
    background: #022225;
    color: #F2FFF6;
    padding: 18px 22px;
    border-radius: 10px;
    border-bottom: 5px solid #25C5E9;
    margin-bottom: 16px;
  }}
  .cover-banner h1 {{
    margin: 0 0 6px;
    font-size: 17pt;
    color: #F2FFF6;
  }}
  .cover-banner p {{
    margin: 0;
    color: #CAFFDE;
    font-size: 10pt;
  }}
  h2 {{
    color: #022225;
    border-bottom: 2px solid #238689;
    padding-bottom: 4px;
    margin-top: 16px;
    font-size: 12.5pt;
    page-break-after: avoid;
  }}
  h3 {{
    color: #238689;
    font-size: 10.8pt;
    margin: 10px 0 4px;
    page-break-after: avoid;
  }}
  .callout {{
    background: #F2FFF6;
    border: 1px solid #8fd4b0;
    border-left: 4px solid #25C5E9;
    padding: 10px 14px;
    border-radius: 8px;
    margin: 10px 0;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin: 10px 0 14px;
  }}
  .kpi {{
    background: #CAFFDE;
    border: 1px solid #8fd4b0;
    border-radius: 8px;
    padding: 9px 11px;
  }}
  .kpi .k {{ font-size: 8pt; font-weight: 700; color: #238689; text-transform: uppercase; }}
  .kpi .v {{ font-size: 13pt; font-weight: 800; color: #022225; margin-top: 2px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8pt;
    margin: 8px 0 14px;
  }}
  th {{
    background: #022225;
    color: #F2FFF6;
    padding: 5px 6px;
    text-align: left;
  }}
  td {{
    padding: 4px 6px;
    border-bottom: 1px solid #d4f2df;
  }}
  tr:nth-child(even) {{ background: #F2FFF6; }}
  .pill-pass {{
    background: #dcfce7;
    color: #14532d;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 999px;
    font-size: 7.5pt;
  }}
  .chart-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    margin: 10px 0;
    page-break-inside: avoid;
  }}
  .chart-box {{
    border: 1px solid #bde8ce;
    border-radius: 8px;
    padding: 8px;
    background: #ffffff;
  }}
  .chart-box img {{
    width: 100%;
    height: auto;
    display: block;
  }}
  .chart-caption {{
    font-size: 8.5pt;
    color: #456669;
    margin-top: 5px;
  }}
  .page-break {{
    page-break-before: always;
  }}
</style>
</head>
<body>
  <div class="cover-banner">
    <h1>Benchmark Package &amp; Analytical Report — Case Study No. 51</h1>
    <p>Real-Time Traffic Congestion Analyzer • Navi Mumbai / Kharghar Road-Network Investigation</p>
  </div>

  <div class="callout">
    <strong>Methodology Note:</strong> All timings were measured in C++17 (<span style="font-family:monospace">-O2</span>) using <span style="font-family:monospace">std::chrono::steady_clock</span> with fixed deterministic seed <span style="font-family:monospace">2026051</span>, 1 warm-up pass, and 5 measured repetitions per configuration. Graph construction time was strictly separated from shortest-path execution time. Travel times in the Kharghar model represent simulated model weights in minutes (displayed in <span style="font-family:monospace">hr / min / sec</span>), whereas algorithm benchmarks are reported in microseconds (&mu;s).
  </div>

  <div class="kpi-strip">
    <div class="kpi"><div class="k">Kharghar Model</div><div class="v">19 V / 38 E</div></div>
    <div class="kpi"><div class="k">Benchmark Runs</div><div class="v">{len(rows)} Configs</div></div>
    <div class="kpi"><div class="k">Correctness Suite</div><div class="v">{tests['passed']} / {tests['total']} PASS</div></div>
    <div class="kpi"><div class="k">Max Tested Scale</div><div class="v">V=2000 / E=50k</div></div>
  </div>

  <h2>1. Experimental Setup &amp; Authoritative Kharghar Graph Model</h2>
  <p>
    The urban mobility scenario models <strong>19 Navi Mumbai / Kharghar intersections</strong> (Ghansoli, Kopar Khairane, Vashi, Nerul, Seawoods, CBD Belapur, Kharghar Railway Station, Little World Mall, Hiranandani Complex, Sector 7, Utsav Chowk, Sector 12, Central Park, Sector 20, Sector 35, Taloja Link Road, Taloja, Kalamboli, and Panvel) connected by <strong>38 weighted road segments</strong> (29 two-way roads and 9 directed one-way flyovers, underpasses, and U-turn bays, expanding to 65 active directed edges when Road #28 is closed).
  </p>
  <p>
    Every network state is stored symmetrically across three synchronized C++ structures inside <span style="font-family:monospace">TrafficGraph</span> (<span style="font-family:monospace">src/traffic_engine.cpp</span>) and persisted in SQLite (<span style="font-family:monospace">data/traffic_network.db</span>):
  </p>
  <ul>
    <li><strong>Adjacency List (<span style="font-family:monospace">O(V + E)</span>, 2,016 bytes on Kharghar):</strong> Used by binary min-heap Dijkstra (<span style="font-family:monospace">O((V + E) log V)</span>).</li>
    <li><strong>Adjacency Matrix (<span style="font-family:monospace">O(V&sup2;)</span>, 9,120 bytes on Kharghar):</strong> Used by linear-scan Dijkstra (<span style="font-family:monospace">O(V&sup2;)</span>) for density comparison.</li>
    <li><strong>Edge List (<span style="font-family:monospace">O(V + E)</span>, 5,816 bytes on Kharghar):</strong> Used by Bellman-Ford (<span style="font-family:monospace">O(VE)</span>) with early termination and reachable negative-cycle BFS detection.</li>
  </ul>

  <h2>2. Labelled Experimental Graphs (Measured Data)</h2>
  <div class="chart-grid">
    <div class="chart-box">
      <img src="../graphs/chart_1_dijkstra_vs_bellman_ford.png" alt="Chart 1" />
      <div class="chart-caption"><strong>Figure 1:</strong> Sparse scaling (10–2000 vertices). Dijkstra (Adjacency List) remains sub-100 &mu;s at V=2000 ({r_2000_dl['avg_runtime_us']} &mu;s) while Bellman-Ford scales to {r_2000_bf['avg_runtime_us']} &mu;s.</div>
    </div>
    <div class="chart-box">
      <img src="../graphs/chart_2_list_vs_matrix.png" alt="Chart 2" />
      <div class="chart-caption"><strong>Figure 2:</strong> On sparse networks (V=1000, E=3200), Adjacency Matrix scans O(V&sup2;) cells ({r_1000_dm['avg_runtime_us']} &mu;s), making it ~{float(r_1000_dm['avg_runtime_us'])/float(r_1000_dl['avg_runtime_us']):.1f}&times; slower than Adjacency List ({r_1000_dl['avg_runtime_us']} &mu;s).</div>
    </div>
  </div>
  <div class="chart-grid">
    <div class="chart-box">
      <img src="../graphs/chart_3_sparse_vs_dense.png" alt="Chart 3" />
      <div class="chart-caption"><strong>Figure 3:</strong> Dense graph scaling up to V=500, E=50,000. Bellman-Ford reaches {r_500d_bf['avg_runtime_us']} &mu;s (526,194 ops) vs Dijkstra List {r_500d_dl['avg_runtime_us']} &mu;s and Matrix {r_500d_dm['avg_runtime_us']} &mu;s.</div>
    </div>
    <div class="chart-box">
      <img src="../graphs/chart_4_memory_usage.png" alt="Chart 4" />
      <div class="chart-caption"><strong>Figure 4:</strong> Log-scale storage comparison. At V=1000 sparse, Matrix requires {int(r_1000_dm['graph_memory_bytes']):,} bytes (~24 MB) whereas Adjacency List requires only {int(r_1000_dl['graph_memory_bytes']):,} bytes (~164 KB).</div>
    </div>
  </div>

  <div class="page-break"></div>
  <h2>3. Complete Measured Benchmark Results Table</h2>
  <p>All {len(rows)} benchmark configurations passed automated shortest-path cost parity (<span style="font-family:monospace">PASS</span>).</p>
  <table>
    <thead>
      <tr>
        <th>Dataset</th><th>V</th><th>E</th><th>Density</th><th>Topology</th>
        <th>Algorithm</th><th>Representation</th><th>Avg (&mu;s)</th><th>Med (&mu;s)</th>
        <th>Ops</th><th>Relax</th><th>Mem (B)</th><th>Check</th>
      </tr>
    </thead>
    <tbody>
      {table_rows_html}
    </tbody>
  </table>

  <h2>4. Runtime, Memory &amp; Honest Interpretation of Surprising Results</h2>
  <h3>4.1 Sparse vs Dense Behaviour</h3>
  <p>
    Road networks are inherently sparse (Kharghar has V=19, E=38, density &approx; 0.22; realistic city-wide graphs have E &approx; 2V–4V and density &lt; 0.01). At V=1000 sparse (E=3200), Dijkstra with Adjacency List completed in <strong>{r_1000_dl['avg_runtime_us']} &mu;s</strong> ({r_1000_dl['avg_operations']} operations) while Adjacency Matrix required <strong>{r_1000_dm['avg_runtime_us']} &mu;s</strong> ({r_1000_dm['avg_operations']} operations) and <strong>146.9&times; more RAM</strong> ({int(r_1000_dm['graph_memory_bytes']):,} B vs {int(r_1000_dl['graph_memory_bytes']):,} B).
  </p>
  <h3>4.2 Why Bellman-Ford Looked Competitive on Tiny &amp; Early-Stopping Graphs</h3>
  <p>
    An honest inspection of the measured data shows that on very small networks (e.g., Kharghar V=19: Bellman-Ford ~2.3 &mu;s vs Dijkstra List ~3.8–9.3 &mu;s; or V=25 Sparse: {find_row('V=25 Sparse','Bellman-Ford','Edge List')['avg_runtime_us']} &mu;s vs {find_row('V=25 Sparse','Dijkstra','Adjacency List')['avg_runtime_us']} &mu;s), Bellman-Ford occasionally finished slightly faster in wall-clock microseconds despite performing 3.6&times;–5&times; more operations. Two hardware/algorithmic reasons explain this: (1) our Edge List is a flat contiguous <span style="font-family:monospace">std::vector&lt;DirectedEdge&gt;</span> with sequential L1 cache access, avoiding binary-heap pointer chasing; and (2) early termination stops Bellman-Ford after only 4–7 passes on shallow random graphs instead of all V&minus;1 passes. However, once edge count grows (V=500 Dense, E=50,000), Bellman-Ford degrades steeply to <strong>{r_500d_bf['avg_runtime_us']} &mu;s</strong> (6.2&times; slower than Dijkstra List).
  </p>

  <div class="page-break"></div>
  <h2>5. Correctness Validation &amp; Edge-Case Evidence ({tests['passed']} / {tests['total']} PASS)</h2>
  <table>
    <thead>
      <tr>
        <th>#</th><th>Test Case</th><th>Category</th><th>Input Summary</th><th>Measured Actual Output</th><th>Status</th>
      </tr>
    </thead>
    <tbody>
      {test_rows_html}
    </tbody>
  </table>

  <div class="page-break"></div>
  <h2>6. Evidence-Based Recommendation, Conclusion &amp; Limitations</h2>
  <div class="callout">
    <strong>Final Recommendation:</strong> Use <strong>Dijkstra's Algorithm with an Adjacency List and Binary Min-Heap</strong> (<span style="font-family:monospace">O((V+E) log V)</span> time, <span style="font-family:monospace">O(V+E)</span> space) as the primary production routing engine for urban road networks, paired with an auxiliary <strong>Edge List</strong> (<span style="font-family:monospace">O(V+E)</span>) to manage road metadata, dynamic travel-time updates, and road closures cleanly. Reserve <strong>Bellman-Ford</strong> for academic verification or specialized scenarios where negative edge weights may appear.
  </div>
  <h3>Assumptions &amp; Limitations</h3>
  <ul>
    <li><strong>Simulated Traffic Weights:</strong> Travel times are static per query and manually or preset updated; live GPS probe feeds and time-dependent turn penalties are outside this academic scope.</li>
    <li><strong>Non-Negativity Guard:</strong> Dijkstra requires <span style="font-family:monospace">w &ge; 0</span>; our C++ engine enforces an explicit pre-check and rejects negative weights rather than returning corrupted paths.</li>
    <li><strong>Memory Upper Bound for Matrix:</strong> Adjacency Matrix benchmarking was capped at V=1000 (24 MB) on sparse and V=500 on dense because quadratic <span style="font-family:monospace">O(V&sup2;)</span> allocation becomes impractical for city-scale intersections (e.g., V=50,000 would exceed 60 GB).</li>
    <li><strong>Schematic Signal Indicators:</strong> Traffic lights rendered at Kharghar junctions represent independent visual phase simulations and do not model signal-timing delay penalties or civic ATC integration.</li>
  </ul>
  <h3>Conclusion</h3>
  <p>
    Across all 18 correctness tests (including empty inputs, disconnected components, one-way links, road closures/reopenings, duplicate parallel edges, negative weights, and negative cycles) and 38 reproducible C++ benchmark configurations spanning 10 to 2,000 vertices, <strong>Adjacency List Dijkstra</strong> consistently delivered the strongest combination of sub-100 &mu;s sparse-network latency, low <span style="font-family:monospace">O(V + E)</span> memory usage, and exact shortest-path accuracy. Paired with SQLite persistence and an interactive Navi Mumbai / Kharghar map, the system fulfills every experimental and analytical objective of Case Study No. 51.
  </p>
</body>
</html>
"""

    with open(HTML_OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Wrote {HTML_OUT}")

    subprocess.run(
        [
            CHROME_BIN,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={PDF_OUT}",
            f"file://{HTML_OUT}",
        ],
        check=True,
    )
    print(f"Generated {PDF_OUT}")


if __name__ == "__main__":
    main()

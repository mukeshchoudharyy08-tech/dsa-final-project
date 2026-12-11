import csv
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "benchmark_results.csv")
TEST_JSON_PATH = os.path.join(ROOT, "data", "test_results.json")
HTML_OUT = os.path.join(ROOT, "reports", "complete_study_viva_guide.html")
PDF_OUT = os.path.join(ROOT, "presentation", "Case_Study_51_Complete_Viva_And_Code_Guide.pdf")
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
os.makedirs(os.path.dirname(PDF_OUT), exist_ok=True)


def load_data():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        bench_rows = list(csv.DictReader(f))
    with open(TEST_JSON_PATH, encoding="utf-8") as f:
        test_data = json.load(f)
    return bench_rows, test_data


def main():
    bench_rows, test_data = load_data()

    def find_b(ds, algo, rep):
        for r in bench_rows:
            if r["dataset"] == ds and r["algorithm"] == algo and r["representation"] == rep:
                return r
        return {
            "avg_runtime_us": "N/A",
            "median_runtime_us": "N/A",
            "avg_operations": "N/A",
            "avg_relaxations": "N/A",
            "graph_memory_bytes": "0",
            "auxiliary_bytes": "0",
            "edges": "0",
            "density": "0",
        }

    b_10_dl = find_b("V=10 Sparse", "Dijkstra", "Adjacency List")
    b_10_bf = find_b("V=10 Sparse", "Bellman-Ford", "Edge List")
    b_25_dl = find_b("V=25 Sparse", "Dijkstra", "Adjacency List")
    b_25_bf = find_b("V=25 Sparse", "Bellman-Ford", "Edge List")
    b_50_dl = find_b("V=50 Sparse", "Dijkstra", "Adjacency List")
    b_50_bf = find_b("V=50 Sparse", "Bellman-Ford", "Edge List")
    b_100_dl = find_b("V=100 Sparse", "Dijkstra", "Adjacency List")
    b_100_dm = find_b("V=100 Sparse", "Dijkstra", "Adjacency Matrix")
    b_100_bf = find_b("V=100 Sparse", "Bellman-Ford", "Edge List")
    b_250_dl = find_b("V=250 Sparse", "Dijkstra", "Adjacency List")
    b_250_dm = find_b("V=250 Sparse", "Dijkstra", "Adjacency Matrix")
    b_250_bf = find_b("V=250 Sparse", "Bellman-Ford", "Edge List")
    b_500_dl = find_b("V=500 Sparse", "Dijkstra", "Adjacency List")
    b_500_dm = find_b("V=500 Sparse", "Dijkstra", "Adjacency Matrix")
    b_500_bf = find_b("V=500 Sparse", "Bellman-Ford", "Edge List")
    b_1000_dl = find_b("V=1000 Sparse", "Dijkstra", "Adjacency List")
    b_1000_dm = find_b("V=1000 Sparse", "Dijkstra", "Adjacency Matrix")
    b_1000_bf = find_b("V=1000 Sparse", "Bellman-Ford", "Edge List")
    b_2000_dl = find_b("V=2000 Sparse", "Dijkstra", "Adjacency List")
    b_2000_bf = find_b("V=2000 Sparse", "Bellman-Ford", "Edge List")
    b_25d_dl = find_b("V=25 Dense", "Dijkstra", "Adjacency List")
    b_25d_dm = find_b("V=25 Dense", "Dijkstra", "Adjacency Matrix")
    b_25d_bf = find_b("V=25 Dense", "Bellman-Ford", "Edge List")
    b_500d_dl = find_b("V=500 Dense", "Dijkstra", "Adjacency List")
    b_500d_dm = find_b("V=500 Dense", "Dijkstra", "Adjacency Matrix")
    b_500d_bf = find_b("V=500 Dense", "Bellman-Ford", "Edge List")

    test_rows_html = "\n".join(
        f"<tr><td>{t['id']}</td><td><strong>{t['name']}</strong></td><td>{t['category']}</td>"
        f"<td>{t['input']}</td><td>{t['actual']}</td><td><span class='pill-pass'>{t['status']}</span></td></tr>"
        for t in test_data["tests"]
    )

    bench_keys = [
        ("V=10 Sparse", "Dijkstra", "Adjacency List"),
        ("V=10 Sparse", "Bellman-Ford", "Edge List"),
        ("V=25 Sparse", "Dijkstra", "Adjacency List"),
        ("V=25 Sparse", "Bellman-Ford", "Edge List"),
        ("V=100 Sparse", "Dijkstra", "Adjacency List"),
        ("V=100 Sparse", "Dijkstra", "Adjacency Matrix"),
        ("V=100 Sparse", "Bellman-Ford", "Edge List"),
        ("V=500 Sparse", "Dijkstra", "Adjacency List"),
        ("V=500 Sparse", "Dijkstra", "Adjacency Matrix"),
        ("V=500 Sparse", "Bellman-Ford", "Edge List"),
        ("V=1000 Sparse", "Dijkstra", "Adjacency List"),
        ("V=1000 Sparse", "Dijkstra", "Adjacency Matrix"),
        ("V=1000 Sparse", "Bellman-Ford", "Edge List"),
        ("V=2000 Sparse", "Dijkstra", "Adjacency List"),
        ("V=2000 Sparse", "Bellman-Ford", "Edge List"),
        ("V=25 Dense", "Dijkstra", "Adjacency List"),
        ("V=25 Dense", "Dijkstra", "Adjacency Matrix"),
        ("V=500 Dense", "Dijkstra", "Adjacency List"),
        ("V=500 Dense", "Dijkstra", "Adjacency Matrix"),
        ("V=500 Dense", "Bellman-Ford", "Edge List"),
    ]
    bench_html = "\n".join(
        f"<tr><td><strong>{ds}</strong></td><td>{find_b(ds, al, rep)['edges']}</td>"
        f"<td>{al}</td><td>{rep}</td>"
        f"<td class='mono'>{find_b(ds, al, rep)['avg_runtime_us']}</td>"
        f"<td class='mono'>{find_b(ds, al, rep)['median_runtime_us']}</td>"
        f"<td>{find_b(ds, al, rep)['avg_operations']}</td>"
        f"<td class='mono'>{int(find_b(ds, al, rep)['graph_memory_bytes']):,} B</td></tr>"
        for ds, al, rep in bench_keys
    )

    viva_20 = [
        ("Q1. Case Study No. 51 ka main problem statement kya hai?",
         "Ek urban road network (Navi Mumbai / Kharghar: 19 intersections, 38 roads) mein jab traffic congestion ya road closures ki wajah se travel times change hote hain, tab do junctions ke beech fastest route nikalna aur algorithms (Dijkstra vs Bellman-Ford) ko benchmark karke best approach recommend karna.",
         "O(1) problem framing"),
        ("Q2. Road network ko Weighted Mixed Graph kyun banaya?",
         "Intersections vertices (V) hain aur roads edges (E), jinke weights minutes mein travel time hain. Kyunki Kharghar mein one-way flyovers/underpasses (directed) aur two-way highways (undirected) dono hain, isliye mixed graph real road rules ko accurately model karta hai.",
         "V=19, E=38 (65 open directed edges)"),
        ("Q3. Dijkstra (Adjacency List + Binary Min-Heap) ki Time & Space Complexity kya hai?",
         "Time Complexity: <strong>O((V + E) log V)</strong> — har vertex max ek baar settle hota hai (V log V) aur har edge relaxation max ek heap push karti hai (E log V; kyunki E <= V^2, log E = O(log V)). Auxiliary Space: <strong>O(V + E)</strong> adjList_, dist[], parentIdx[], parentRoad[] aur heap ke liye.",
         "Time: O((V+E) log V) | Space: O(V+E)"),
        ("Q4. Dijkstra (Adjacency Matrix) ki Time & Space Complexity kya hai?",
         "Time Complexity: <strong>O(V^2)</strong> — har step mein O(V) loop se unvisited minimum vertex dhundhte hain aur O(V) matrix row scan karte hain. Space Complexity: <strong>O(V^2)</strong> kyunki V x V 2D table har possible pair ke liye cell banati hai, chahe road na ho.",
         "Time: O(V^2) | Space: O(V^2)"),
        ("Q5. Bellman-Ford Algorithm ki Time & Space Complexity kya hai?",
         "Worst-case Time Complexity: <strong>O(V &times; E)</strong> — up to (V - 1) passes mein har baar sabhi E directed edges relax hote hain (plus V-th pass O(E)). Early termination se practical runtime O(k &times; E) ho jata hai. Space Complexity: <strong>O(V + E)</strong> Edge List aur O(V) arrays ke liye.",
         "Time: O(V * E) | Space: O(V + E)"),
        ("Q6. Adjacency List vs Adjacency Matrix: Urban road maps par kaun better hai aur kyun?",
         "Adjacency List! Road networks sparse hote hain (Kharghar E=38; city maps E &approx; 2V–4V). V=1000 sparse par Matrix 24,024,000 bytes (~24 MB) aur 2,191.43 &mu;s leta hai, jabki List sirf 163,584 bytes (~164 KB, 146.9&times; kam RAM) aur 74.35 &mu;s (29.5&times; faster) leta hai.",
         "O(V+E) vs O(V^2)"),
        ("Q7. Teeno graph representations (List, Matrix, Edge List) code mein sync kaise rehte hain?",
         "<code>TrafficGraph::rebuildRepresentations()</code> (<code>src/traffic_engine.cpp:125</code>) jab bhi koi road close, reopen, update, add ya delete hoti hai tab <code>adjList_</code>, <code>adjMatrix_</code>, aur <code>directedEdges_</code> ko ek saath rebuild karta hai, aur Node.js backend SQLite DB ko sync karta hai.",
         "Rebuild time: O(V^2) with matrix / O(V+E) without"),
        ("Q8. Dijkstra negative edge weights par fail kyun hota hai, aur aapke code mein kya safeguard hai?",
         "Dijkstra greedy invariant par chalta hai: heap se pop hone wala vertex final mana jata hai. Agar baad mein negative edge mile toh already settled vertex ki cost kam ho sakti hai. Hamare code (<code>dijkstraAdjList</code> line 532) mein explicit pre-check hai jo <code>travelTime &lt; 0</code> milte hi path reject kar deta hai.",
         "Pre-check: O(E)"),
        ("Q9. Bellman-Ford mein V-1 passes hi kyun lagte hain?",
         "V vertices wale graph mein kisi bhi simple shortest path (without cycles) mein maximum V - 1 edges ho sakte hain. Har pass mein shortest path kam se kam ek aur edge aage settle hota hai, isliye V - 1 passes worst case ke liye sufficient hote hain.",
         "Max path edges = V - 1"),
        ("Q10. Bellman-Ford mein Early Termination aur Negative-Cycle Detection kaise kaam karta hai?",
         "Har pass mein <code>updated = false</code> flag rakhte hain; agar poora pass zero updates kare toh loop break ho jata hai. Uske baad V-th pass chalate hain: agar koi edge phir bhi relax ho toh cycle detect hoti hai, aur BFS se check karte hain ki destination <code>dst</code> us cycle se reachable hai ya nahi.",
         "V-th pass + BFS: O(V + E)"),
        ("Q11. Road closure ko delete ki jagah isClosed flag se kyun handle kiya?",
         "<code>closeRoad(roadId)</code> record delete nahi karta, sirf <code>isClosed = true</code> set karta hai. Rebuild ke waqt closed roads skip ho jati hain so shortest path automatically detour leta hai, aur baad mein <code>reopenRoad()</code> exact original name, lanes aur baseTime ke saath road wapas khol deta hai.",
         "Identity preserved"),
        ("Q12. Parallel (duplicate) roads hone par exact road kaise track hoti hai?",
         "Relaxation ke waqt hum sirf <code>parentIdx[v] = u</code> nahi, balki <code>parentRoad[v] = roadId</code> bhi store karte hain (<code>src/traffic_engine.cpp:571</code>). Isse Test #7 jaise duplicate roads (12.0m vs 4.5m) mein faster road ID exact reconstruct hoti hai.",
         "Space: O(V) for parentRoad[]"),
        ("Q13. V=19 Kharghar par Bellman-Ford (2.33 &mu;s) Dijkstra List (10.38 &mu;s) se fast kyun dikha?",
         "Chhote graph par hamara <code>directedEdges_</code> contiguous <code>std::vector</code> CPU L1 cache-friendly hai aur early termination 4–5 passes mein ruk jata hai, jabki Min-Heap mein push/pop pointer &amp; comparator overhead hota hai. Par scale badhne par (V=500 dense) Bellman-Ford 588.70 &mu;s (6.2&times; slower) ho jata hai.",
         "Cache locality vs Asymptotic scaling"),
        ("Q14. Dijkstra Min-Heap mein stale heap entries kya hoti hain aur unhe kaise handle kiya?",
         "C++ <code>std::priority_queue</code> decrease-key support nahi karta, isliye better distance milne par hum naya <code>(cand, v)</code> push karte hain. Pop karte waqt <code>if (top.dist &gt; dist[top.idx] + kEps) continue;</code> (line 562) purani stale entry ko O(1) mein skip kar deta hai.",
         "Lazy deletion in PQ"),
        ("Q15. Journey Duration aur Algorithm Execution Time mein kya farq hai?",
         "Journey duration gaadi ko road par lagne wala time hai (minutes internally, UI mein <code>0 hr 37 min</code>), jabki Algorithm Execution Time C++ code ke route compute karne ka CPU time hai (<code>std::chrono::steady_clock</code> se microseconds <code>&mu;s</code> mein).",
         "Commuter time (min) vs CPU time (&mu;s)"),
        ("Q16. Kaunsi conditions route ko infeasible (unreachable / undefined) banati hain?",
         "1) Disconnected component, 2) One-way road reverse direction mein blocked, 3) Connecting roads closed (<code>isClosed=true</code>), 4) Invalid vertex ID ya empty graph, 5) Dijkstra par negative weight (Rejected), 6) Reachable negative cycle affecting <code>dst</code> (Undefined).",
         "6 safeguard states"),
        ("Q17. Website ka Frontend, Backend (Node.js), SQLite aur C++ Engine aapas mein kaise baat karte hain?",
         "User browser se REST API call (<code>POST /api/route</code>) Node.js (<code>backend/server.js</code>) ko bhejta hai. Node child process mein <code>./bin/traffic_cli --worker</code> ko JSON-lines stdin/stdout IPC se call karta hai, C++ shortest path return karta hai, aur SQLite history/state persist karta hai.",
         "Zero duplicate JS algorithm logic"),
        ("Q18. Benchmarks run karne se pehle aapne correctness kaise verify ki?",
         "Humne <code>tests/test_suite.cpp</code> mein 18 deterministic C++ tests run kiye — empty graph, single node, disconnected, one-way, parallel edges, zero weights, closure/reopen, negative weight rejection, negative cycle BFS, aur V=1000 chain — sabhi 18/18 PASS hone ke baad hi timings record kiye.",
         "18 / 18 PASS before timing"),
        ("Q19. Benchmarks ko fair aur reproducible kaise banaya?",
         "Fixed seed <code>2026051</code>, <code>g++ -O2</code> optimization, graph generation time ko algorithm runtime se alag rakha, 1 warm-up + 5 measured runs liye, aur average + median microseconds, operations count, aur memory bytes CSV mein save kiye.",
         "38 benchmark configs"),
        ("Q20. Is model ki limitations kya hain aur aapka final recommendation kya hai?",
         "Limitations: Weights static simulated minutes hain (live GPS nahi), traffic lights sirf visual simulation hain, aur Matrix O(V^2) memory ki wajah se V&gt;1000 par scale nahi karti. Recommendation: Urban routing ke liye <strong>Dijkstra (Adjacency List + Min-Heap)</strong> primary engine + <strong>Edge List</strong> updates ke liye.",
         "Final Verdict: Dijkstra Adj List"),
    ]

    def render_qa_page(items):
        return "\n".join(
            f"""<div class='qa-card'>
              <div class='qa-head'><span class='qa-q'>{q}</span><span class='qa-tag'>{tag}</span></div>
              <div class='qa-a'>{a}</div>
            </div>"""
            for q, a, tag in items
        )

    qa_p1 = render_qa_page(viva_20[0:5])
    qa_p2 = render_qa_page(viva_20[5:10])
    qa_p3 = render_qa_page(viva_20[10:15])
    qa_p4 = render_qa_page(viva_20[15:20])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Case Study 51 — Complete DSA Code, Analysis &amp; Viva Guide</title>
<style>
  @page {{
    size: A4;
    margin: 12mm 13mm 14mm 13mm;
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-size: 8.2pt;
      color: #238689;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    @bottom-left {{
      content: "Case Study No. 51 • Real-Time Traffic Congestion Analyzer (Navi Mumbai / Kharghar)";
      font-size: 8.2pt;
      color: #456669;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #022225;
    background: #ffffff;
    font-size: 9.2pt;
    line-height: 1.44;
    margin: 0;
  }}
  .hero {{
    background: #022225;
    color: #F2FFF6;
    padding: 18px 20px;
    border-radius: 10px;
    border-bottom: 5px solid #25C5E9;
    margin-bottom: 12px;
  }}
  .hero .tag {{
    display: inline-block;
    background: #25C5E9;
    color: #022225;
    font-weight: 800;
    font-size: 8pt;
    padding: 2px 10px;
    border-radius: 999px;
    margin-bottom: 6px;
  }}
  .hero h1 {{ margin: 0 0 4px; font-size: 16.5pt; color: #F2FFF6; }}
  .hero p {{ margin: 0; color: #CAFFDE; font-size: 9.4pt; }}
  .sec-title {{
    background: #CAFFDE;
    color: #022225;
    border-left: 5px solid #238689;
    padding: 6px 11px;
    font-size: 11.2pt;
    font-weight: 800;
    margin: 10px 0 8px;
    border-radius: 0 7px 7px 0;
    page-break-after: avoid;
  }}
  h3 {{
    color: #238689;
    font-size: 10pt;
    margin: 8px 0 4px;
    page-break-after: avoid;
  }}
  p {{ margin: 4px 0 6px; }}
  ul, ol {{ margin: 4px 0 6px; padding-left: 18px; }}
  li {{ margin-bottom: 2.5px; }}
  code {{
    font-family: ui-monospace, Menlo, Consolas, monospace;
    background: #eaf9f0;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.2pt;
    color: #022225;
  }}
  .box {{
    background: #F2FFF6;
    border: 1px solid #8fd4b0;
    border-left: 4px solid #238689;
    border-radius: 7px;
    padding: 8px 11px;
    margin: 7px 0;
    page-break-inside: avoid;
  }}
  .box-warn {{
    background: #fffbeb;
    border: 1px solid #fcd34d;
    border-left: 4px solid #f59e0b;
    border-radius: 7px;
    padding: 8px 11px;
    margin: 7px 0;
    page-break-inside: avoid;
  }}
  .code-box {{
    background: #022225;
    color: #F2FFF6;
    border-radius: 7px;
    padding: 8px 11px;
    font-family: ui-monospace, Menlo, Consolas, monospace;
    font-size: 7.7pt;
    line-height: 1.38;
    white-space: pre-wrap;
    margin: 6px 0;
    border-left: 4px solid #25C5E9;
    page-break-inside: avoid;
  }}
  .code-head {{
    font-size: 7.6pt;
    font-weight: 700;
    color: #25C5E9;
    margin-bottom: 3px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  }}
  .grid-2 {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
    margin: 6px 0;
  }}
  .grid-3 {{
    display: grid;
    grid-template-columns: 1fr 1fr 1fr;
    gap: 8px;
    margin: 6px 0;
  }}
  .kpi {{
    background: #CAFFDE;
    border: 1px solid #8fd4b0;
    border-radius: 7px;
    padding: 7px 9px;
  }}
  .kpi .k {{ font-size: 7.4pt; font-weight: 700; color: #238689; text-transform: uppercase; }}
  .kpi .v {{ font-size: 11.5pt; font-weight: 800; color: #022225; margin-top: 1px; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.6pt;
    margin: 6px 0 9px;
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
    vertical-align: top;
  }}
  tr:nth-child(even) {{ background: #F2FFF6; }}
  .mono {{ font-family: ui-monospace, Menlo, monospace; font-size: 7.5pt; }}
  .pill-pass {{
    background: #dcfce7;
    color: #14532d;
    font-weight: 700;
    padding: 1px 5px;
    border-radius: 999px;
    font-size: 7pt;
  }}
  .shot-card {{
    border: 1px solid #8fd4b0;
    border-radius: 8px;
    padding: 6px 8px;
    background: #F2FFF6;
    margin: 5px 0;
    page-break-inside: avoid;
  }}
  .shot-card img {{
    width: auto;
    max-width: 100%;
    max-height: 245px;
    margin: 0 auto;
    border-radius: 5px;
    border: 1px solid #238689;
    display: block;
  }}
  .shot-card.tall img {{
    max-height: 285px;
  }}
  .shot-card.compact img {{
    max-height: 195px;
  }}
  .shot-card.mini img {{
    max-height: 165px;
  }}
  table.compact-table {{
    font-size: 6.9pt;
    margin: 4px 0 6px;
  }}
  table.compact-table th, table.compact-table td {{
    padding: 2.5px 5px;
  }}
  .shot-cap {{
    margin-top: 5px;
    font-size: 8.3pt;
    color: #022225;
  }}
  .chart-box {{
    border: 1px solid #bde8ce;
    border-radius: 7px;
    padding: 6px;
    background: #ffffff;
    page-break-inside: avoid;
  }}
  .chart-box img {{ width: 100%; height: auto; display: block; }}
  .chart-cap {{ font-size: 7.8pt; color: #36595c; margin-top: 4px; }}
  .qa-card {{
    background: #F2FFF6;
    border: 1px solid #bde8ce;
    border-left: 4px solid #25C5E9;
    border-radius: 7px;
    padding: 7px 10px;
    margin-bottom: 7px;
    page-break-inside: avoid;
  }}
  .qa-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
  }}
  .qa-q {{ font-weight: 700; color: #022225; font-size: 9pt; }}
  .qa-tag {{
    background: #022225;
    color: #25C5E9;
    font-family: ui-monospace, Menlo, monospace;
    font-size: 7pt;
    padding: 1px 6px;
    border-radius: 999px;
    white-space: nowrap;
  }}
  .qa-a {{ color: #093539; font-size: 8.5pt; margin-top: 3px; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>

  <!-- ==================== PAGE 1: COVER + SHORT PS ==================== -->
  <div class="hero">
    <span class="tag">CASE STUDY NO. 51 • COMPLETE CODE, CASE TASKS &amp; VIVA GUIDE</span>
    <h1>Real-Time Traffic Congestion Analyzer</h1>
    <p>Graph Algorithms, Weighted Graphs &amp; Shortest Paths • Navi Mumbai / Kharghar Road Network</p>
  </div>

  <div class="sec-title">1. Problem Statement (Short &amp; Easy Explanation)</div>
  <div class="box">
    <strong>Problem Kya Hai?</strong> Navi Mumbai / Kharghar jaise busy city network mein road travel times traffic jam, rush-hour ya Metro road closures ki wajah se badalte rehte hain. Hume ek aisa system banana hai jo:
    <ol>
      <li>City ko <strong>Weighted Mixed Graph</strong> (Intersections = Vertices, Roads = Edges with travel time in minutes) ke roop mein model kare.</li>
      <li>Do intersections ke beech <strong>fastest (minimum travel-time) route</strong> nikaale using <strong>Dijkstra</strong> &amp; <strong>Bellman-Ford</strong>.</li>
      <li>Road closure, traffic spike, one-way flyover, aur negative-weight edge cases ko safely handle kare.</li>
      <li>Multiple graph representations (<strong>Adjacency List, Matrix, Edge List</strong>) ko 10–2,000 vertices par benchmark karke <strong>evidence-based algorithm recommend</strong> kare.</li>
    </ol>
  </div>

  <div class="grid-3">
    <div class="kpi"><div class="k">Kharghar Network</div><div class="v">19 V / 38 E</div></div>
    <div class="kpi"><div class="k">Automated Tests</div><div class="v">{test_data['passed']} / {test_data['total']} PASS</div></div>
    <div class="kpi"><div class="k">Benchmarks Measured</div><div class="v">{len(bench_rows)} Configs</div></div>
  </div>

  <h3>System End-to-End Flow (How Everything Connects)</h3>
  <div class="box" style="text-align:center;">
    <svg viewBox="0 0 760 128" width="100%" xmlns="http://www.w3.org/2000/svg">
      <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L9 5 L0 9z" fill="#022225"/></marker></defs>
      <rect x="8" y="20" width="135" height="52" rx="7" fill="#CAFFDE" stroke="#238689" stroke-width="1.5"/>
      <text x="75" y="42" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">1. Browser UI</text>
      <text x="75" y="56" text-anchor="middle" font-size="8" fill="#022225">frontend/map.js + app.js</text>

      <line x1="143" y1="46" x2="173" y2="46" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="173" y="20" width="142" height="52" rx="7" fill="#ffffff" stroke="#238689" stroke-width="1.5"/>
      <text x="244" y="42" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">2. Node.js Server</text>
      <text x="244" y="56" text-anchor="middle" font-size="8" fill="#022225">backend/server.js :3051</text>

      <line x1="315" y1="46" x2="345" y2="46" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="345" y="20" width="160" height="52" rx="7" fill="#022225"/>
      <text x="425" y="42" text-anchor="middle" font-size="10" font-weight="700" fill="#F2FFF6">3. C++17 DSA Engine</text>
      <text x="425" y="56" text-anchor="middle" font-size="8" fill="#CAFFDE">traffic_engine.cpp (--worker)</text>

      <line x1="505" y1="46" x2="535" y2="46" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="535" y="20" width="215" height="52" rx="7" fill="#25C5E9" stroke="#022225" stroke-width="1.3"/>
      <text x="642" y="42" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">4. Output + SQLite Persist</text>
      <text x="642" y="56" text-anchor="middle" font-size="8" fill="#022225">hr/min/sec route + activity_log</text>

      <text x="380" y="102" text-anchor="middle" font-size="8.7" font-weight="700" fill="#238689">Important Rule: JS koi fake path nahi banata — har route, test aur benchmark real C++17 engine chalata hai!</text>
    </svg>
  </div>

  <div class="box-warn">
    <strong>Quick Note on Units &amp; Disclaimer:</strong> Road weights internally <strong>minutes</strong> (<code>double</code>) mein store hote hain aur UI mein <code>hr / min / sec</code> format mein dikhte hain (e.g., <code>37 min = 0 hr 37 min</code>). Algorithm speed <strong>microseconds (&mu;s)</strong> mein measure hoti hai. Kharghar weights simulated academic values hain, live GPS feed nahi.
  </div>

  <!-- ==================== PAGE 2: TOPIC 1 & TOPIC 2 ==================== -->
  <div class="page-break"></div>
  <div class="sec-title">2. Important DSA Topics in Your Code (With Examples &amp; Code Locations)</div>

  <h3>Topic A: Weighted Mixed Graph (Vertices + Directed/Undirected Edges)</h3>
  <p>
    <strong>Easy Concept:</strong> City ke junctions (<em>Ghansoli, Kharghar Stn, Utsav Chowk, Panvel</em>) <strong>Vertices (V)</strong> hain. Sadkein <strong>Edges (E)</strong> hain jinka <strong>weight = travelTime (minutes)</strong> hai. One-way flyovers (<code>directed = true</code>) sirf <code>u &rarr; v</code> chalte hain; two-way roads (<code>directed = false</code>) dono taraf <code>u &harr; v</code> chalte hain.
  </p>
  <div class="grid-2">
    <div class="box">
      <strong>Chhota Example (Kharghar):</strong><br/>
      &bull; Road #15: <code>Kharghar Stn (6) &rarr; Utsav Chowk (10)</code> = <strong>4.5 min</strong> (1-way Underpass). Ulta <code>10 &rarr; 6</code> allowed nahi!<br/>
      &bull; Road #8: <code>CBD Belapur (5) &harr; Kharghar Stn (6)</code> = <strong>8.5 min</strong> (2-way Highway).
    </div>
    <div class="code-box"><div class="code-head">Where in Code: src/traffic_engine.hpp (lines 9–36)</div>struct Intersection {{ int id; string name; double x, y; ... }};
struct RoadEdge {{
  int id; string name; int u, v;
  double baseTime, travelTime;
  bool directed;   // true = 1-way, false = 2-way
  bool isClosed;   // true = blocked without deleting
}};</div>
  </div>

  <h3>Topic B: 3 Graph Representations (Adjacency List vs Matrix vs Edge List)</h3>
  <p>
    <strong>Easy Concept:</strong> Same graph ko hum 3 alag-alag memory layouts mein store karte hain taaki compare kar sakein ki urban road network ke liye kaun best hai:
  </p>
  <table>
    <thead>
      <tr><th>Representation</th><th>Kya Store Karta Hai?</th><th>Kharghar Memory (V=19)</th><th>V=1000 Sparse Mem</th><th>Space</th><th>Used By</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Adjacency List</strong></td><td>Har vertex ke sirf connected neighbors</td><td class="mono">2,016 B</td><td class="mono">163,584 B (~164 KB)</td><td class="mono">O(V + E)</td><td>Dijkstra (Min-Heap)</td></tr>
      <tr><td><strong>Adjacency Matrix</strong></td><td>V &times; V 2D table (0..18 &times; 0..18)</td><td class="mono">9,120 B</td><td class="mono">24,024,000 B (~24 MB)</td><td class="mono">O(V&sup2;)</td><td>Dijkstra (Matrix)</td></tr>
      <tr><td><strong>Edge List</strong></td><td>Saare open directed edges ki flat list</td><td class="mono">5,816 B</td><td class="mono">497,984 B (~498 KB)</td><td class="mono">O(V + E)</td><td>Bellman-Ford &amp; Updates</td></tr>
    </tbody>
  </table>

  <div class="code-box"><div class="code-head">Where in Code: src/traffic_engine.cpp — rebuildRepresentations() (lines 136–175)</div>adjList_.assign(n, {{}}); directedEdges_.clear();
if (enableMatrix_) adjMatrix_.assign(n, std::vector&lt;MatrixCell&gt;(n));
for (const auto&amp; r : roads_) {{
  if (r.isClosed) continue; // Closed roads skipped cleanly!
  adjList_[uIdx].push_back({{vIdx, r.id, r.travelTime, r.directed}});
  directedEdges_.push_back({{uIdx, vIdx, r.id, r.travelTime}});
  if (enableMatrix_) adjMatrix_[uIdx][vIdx] = {{true, r.travelTime, r.id}};
  if (!r.directed &amp;&amp; uIdx != vIdx) {{ /* add reverse edge vIdx -&gt; uIdx */ }}
}}</div>

  <div class="shot-card compact">
    <img src="../reports/screenshots/04_algorithms_comparison.png" alt="Algorithms and Graph Representations" />
    <div class="shot-cap"><strong>Screenshot Proof (Page 4 — Algorithms &amp; Graph Structures):</strong> Live Kharghar comparison table (10.38 &mu;s List vs 12.71 &mu;s Matrix vs 2.33 &mu;s Bellman-Ford) aur neeche teeno synchronized structures ki exact byte size (2,016 B / 9,120 B / 5,816 B).</div>
  </div>

  <!-- ==================== PAGE 3: TOPIC 3 DIJKSTRA ==================== -->
  <div class="page-break"></div>
  <h3>Topic C: Dijkstra's Algorithm (Binary Min-Heap + Adjacency List vs Matrix)</h3>
  <p>
    <strong>Easy Concept:</strong> Dijkstra ek <strong>greedy</strong> shortest-path algorithm hai jo non-negative weights (<code>w &ge; 0</code>) par kaam karta hai. Source se <code>dist[src]=0</code> rakh kar har step par Min-Heap (Priority Queue) se sabse kareebi junction pop karta hai aur uske neighbors ko <em>relax</em> (better path check) karta hai.
  </p>

  <div class="grid-2">
    <div class="box">
      <strong>Chhota Hand-Worked Example (Kharghar):</strong><br/>
      Suppose 3 junctions hain: <strong>Belapur (5)</strong>, <strong>Hiranandani (8)</strong>, <strong>Kharghar Stn (6)</strong>.<br/>
      Edges: <code>5&rarr;6 (8.5m)</code>, <code>5&rarr;8 (5.0m)</code>, <code>8&rarr;6 (4.5m)</code>.<br/>
      1. Start: <code>dist[5]=0</code>, PQ = <code>[(0, 5)]</code>.<br/>
      2. Pop <code>5</code>: relax <code>8</code> to <code>5.0</code>, relax <code>6</code> to <code>8.5</code>. PQ = <code>[(5.0, 8), (8.5, 6)]</code>.<br/>
      3. Pop <code>8</code> (min=5.0): check <code>5.0 + 4.5 = 9.5</code>. Kya <code>9.5 &lt; 8.5</code>? Nahi! So <code>dist[6]</code> remains <code>8.5</code>.<br/>
      4. Pop <code>6</code>: destination reached! Shortest = <strong>8.5 min (0 hr 08 min 30 sec)</strong>.
    </div>
    <div class="box">
      <strong>Matrix Variant vs List Variant:</strong><br/>
      &bull; <strong>Adjacency List (<code>dijkstraAdjList</code>):</strong> <code>std::priority_queue</code> se <code>O(log V)</code> mein min node nikalta hai aur sirf connected roads check karta hai &rarr; <strong>O((V+E) log V)</strong>.<br/>
      &bull; <strong>Adjacency Matrix (<code>dijkstraAdjMatrix</code>):</strong> Har step mein <code>for (i=0..V-1)</code> loop se min node dhundhta hai aur poori row scan karta hai &rarr; <strong>O(V&sup2;)</strong>.<br/>
      &bull; <strong>Safeguard:</strong> Agar kisi open road par <code>travelTime &lt; 0</code> ho, toh Dijkstra run karne se pehle hi <code>Rejected</code> return karta hai!
    </div>
  </div>

  <div class="code-box"><div class="code-head">Where in Code: src/traffic_engine.cpp — dijkstraAdjList() (lines 532–577)</div>// 1. Safeguard: reject negative edge weights before running greedy relaxation
for (const auto&amp; r : roads_) {{
  if (!r.isClosed &amp;&amp; r.travelTime &lt; 0.0) {{
    res.negativeWeightDetected = true;
    res.formattedDuration = "Rejected";
    return res;
  }}
}}
// 2. Min-Heap Initialization
std::priority_queue&lt;HeapNode, std::vector&lt;HeapNode&gt;, std::greater&lt;HeapNode&gt;&gt; pq;
dist[srcIdx] = 0.0; pq.push({{0.0, srcIdx}});

// 3. Greedy Settlement + Relaxation
while (!pq.empty()) {{
  HeapNode top = pq.top(); pq.pop();
  if (top.dist &gt; dist[top.idx] + kEps) continue; // skip stale heap entry
  if (top.idx == dstIdx) break;                  // target settled!
  for (const auto&amp; e : adjList_[top.idx]) {{
    double cand = dist[top.idx] + e.weight;
    if (cand + kEps &lt; dist[e.toIdx]) {{
      dist[e.toIdx] = cand;
      parentIdx[e.toIdx] = top.idx;
      parentRoad[e.toIdx] = e.roadId;
      pq.push({{cand, e.toIdx}});
    }}
  }}
}}</div>

  <div class="shot-card compact">
    <img src="../reports/screenshots/02_map_route.png" alt="Dijkstra Shortest Route on Kharghar Map" />
    <div class="shot-cap"><strong>Screenshot Proof (Page 2 — Road Map &amp; Route Finder):</strong> Ghansoli [0] se Panvel [18] tak Dijkstra (Adjacency List) ne <code>8.08 &mu;s</code> aur 21 relaxations (107 ops) mein <strong>0 hr 37 min</strong> route nikaala: Ghansoli &rarr; Sector 12 &rarr; Utsav Chowk &rarr; Kalamboli &rarr; Panvel (Sky Aqua highlight).</div>
  </div>

  <!-- ==================== PAGE 4: TOPIC 4 BELLMAN-FORD ==================== -->
  <div class="page-break"></div>
  <h3>Topic D: Bellman-Ford Algorithm (Edge List + Early Stop + Negative Cycle BFS)</h3>
  <p>
    <strong>Easy Concept:</strong> Bellman-Ford greedy nahi hai — yeh up to <code>V - 1</code> passes mein <strong>saare edges</strong> (<code>directedEdges_</code>) ko baar-baar relax karta hai. Iska fayda: yeh <strong>negative weights par bhi sahi chalta hai</strong> aur <strong>V-th pass</strong> mein <strong>negative cycle</strong> pakad sakta hai!
  </p>

  <div class="grid-2">
    <div class="box">
      <strong>Hand-Worked Example 1 (Negative Edge, Valid Path):</strong><br/>
      Edges: <code>0&rarr;1 (5)</code>, <code>0&rarr;2 (6)</code>, <code>2&rarr;1 (-3)</code>, <code>1&rarr;3 (2)</code>. Query: <code>0 &rarr; 3</code>.<br/>
      &bull; Init: <code>dist = [0, &infin;, &infin;, &infin;]</code><br/>
      &bull; <strong>Pass 1:</strong> <code>0&rarr;1</code> sets <code>dist[1]=5</code>; <code>0&rarr;2</code> sets <code>dist[2]=6</code>; <code>2&rarr;1</code> gives <code>6+(-3)=3 &lt; 5</code> so <code>dist[1]=3</code>; <code>1&rarr;3</code> sets <code>dist[3]=3+2=5</code>.<br/>
      &bull; <strong>Pass 2:</strong> Koi edge improve nahi hui (<code>updated=false</code>) &rarr; <strong>Early Stop!</strong><br/>
      &bull; Result: <code>0&rarr;2&rarr;1&rarr;3</code> = <strong>5.0 min</strong> (Dijkstra is input ko reject kar deta hai!).
    </div>
    <div class="box-warn">
      <strong>Hand-Worked Example 2 (Reachable Negative Cycle):</strong><br/>
      Edges: <code>0&rarr;1 (4)</code>, <code>1&rarr;2 (-3)</code>, <code>2&rarr;1 (-2)</code>, <code>2&rarr;3 (3)</code>. Query: <code>0 &rarr; 3</code>.<br/>
      &bull; Cycle <code>1 &rarr; 2 &rarr; 1</code> ka total sum <code>-3 + (-2) = -5 &lt; 0</code> hai.<br/>
      &bull; Har baar cycle ghumne par cost aur ghatti jaati hai (<code>-&infin;</code>).<br/>
      &bull; <strong>V-th Pass</strong> mein edge still relax hoti hai &rarr; BFS marks <code>1, 2, 3</code> as affected &rarr; output = <strong>"Undefined (Negative Cycle)"</strong>.
    </div>
  </div>

  <div class="code-box"><div class="code-head">Where in Code: src/traffic_engine.cpp — bellmanFord() (lines 707–763)</div>// 1. Up to V-1 relaxation passes with Early Termination
for (int pass = 1; pass &lt;= n - 1; ++pass) {{
  bool updated = false;
  for (const auto&amp; e : directedEdges_) {{
    if (!std::isfinite(dist[e.uIdx])) continue;
    double cand = dist[e.uIdx] + e.weight;
    if (cand + kEps &lt; dist[e.vIdx]) {{
      dist[e.vIdx] = cand; parentIdx[e.vIdx] = e.uIdx; parentRoad[e.vIdx] = e.roadId;
      updated = true;
    }}
  }}
  if (!updated) break; // Early termination saves useless passes!
}}
// 2. V-th pass + BFS propagation to check if destination is affected by negative cycle
for (const auto&amp; e : directedEdges_) {{
  if (std::isfinite(dist[e.uIdx]) &amp;&amp; dist[e.uIdx] + e.weight + kEps &lt; dist[e.vIdx]) {{
    res.negativeCycleDetected = true;
    inCycleReach[e.vIdx] = true; bfsQ.push(e.vIdx);
  }}
}}
while (!bfsQ.empty()) {{ /* BFS over adjList_ to mark all reachable nodes */ }}
if (inCycleReach[dstIdx]) {{ res.formattedDuration = "Undefined (Negative Cycle)"; return res; }}</div>

  <div class="box">
    <strong>Why BFS After V-th Pass?</strong> Agar kisi graph ke ek kone mein negative cycle ho par woh <code>dst</code> tak pahuch hi na sakti ho, toh <code>dst</code> ka shortest path valid ho sakta hai. Isliye hamara BFS check karta hai ki cycle se <code>dst</code> actually affected hai ya nahi — yeh production-grade safeguard hai (Test #14 mein verified).
  </div>

  <!-- ==================== PAGE 5: TOPIC 5 DYNAMIC UPDATES & PATH RECON ==================== -->
  <div class="page-break"></div>
  <h3>Topic E: Path Reconstruction &amp; Dynamic Road Closures / Congestion Updates</h3>
  <p>
    <strong>Easy Concept:</strong> Sirf minimum minutes batana kaafi nahi — commuter ko exact sadkon ke naam aur order chahiye. Iske liye har relaxation par hum <strong>Parent Vertex (<code>parentIdx[v]</code>)</strong> aur <strong>Parent Road ID (<code>parentRoad[v]</code>)</strong> store karte hain. Jab koi road close ya update hoti hai, toh graph rebuild hokar turant detour route nikalta hai.
  </p>

  <div class="grid-2">
    <div class="box">
      <strong>Road Closure Example (Test #16 &amp; #10):</strong><br/>
      &bull; Normal: <code>Kharghar Stn (6) &rarr; Utsav Chowk (10)</code> via Road #15 (Utsav Chowk Underpass) = <strong>4.5 min</strong>.<br/>
      &bull; Agar Road #15 <strong>Close</strong> kar dein (<code>isClosed = true</code>) ya congestion 25 min kar dein:<br/>
      &bull; Engine rebuilds graph skipping Road #15 &rarr; Detour: <code>6 &rarr; 8 (Hiranandani) &rarr; 9 (Sector 7) &rarr; 10 (Utsav Chowk)</code> = <strong>12.0 min</strong>!<br/>
      &bull; <code>reopenRoad(15)</code> wapas <strong>4.5 min</strong> restore kar deta hai!
    </div>
    <div class="code-box"><div class="code-head">Where in Code: src/traffic_engine.cpp (lines 254–288)</div>bool TrafficGraph::updateRoadWeight(int roadId, double newTravelTime, ...) {{
  auto it = roadIdToPos_.find(roadId);
  roads_[it-&gt;second].travelTime = newTravelTime;
  rebuildRepresentations(); // syncs List, Matrix, EdgeList
  return true;
}}
bool TrafficGraph::closeRoad(int roadId, ...) {{
  roads_[it-&gt;second].isClosed = true; // Record NOT deleted!
  rebuildRepresentations();
  return true;
}}
bool TrafficGraph::reopenRoad(int roadId, ...) {{
  roads_[it-&gt;second].isClosed = false;
  rebuildRepresentations();
  return true;
}}</div>
  </div>

  <div class="shot-card">
    <img src="../reports/screenshots/03_traffic_management.png" alt="Traffic and Road Management Screen" />
    <div class="shot-cap"><strong>Screenshot Proof (Page 3 — Traffic &amp; Road Management):</strong> Yahan user kisi road ka travel time presets (1.0&times; Free, 1.45&times; Moderate, 1.9&times; Heavy, 2.6&times; Severe) se badal sakta hai, Close/Reopen kar sakta hai, ya nayi road add/remove kar sakta hai — sab turant C++ aur SQLite mein sync hota hai.</div>
  </div>

  <!-- ==================== PAGE 6: TOPIC 6 FULL STACK CODE MAP ==================== -->
  <div class="page-break"></div>
  <h3>Topic F: Full-Stack Architecture &amp; Where Each Component Lives in Code</h3>
  <p>
    Viva mein agar examiner pooche <em>"Aapne C++ ka code website se kaise joda?"</em> toh yeh table exact file, function aur mechanism batati hai:
  </p>

  <table>
    <thead>
      <tr><th>Layer</th><th>File Path</th><th>Key Classes / Functions</th><th>What It Does</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Network Dataset</strong></td><td class="mono">data/kharghar_network.json</td><td>19 intersections, 38 roads</td><td>Authoritative Navi Mumbai / Kharghar model (1-way + 2-way roads, coordinates, baseTime, travelTime).</td></tr>
      <tr><td><strong>C++ Header</strong></td><td class="mono">src/traffic_engine.hpp</td><td><code>TrafficGraph</code>, <code>PathResult</code>, <code>MemoryStats</code></td><td>Declares synchronized <code>adjList_</code>, <code>adjMatrix_</code>, <code>directedEdges_</code>, and algorithm methods.</td></tr>
      <tr><td><strong>C++ Core Engine</strong></td><td class="mono">src/traffic_engine.cpp</td><td><code>dijkstraAdjList()</code>, <code>dijkstraAdjMatrix()</code>, <code>bellmanFord()</code>, <code>runBenchmarkSuite()</code></td><td>All shortest-path math, negative-weight guard, cycle BFS, duration formatter, and <code>std::chrono</code> benchmarks.</td></tr>
      <tr><td><strong>CLI &amp; Worker</strong></td><td class="mono">src/main_cli.cpp</td><td><code>--interactive</code>, <code>--compare</code>, <code>--worker</code></td><td>Runs standalone CLI menu OR stays alive as JSON-lines stdin/stdout worker for Node.js.</td></tr>
      <tr><td><strong>Node.js Backend</strong></td><td class="mono">backend/server.js</td><td><code>CppWorker</code>, <code>syncDbFromWorkerData()</code>, <code>computeDashboardMetrics()</code></td><td>HTTP server on port <code>3051</code>; validates API inputs, calls C++ worker, persists state &amp; logs in SQLite.</td></tr>
      <tr><td><strong>SQLite Database</strong></td><td class="mono">data/traffic_network.db</td><td><code>intersections</code>, <code>roads</code>, <code>activity_log</code>, <code>route_history</code></td><td>Server restart hone par bhi updated road weights, closures, aur recent logs safe rakhta hai.</td></tr>
      <tr><td><strong>Interactive Map</strong></td><td class="mono">frontend/map.js</td><td><code>KhargharMap</code>, <code>formatDurationMinutes()</code></td><td>SVG map render karta hai (pan/zoom, signal cycles, 1-way arrows, Sky Aqua route highlight).</td></tr>
      <tr><td><strong>Frontend Logic</strong></td><td class="mono">frontend/app.js</td><td><code>calculateRoute()</code>, <code>runComparison()</code>, <code>renderBenchmarks()</code></td><td>5 sections control karta hai, APIs call karta hai, live Data Structure Inspector aur charts dikhata hai.</td></tr>
      <tr><td><strong>Tests &amp; Scripts</strong></td><td class="mono">tests/test_suite.cpp<br/>tests/integration_test.mjs</td><td>18 C++ edge tests + 8 API tests</td><td>Correctness verify karta hai before benchmarking; <code>scripts/generate_charts.py</code> plots 4 PNG charts.</td></tr>
    </tbody>
  </table>

  <div class="code-box"><div class="code-head">How Node.js Calls C++ Engine (IPC): backend/server.js (CppWorker) &amp; src/main_cli.cpp (--worker)</div>// backend/server.js spawns: ./bin/traffic_cli --worker
// When user clicks "Calculate Route", Node sends 1 JSON line to C++ stdin:
{{"cmd":"route","src":0,"dst":18,"algo":"dijkstra"}}
// C++ computes shortest path in ~8 us and writes 1 JSON line back to stdout:
{{"ok":true,"result":{{"algorithm":"Dijkstra","totalMinutes":37.0,"formattedDuration":"0 hr 37 min","executionTimeUs":8.08,"pathIds":[0,11,10,17,18],...}}}}</div>

  <div class="box">
    <strong>Quick CLI Verification Commands (Agar Terminal Demo Maangein):</strong><br/>
    &bull; <code>make all &amp;&amp; make test</code> &rarr; C++ compile + 18/18 edge-case tests.<br/>
    &bull; <code>./bin/traffic_cli --compare 0 18</code> &rarr; Ghansoli to Panvel across all 3 algorithms.<br/>
    &bull; <code>./bin/traffic_cli --interactive</code> &rarr; Menu-driven terminal experiment (inspect, route, update, close, benchmark).
  </div>

  <!-- ==================== PAGE 7: CASE QUESTIONS TASK 1 ==================== -->
  <div class="page-break"></div>
  <div class="sec-title">3. Case Questions &amp; Tasks — Complete Academic Specification</div>

  <h3>Task 1A: Input Format, Output Format, Assumptions, Constraints &amp; Success Criteria</h3>
  <div class="grid-2">
    <div class="box">
      <strong>Input Format:</strong><br/>
      1. <strong>Graph JSON / SQLite:</strong> <code>intersections[]</code> (id, name, coords, signalCycleSec) &amp; <code>roads[]</code> (id, u, v, baseTime, travelTime, directed, isClosed).<br/>
      2. <strong>Route Query:</strong> <code>(sourceId, destinationId, algo)</code> where <code>algo &isin; {{dijkstra, matrix, bellman}}</code>.<br/>
      3. <strong>Dynamic Update:</strong> <code>(roadId, newTravelTime)</code>, <code>close</code>, <code>reopen</code>, <code>add</code>, <code>delete</code>.<br/><br/>
      <strong>Output Format:</strong><br/>
      1. <strong>Valid Route:</strong> <code>totalMinutes</code>, <code>formattedDuration</code> (<code>hr/min/sec</code>), <code>pathIds[]</code>, <code>segments[]</code>, <code>executionTimeUs</code>, <code>relaxations</code>, <code>operations</code>, <code>auxiliaryBytes</code>.<br/>
      2. <strong>Safeguard States:</strong> <code>"Unreachable"</code>, <code>"Rejected"</code> (negative edge on Dijkstra), or <code>"Undefined (Negative Cycle)"</code>.
    </div>
    <div class="box">
      <strong>Assumptions &amp; Constraints:</strong><br/>
      &bull; Travel times simulated academic model weights (minutes) hain, live GPS nahi.<br/>
      &bull; Indian left-hand traffic; one-way flyovers allow sirf <code>u &rarr; v</code>.<br/>
      &bull; Road updates strictly validate <code>0.5 &le; travelTime &le; 300</code> min.<br/>
      &bull; Negative weights sirf isolated algorithm-validation demos mein allowed hain.<br/><br/>
      <strong>Success Criteria:</strong><br/>
      &bull; Exact cost parity between Dijkstra List, Dijkstra Matrix, and Bellman-Ford on all non-negative graphs.<br/>
      &bull; 100% pass rate on all 18 edge-case &amp; boundary tests before timing.<br/>
      &bull; Clean separation between graph build time and algorithm runtime.
    </div>
  </div>

  <h3>Task 1B: Pseudocode &amp; Why the Algorithms Produce Correct Results</h3>
  <div class="grid-2">
    <div class="code-box"><div class="code-head">Pseudocode 1: Dijkstra (Adjacency List + Min-Heap)</div>DIJKSTRA(G, src, dst):
  if any open road has w &lt; 0: return REJECT
  dist[0..V-1] = +INF; dist[src] = 0
  PQ.push((0, src))
  while !PQ.empty():
    (d, u) = PQ.pop_min()
    if d &gt; dist[u]: continue
    if u == dst: break
    for (v, roadId, w) in G.adjList[u]:
      if dist[u] + w &lt; dist[v]:
        dist[v] = dist[u] + w
        parentIdx[v] = u; parentRoad[v] = roadId
        PQ.push((dist[v], v))</div>
    <div class="code-box"><div class="code-head">Pseudocode 2: Bellman-Ford (Edge List + Cycle BFS)</div>BELLMAN_FORD(G, src, dst):
  dist[0..V-1] = +INF; dist[src] = 0
  for pass = 1 to V - 1:
    updated = false
    for (u, v, roadId, w) in G.directedEdges:
      if dist[u] != INF and dist[u] + w &lt; dist[v]:
        dist[v] = dist[u] + w; parentIdx[v] = u; updated = true
    if !updated: break
  // V-th pass: relaxable edges feed BFS queue
  // If dst reachable from V-th pass node =&gt; UNDEFINED</div>
  </div>

  <div class="box">
    <strong>Correctness Proof (Loop Invariants — Easy Words):</strong><br/>
    1. <strong>Dijkstra Invariant:</strong> Jab Min-Heap se minimum distance node <code>u</code> pop hota hai, har baaki unvisited node <code>x</code> ki distance <code>dist[x] &ge; dist[u]</code> hoti hai. Kyunki sabhi open edges <strong>non-negative (<code>w &ge; 0</code>)</strong> hain, kisi bhi aage ke raaste se <code>u</code> ki cost kam nahi ho sakti — isliye <code>dist[u]</code> final aur optimal hai.<br/>
    2. <strong>Bellman-Ford Invariant:</strong> <code>k</code> passes ke baad <code>dist[v]</code> mein maximum <code>k</code> edges use karne wala shortest walk hota hai. Simple path mein max <code>V - 1</code> edges hote hain, isliye <code>V - 1</code> passes guaranteed optimal path dete hain (unless reachable negative cycle exists, jise V-th pass + BFS catch karta hai). Early stopping safe hai kyunki zero-update pass ke baad koi future pass change nahi kar sakta.
  </div>

  <!-- ==================== PAGE 8: CASE QUESTIONS TASK 2 (VALIDATION) ==================== -->
  <div class="page-break"></div>
  <h3>Task 2: Multiple Variants Implemented &amp; Validated Before Timing (18 / 18 PASS)</h3>
  <p>
    Timing run karne se pehle humne <strong>3 variants</strong> (Dijkstra Adj List, Dijkstra Adj Matrix, Bellman-Ford Edge List) ko hand-worked examples, boundary cases, aur adversarial inputs par validate kiya (<code>tests/test_suite.cpp</code>):
  </p>

  <table class="compact-table">
    <thead>
      <tr><th>#</th><th>Test Case</th><th>Category</th><th>Input Summary</th><th>Actual Measured Output</th><th>Status</th></tr>
    </thead>
    <tbody>{test_rows_html}</tbody>
  </table>

  <div class="shot-card mini">
    <img src="../reports/screenshots/07_test_suite.png" alt="Automated Test Suite Results" />
    <div class="shot-cap"><strong>Screenshot Proof (Page 5 — Test Suite UI):</strong> Saare 18 automated C++ tests web dashboard mein bhi live run aur verify kiye ja sakte hain (18 / 18 PASS).</div>
  </div>

  <!-- ==================== PAGE 9: CASE QUESTIONS TASK 3A (CHARTS) ==================== -->
  <div class="page-break"></div>
  <h3>Task 3: Reproducible Benchmarks &amp; Labelled Graphs (10–2,000 Vertices)</h3>
  <div class="box">
    <strong>Benchmark Setup:</strong> C++17 (<code>g++ -O2</code>), <code>std::chrono::steady_clock</code>, fixed deterministic seed <code>2026051</code>, 1 warm-up + 5 measured repeats per dataset. <strong>Graph generation time</strong> strictly alag rakha gaya so timings sirf shortest-path execution measure karein.
  </div>

  <div class="grid-2">
    <div class="chart-box">
      <img src="../graphs/chart_1_dijkstra_vs_bellman_ford.png" alt="Chart 1" />
      <div class="chart-cap"><strong>Chart 1 (Sparse Scaling 10–2000 V):</strong> Dijkstra (List) remains sub-100 &mu;s even at V=2000 (<code>{b_2000_dl['avg_runtime_us']} &mu;s</code>), while Bellman-Ford grows to <code>{b_2000_bf['avg_runtime_us']} &mu;s</code>.</div>
    </div>
    <div class="chart-box">
      <img src="../graphs/chart_2_list_vs_matrix.png" alt="Chart 2" />
      <div class="chart-cap"><strong>Chart 2 (List vs Matrix on Sparse):</strong> At V=1000 Sparse (E=3200), Matrix scans O(V&sup2;) cells taking <code>{b_1000_dm['avg_runtime_us']} &mu;s</code> — <strong>29.5&times; slower</strong> than List (<code>{b_1000_dl['avg_runtime_us']} &mu;s</code>).</div>
    </div>
  </div>
  <div class="grid-2">
    <div class="chart-box">
      <img src="../graphs/chart_3_sparse_vs_dense.png" alt="Chart 3" />
      <div class="chart-cap"><strong>Chart 3 (Dense Graph Scaling V=25..500, E up to 50,000):</strong> At V=500 Dense, Bellman-Ford jumps to <code>{b_500d_bf['avg_runtime_us']} &mu;s</code> (526,194 ops) — <strong>6.2&times; slower</strong> than Dijkstra List (<code>{b_500d_dl['avg_runtime_us']} &mu;s</code>).</div>
    </div>
    <div class="chart-box">
      <img src="../graphs/chart_4_memory_usage.png" alt="Chart 4" />
      <div class="chart-cap"><strong>Chart 4 (Log-Scale Memory Footprint):</strong> At V=1000 Sparse, Matrix consumes <code>{int(b_1000_dm['graph_memory_bytes']):,} B</code> (~24 MB) vs Adjacency List <code>{int(b_1000_dl['graph_memory_bytes']):,} B</code> (~164 KB) — <strong>146.9&times; memory savings</strong>.</div>
    </div>
  </div>

  <!-- ==================== PAGE 10: CASE QUESTIONS TASK 3B (DATA & TRENDS) ==================== -->
  <div class="page-break"></div>
  <h3>Measured Benchmark Dataset Highlights (From <code>data/benchmark_results.csv</code>)</h3>
  <table>
    <thead>
      <tr><th>Dataset</th><th>Edges (E)</th><th>Algorithm</th><th>Representation</th><th>Avg (&mu;s)</th><th>Med (&mu;s)</th><th>Avg Ops</th><th>Graph Memory</th></tr>
    </thead>
    <tbody>{bench_html}</tbody>
  </table>

  <h3>Trend Interpretation (What the Graphs &amp; Numbers Prove)</h3>
  <div class="box">
    <ol>
      <li><strong>Quadratic Blow-up of Matrix (<code>O(V&sup2;)</code>):</strong> Sparse urban maps mein har vertex ke sirf 3–4 neighbors hote hain. Matrix phir bhi V&times;V grid allocate aur scan karta hai — V=1000 par 1,423,000 operations aur 24 MB RAM! List sirf 6,598 operations aur 164 KB RAM mein exact same answer deta hai.</li>
      <li><strong>Linear-Logarithmic Stability of Dijkstra List (<code>O((V+E) log V)</code>):</strong> V=10 se V=2000 (200&times; vertices) jaane par bhi runtime <code>0.84 &mu;s</code> se sirf <code>99.08 &mu;s</code> tak badha — urban routing ke liye real-time sub-millisecond performance!</li>
      <li><strong>Bellman-Ford Collapse on Dense Graphs (<code>O(VE)</code>):</strong> V=500 Dense (E=50,000) par Bellman-Ford har pass mein 50,000 edges relax karta hai, jisse operations 526,194 aur runtime <code>588.70 &mu;s</code> pahunch jata hai.</li>
    </ol>
  </div>

  <!-- ==================== PAGE 11: CASE QUESTIONS TASK 4 (SCENARIO ANALYSIS) ==================== -->
  <div class="page-break"></div>
  <div class="sec-title">4. Scenario-Specific Analysis (Case Study 51 Deep Questions)</div>

  <div class="grid-2">
    <div class="box">
      <strong>1. How Should the Model Handle Closed Roads?</strong><br/>
      Edge ko array/DB se delete karne ke bajaye <code>isClosed = true</code> flag set karna chahiye (soft-disable).<br/>
      &bull; Graph rebuild ke waqt closed edges skip hoti hain, so Dijkstra/Bellman-Ford automatically detour path nikaalte hain.<br/>
      &bull; Road metadata (name, baseTime, lanes) preserved rehta hai taaki <code>reopenRoad()</code> ek click mein road restore kar sake.
    </div>
    <div class="box">
      <strong>2. Which Conditions Make a Route Infeasible?</strong><br/>
      1. <strong>Disconnected Components:</strong> Koi road bridge hi nahi hai.<br/>
      2. <strong>One-Way Dead End:</strong> Flyover/underpass sirf opposite direction mein hai.<br/>
      3. <strong>All Connecting Roads Closed:</strong> Maintenance ki wajah se island cut off.<br/>
      4. <strong>Invalid IDs / Empty Graph:</strong> Input validation failure.<br/>
      5. <strong>Negative Weight on Dijkstra:</strong> Explicitly <code>Rejected</code>.<br/>
      6. <strong>Reachable Negative Cycle on Bellman-Ford:</strong> <code>Undefined</code>.
    </div>
  </div>

  <div class="box">
    <strong>3. What Evidence Supports the Recommended Algorithm?</strong><br/>
    Recommended Engine: <strong>Dijkstra (Adjacency List + Binary Min-Heap)</strong> + auxiliary <strong>Edge List</strong> for dynamic updates.<br/>
    &bull; <strong>Speed Evidence:</strong> V=1000 sparse par <code>74.35 &mu;s</code> (Matrix se <strong>29.5&times; fast</strong>), V=2000 sparse par <code>99.08 &mu;s</code> (Bellman-Ford se <strong>2.5&times; fast</strong>), aur V=500 dense par <code>95.26 &mu;s</code> (Bellman-Ford se <strong>6.2&times; fast</strong>).<br/>
    &bull; <strong>Memory Evidence:</strong> V=1000 sparse par <code>163.6 KB</code> vs Matrix <code>24.0 MB</code> (<strong>146.9&times; kam RAM</strong>).<br/>
    &bull; <strong>Correctness Evidence:</strong> All 18/18 tests PASS + 38/38 benchmark parity PASS.
  </div>

  <div class="box-warn">
    <strong>4. Where Does the Preferred Approach Perform Poorly or Need Safeguards?</strong><br/>
    &bull; <strong>Failure Case 1 (Negative Weights):</strong> Agar kisi hypothetical model mein negative weight (e.g. toll rebate/EV regeneration) aa jaye, toh Dijkstra galat rasta dega. <strong>Safeguard:</strong> <code>dijkstraAdjList()</code> run hone se pehle sabhi open edges scan karke <code>w &lt; 0</code> par reject karta hai aur Bellman-Ford use karne ko bolta hai.<br/>
    &bull; <strong>Subtle Case 2 (Very Small Graphs):</strong> V=19 Kharghar (<code>2.33 &mu;s</code> BF vs <code>10.38 &mu;s</code> Dijkstra List) ya V=25 Sparse (<code>1.82 &mu;s</code> BF vs <code>1.86 &mu;s</code> Dijkstra List) par Min-Heap push/pop overhead ke karan contiguous vector Bellman-Ford thoda fast dikha.<br/>
    &bull; <strong>Subtle Case 3 (Small Dense Graphs):</strong> V=25 Dense (density 0.73) par Matrix Dijkstra (<code>2.47 &mu;s</code>) List (<code>3.53 &mu;s</code>) se fast tha kyunki lazy-deletion heap entries nahi banani padti.
  </div>

  <div class="box">
    <strong>5. Assumptions, Limitations &amp; Most Supporting vs Most Challenging Result:</strong><br/>
    &bull; <strong>Assumptions &amp; Limitations:</strong> (1) Weights static simulated minutes hain (no live GPS stream); (2) Time-dependent rush-hour curve ya signal-wait penalty add nahi hai; (3) Matrix benchmarks V=1000 sparse / V=500 dense par cap kiye kyunki <code>O(V&sup2;)</code> memory city scale (V=50,000 &rarr; &gt;60 GB) par crash ho jayegi.<br/>
    &bull; <strong>Most Supporting Result:</strong> <strong>V=1000 Sparse &amp; V=500 Dense</strong> benchmarks — jahan Adjacency List Dijkstra sub-100 &mu;s rehta hai, Matrix se 146.9&times; kam RAM aur 29.5&times; tez chalta hai, aur Bellman-Ford dense par 6.2&times; degrade hota hai.<br/>
    &bull; <strong>Most Challenging Result (Honest Engineering Insight):</strong> <strong>V=19 Kharghar &amp; V=25/50 Sparse</strong> par Bellman-Ford ka low wall-clock time (L1 cache sequential scan + early termination 4–5 passes). Yeh prove karta hai ki <em>tiny graphs par cache locality matters, par real city scale (V &ge; 250) par asymptotic complexity O((V+E) log V) jeet jaati hai</em>!
  </div>

  <!-- ==================== PAGES 12-15: 20 VIVA QUESTIONS ==================== -->
  <div class="page-break"></div>
  <div class="sec-title">5. Top 20 Viva Questions &amp; Easy Answers (With Time Complexity) — Part 1/4</div>
  {qa_p1}

  <div class="page-break"></div>
  <div class="sec-title">5. Top 20 Viva Questions &amp; Easy Answers — Part 2/4</div>
  {qa_p2}

  <div class="page-break"></div>
  <div class="sec-title">5. Top 20 Viva Questions &amp; Easy Answers — Part 3/4</div>
  {qa_p3}

  <div class="page-break"></div>
  <div class="sec-title">5. Top 20 Viva Questions &amp; Easy Answers — Part 4/4</div>
  {qa_p4}

  <!-- ==================== PAGES 16-18: HOW WEBSITE WORKS IN VIVA ==================== -->
  <div class="page-break"></div>
  <div class="sec-title">6. Summary: How Do I Explain How My Website Works in Viva? (With Screenshots)</div>
  <p>
    Viva mein website dikhate waqt bas <strong>5 screens</strong> ko is order mein dikhao aur neeche diye 2–3 lines bol do — examiner turant impress ho jayega:
  </p>

  <div class="shot-card tall">
    <img src="../reports/screenshots/01_dashboard.png" alt="Screen 1 Dashboard" />
    <div class="shot-cap">
      <strong>Screen 1 — Overview Dashboard (Kya Bolna Hai):</strong>
      "Sir, yeh hamara home dashboard hai. Jaise hi page load hota hai, frontend <code>GET /api/network</code> call karta hai. Backend SQLite + C++ worker se live stats lata hai: <strong>19 Intersections (Vertices)</strong>, <strong>38 Roads (Edges)</strong>, 1 closed road (#28 Metro Work Link), aur average travel time <code>0 hr 06 min 32 sec</code>. Right side par SQLite se aane wala <em>Recent Updates</em> log hai."
    </div>
  </div>

  <div class="shot-card tall">
    <img src="../reports/screenshots/02_map_route.png" alt="Screen 2 Kharghar Map" />
    <div class="shot-cap">
      <strong>Screen 2 — Road Map &amp; Route Finder (Kya Bolna Hai):</strong>
      "Yeh hamara interactive Navi Mumbai / Kharghar SVG map hai (<code>frontend/map.js</code>). Green/Yellow/Orange/Red lines congestion level dikhati hain aur arrows one-way flyovers dikhate hain. Jab main Source=Ghansoli, Destination=Panvel aur Dijkstra select karke <em>Calculate Route</em> dabata hoon, toh Node.js C++ engine se <code>0 hr 37 min</code> ka shortest path <code>8.08 &mu;s</code> mein nikaal kar map par Sky Aqua colour mein highlight kar deta hai."
    </div>
  </div>

  <div class="page-break"></div>
  <div class="shot-card tall">
    <img src="../reports/screenshots/03_traffic_management.png" alt="Screen 3 Traffic Management" />
    <div class="shot-cap">
      <strong>Screen 3 — Traffic &amp; Road Management (Kya Bolna Hai):</strong>
      "Sir, agar hume live traffic jam ya road closure simulate karna ho toh yahan se kisi bhi road ka weight (e.g. Heavy 1.9&times;) badha sakte hain ya <em>Close Road</em> daba sakte hain. Backend C++ worker mein <code>rebuildRepresentations()</code> chalata hai aur SQLite save karta hai. Phir Map par jaake dubara <em>Calculate Route</em> dabane par route turant naya detour le leta hai!"
    </div>
  </div>

  <div class="shot-card tall">
    <img src="../reports/screenshots/04_algorithms_comparison.png" alt="Screen 4 Algorithms Comparison" />
    <div class="shot-cap">
      <strong>Screen 4 — Algorithms &amp; Graph Structures (Kya Bolna Hai):</strong>
      "Yahan hum ek hi click mein teeno variants — <strong>Dijkstra (List)</strong>, <strong>Dijkstra (Matrix)</strong>, aur <strong>Bellman-Ford (Edge List)</strong> — ko same graph par compare karte hain. Neeche 2 safeguard buttons bhi hain: <em>Test Negative Edge</em> dikhata hai ki Dijkstra reject karta hai aur Bellman-Ford 5 min nikaalta hai; <em>Test Negative Cycle</em> dikhata hai ki Bellman-Ford cycle pakad kar finite path block karta hai. Right mein teeno representations ki live RAM bytes dikhti hain."
    </div>
  </div>

  <div class="page-break"></div>
  <div class="shot-card tall">
    <img src="../reports/screenshots/05_benchmarks_charts.png" alt="Screen 5 Benchmarks and Charts" />
    <div class="shot-cap">
      <strong>Screen 5 — Benchmarks &amp; Tests (Kya Bolna Hai):</strong>
      "Last page par hamare C++ <code>std::chrono</code> benchmarks ke 4 labelled charts hain (10 se 2,000 vertices tak), 38 rows ka CSV data hai, aur neeche hamara <strong>18/18 PASS Automated Edge-Case Test Suite</strong> hai jo prove karta hai ki benchmarking se pehle saare boundary cases verified hain."
    </div>
  </div>

  <div class="box">
    <strong>60-Second Master Viva Speaking Script (Bas Itna Yaad Rakho!):</strong><br/>
    "Good morning Sir/Ma'am. Mera project <strong>Case Study No. 51: Real-Time Traffic Congestion Analyzer</strong> hai, jisme maine <strong>Navi Mumbai / Kharghar</strong> ke 19 intersections aur 38 roads ko ek <strong>weighted mixed graph</strong> mein model kiya hai. Is website ka brain <strong>C++17</strong> mein likha hai (<code>traffic_engine.cpp</code>), jo <strong>Node.js + SQLite</strong> ke through JSON-lines worker se connect hota hai. Same graph ko maine 3 structures — <strong>Adjacency List O(V+E)</strong>, <strong>Adjacency Matrix O(V&sup2;)</strong>, aur <strong>Edge List O(V+E)</strong> — mein implement kiya aur <strong>Dijkstra</strong> vs <strong>Bellman-Ford</strong> ko compare kiya. 18/18 edge-case tests pass karne ke baad, 38 benchmark runs mein maine prove kiya ki V=1000 sparse par Adjacency List Dijkstra <code>74.35 &mu;s</code> aur <code>164 KB</code> leta hai, jabki Matrix <code>29.5&times; slow</code> aur <code>146.9&times; zyada RAM (24 MB)</code> leta hai. Isliye urban road networks ke liye <strong>Adjacency List + Min-Heap Dijkstra</strong> best choice hai."
  </div>

  <h3>Last-Minute Viva Cheat Sheet (Ek Nazar Mein Sab Kuch)</h3>
  <table>
    <thead>
      <tr><th>Topic</th><th>Key Formula / Number</th><th>File Where Implemented</th></tr>
    </thead>
    <tbody>
      <tr><td><strong>Kharghar Network</strong></td><td>19 Intersections, 38 Roads (29 2-way, 9 1-way), simulated minutes</td><td class="mono">data/kharghar_network.json</td></tr>
      <tr><td><strong>Dijkstra (Adj List + Min-Heap)</strong></td><td>Time: <code>O((V+E) log V)</code> | Space: <code>O(V+E)</code> | V=1000 Sparse: <code>74.35 &mu;s</code></td><td class="mono">src/traffic_engine.cpp:508</td></tr>
      <tr><td><strong>Dijkstra (Adj Matrix)</strong></td><td>Time: <code>O(V&sup2;)</code> | Space: <code>O(V&sup2;)</code> | V=1000 Sparse: <code>2,191.43 &mu;s</code> (24 MB)</td><td class="mono">src/traffic_engine.cpp:587</td></tr>
      <tr><td><strong>Bellman-Ford (Edge List)</strong></td><td>Time: <code>O(V &times; E)</code> | Space: <code>O(V+E)</code> | Early Stop + V-th Pass BFS Cycle Check</td><td class="mono">src/traffic_engine.cpp:674</td></tr>
      <tr><td><strong>Road Closure &amp; Updates</strong></td><td><code>isClosed = true</code> (no delete) + <code>rebuildRepresentations()</code> + SQLite Sync</td><td class="mono">src/traffic_engine.cpp:125, 269</td></tr>
      <tr><td><strong>Full-Stack IPC &amp; Tests</strong></td><td>Node.js :3051 &harr; <code>./bin/traffic_cli --worker</code> | 18/18 C++ Tests PASS</td><td class="mono">backend/server.js, tests/test_suite.cpp</td></tr>
    </tbody>
  </table>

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

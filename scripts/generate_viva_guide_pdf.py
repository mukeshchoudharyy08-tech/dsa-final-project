import csv
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "benchmark_results.csv")
TEST_JSON_PATH = os.path.join(ROOT, "data", "test_results.json")
HTML_OUT = os.path.join(ROOT, "reports", "viva_guide.html")
PDF_OUT = os.path.join(ROOT, "presentation", "Traffic_Analyzer_Project_And_Viva_Guide.pdf")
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
        return {"avg_runtime_us": "N/A", "median_runtime_us": "N/A", "avg_operations": "N/A", "graph_memory_bytes": "0"}

    b_1000_dl = find_b("V=1000 Sparse", "Dijkstra", "Adjacency List")
    b_1000_dm = find_b("V=1000 Sparse", "Dijkstra", "Adjacency Matrix")
    b_1000_bf = find_b("V=1000 Sparse", "Bellman-Ford", "Edge List")
    b_500d_dl = find_b("V=500 Dense", "Dijkstra", "Adjacency List")
    b_500d_bf = find_b("V=500 Dense", "Bellman-Ford", "Edge List")
    b_2000_dl = find_b("V=2000 Sparse", "Dijkstra", "Adjacency List")
    b_2000_bf = find_b("V=2000 Sparse", "Bellman-Ford", "Edge List")

    req_rows = [
        ("Weighted graph of intersections & roads", "Intersections = vertices, roads = weighted edges (travel time in min)", "C++ Core + Dataset", "data/kharghar_network.json, src/traffic_engine.hpp", "Open Dashboard / CLI --inspect"),
        ("Navi Mumbai / Kharghar network (no Pune)", "19 realistic Kharghar & Navi Mumbai nodes, 38 roads, left-hand traffic", "Data & Interactive SVG Map", "data/kharghar_network.json, frontend/map.js", "Open Road Map & Route Finder"),
        ("Directed & Undirected roads", "Support both one-way flyovers/underpasses and two-way arterials", "TrafficGraph::rebuildRepresentations()", "src/traffic_engine.cpp", "Click Nerul LP Flyover (1-way) vs Sion-Panvel Hwy (2-way)"),
        ("3 Graph Representations", "Adjacency List O(V+E), Adjacency Matrix O(V^2), Edge List O(V+E)", "TrafficGraph class", "src/traffic_engine.cpp, frontend/app.js", "Open Algorithms & Graph Structures -> Live Inspector tabs"),
        ("Dijkstra + Binary Min-Heap", "Fastest path for non-negative road weights, rejects negative weights", "TrafficGraph::dijkstraAdjList()", "src/traffic_engine.cpp", "Run route Ghansoli -> Panvel or negative demo"),
        ("Bellman-Ford + Negative Cycle Check", "Edge-list relaxation, early stop, V-th pass cycle detection", "TrafficGraph::bellmanFord()", "src/traffic_engine.cpp", "Click Test Reachable Negative Cycle in Page 4"),
        ("Road Closures & Weight Updates", "Close/reopen without deleting identity; spike congestion & persist", "SQLite + C++ Worker API", "backend/server.js, src/traffic_engine.cpp", "Traffic & Road Management -> Close/Reopen/Update"),
        ("Travel Time in hr/min/sec", "Internal weights in min; UI displays 0 hr 37 min / 0 hr 05 min 30 sec", "formatDurationMinutes()", "src/traffic_engine.cpp, frontend/map.js", "Check map pills, route breakdown, dashboard KPI"),
        ("CLI Experiment", "Interactive menu & scripted CLI for graphs, routes, tests, benchmarks", "traffic_cli binary", "src/main_cli.cpp", "Run ./bin/traffic_cli --interactive"),
        ("16+ Edge-Case Tests", "Automated C++ suite testing empty, single, disconnected, cycles, etc.", "test_suite binary", "tests/test_suite.cpp, data/test_results.json", "Run ./bin/test_suite or Page 5 Tests Table"),
        ("Reproducible Benchmarks & CSV", "Fixed seed 2026051, 5 repeats, sparse/dense 10-2000 V, CSV export", "runBenchmarkSuite()", "src/traffic_engine.cpp, data/benchmark_results.csv", "Page 5 Benchmarks & Export CSV"),
        ("Design Document, Report & 4-Slide PPTX", "Academic deliverables with measured charts & hyperlinks", "Reports & Presentation", "reports/algorithm_design_document.md, reports/analytical_report.pdf, presentation/case_study_51_presentation.pptx", "Open reports/ and presentation/ folders"),
    ]

    req_html = "\n".join(
        f"<tr><td><strong>{a}</strong></td><td>{b}</td><td>{c}</td><td class='mono'>{d}</td><td>{e}</td></tr>"
        for a, b, c, d, e in req_rows
    )

    ds_rows = [
        ("Vertices (Intersections)", "Graph nodes representing junctions, flyovers, roundabouts (ID 0..18).", "City ke chowk/junctions ko mathematically represent karne ke liye.", "TrafficGraph::intersections_, data/kharghar_network.json", "ID 6 = Kharghar Railway Station, ID 10 = Utsav Chowk", "O(V) storage"),
        ("Edges (Roads)", "Connections between intersections with roadType, lanes, directed, isClosed.", "Two-way aur one-way sadkon ko connect karne ke liye.", "TrafficGraph::roads_, RoadEdge struct", "Road #33: Utsav Chowk -> Kalamboli (One-Way Flyover)", "O(E) storage"),
        ("Weighted Graph", "Har edge par travelTime (minutes) numeric weight assign hota hai.", "Real traffic mein har road ka time alag hota hai, distance nahi time matter karta hai.", "TrafficGraph class", "Sion-Panvel Expy (8.5 min) vs Service Rd (4.5 min)", "V vertices, E edges"),
        ("Adjacency List", "Array/vector jahan har vertex ke sirf connected neighbors store hote hain.", "Sparse road networks mein sirf actual connected roads check karne ke liye (fast & low RAM).", "adjList_ in src/traffic_engine.hpp, dijkstraAdjList()", "Node 0 -> [(1, 6.5m), (11, 14.0m)]", "Space O(V+E)"),
        ("Adjacency Matrix", "V x V 2D table jahan cell [u][v] direct road weight batata hai.", "Academic comparison ke liye aur O(1) edge existence check ke liye.", "adjMatrix_ in src/traffic_engine.hpp, dijkstraAdjMatrix()", "19x19 matrix (9,120 B) with INF where no direct road", "Space O(V²)"),
        ("Edge List", "Sabhi open directed edges ki flat list (uIdx, vIdx, weight).", "Bellman-Ford ko har pass mein saare edges scan karne hote hain; cache-friendly.", "directedEdges_ in src/traffic_engine.hpp, bellmanFord()", "[(0->1, 6.5), (1->0, 6.5), (3->5, 5.0), ...]", "Space O(V+E)"),
        ("Priority Queue (Min-Heap)", "Minimum tentative distance wale vertex ko sabse pehle pop karta hai.", "Dijkstra mein O(log V) mein next closest junction nikalne ke liye.", "std::priority_queue<HeapNode> in dijkstraAdjList()", "Heap top: (14.0 min, Sector 12) before (20.0 min, Vashi)", "Push/Pop O(log V)"),
        ("Distance Array", "dist[v] har vertex tak ab tak mila minimum travel time store karta hai.", "Relaxation comparisons ke liye: kya naya rasta purane se chhota hai?", "std::vector<double> dist", "dist[0]=0, dist[11]=14.0, dist[10]=19.0", "Space O(V)"),
        ("Parent Array", "parentIdx[v] aur parentRoad[v] pichhla junction aur road ID store karte hain.", "Shortest distance milne ke baad actual route reconstruct karne ke liye.", "parentIdx, parentRoad in populatePath()", "parentIdx[18]=17 -> parentIdx[17]=10 -> ... -> 0", "Space O(V)"),
    ]

    ds_html = "\n".join(
        f"<tr><td><strong>{a}</strong></td><td>{b}</td><td>{c}</td><td class='mono'>{d}</td><td>{e}</td><td class='mono'>{f}</td></tr>"
        for a, b, c, d, e, f in ds_rows
    )

    test_sample_html = "\n".join(
        f"<tr><td>{t['id']}</td><td><strong>{t['name']}</strong></td><td>{t['input']}</td><td>{t['actual']}</td><td><span class='pill-pass'>{t['status']}</span></td></tr>"
        for t in test_data["tests"]
    )

    bench_subset_keys = [
        ("V=10 Sparse", "Dijkstra", "Adjacency List"),
        ("V=10 Sparse", "Bellman-Ford", "Edge List"),
        ("V=100 Sparse", "Dijkstra", "Adjacency List"),
        ("V=100 Sparse", "Dijkstra", "Adjacency Matrix"),
        ("V=100 Sparse", "Bellman-Ford", "Edge List"),
        ("V=1000 Sparse", "Dijkstra", "Adjacency List"),
        ("V=1000 Sparse", "Dijkstra", "Adjacency Matrix"),
        ("V=1000 Sparse", "Bellman-Ford", "Edge List"),
        ("V=2000 Sparse", "Dijkstra", "Adjacency List"),
        ("V=2000 Sparse", "Bellman-Ford", "Edge List"),
        ("V=500 Dense", "Dijkstra", "Adjacency List"),
        ("V=500 Dense", "Dijkstra", "Adjacency Matrix"),
        ("V=500 Dense", "Bellman-Ford", "Edge List"),
    ]
    bench_html_rows = []
    for ds, al, rep in bench_subset_keys:
        r = find_b(ds, al, rep)
        bench_html_rows.append(
            f"<tr><td><strong>{ds}</strong></td><td>{al}</td><td>{rep}</td>"
            f"<td class='mono'>{r['avg_runtime_us']}</td><td class='mono'>{r['median_runtime_us']}</td>"
            f"<td>{r['avg_operations']}</td><td class='mono'>{int(r['graph_memory_bytes']):,} B</td></tr>"
        )
    bench_summary_html = "\n".join(bench_html_rows)

    viva_qas = [
        ("1. What is the main objective of Case Study No. 51?", "Sir/Ma'am, is project ka main objective changing road travel times ke beech fastest route nikalna aur Dijkstra vs Bellman-Ford ko Adjacency List, Matrix aur Edge List par benchmark karke evidence-based recommendation dena hai."),
        ("2. Why did you model the road network as a weighted mixed graph?", "Intersections vertices hain aur roads edges, jinke weights minutes mein travel time hain. Kyunki Kharghar mein one-way flyovers/underpasses bhi hain aur two-way roads bhi, isliye mixed directed/undirected model sabse accurate hai."),
        ("3. Which geographic area does your simulation represent?", "Yeh Navi Mumbai / Kharghar ka simulated schematic model hai jisme 19 intersections (jaise Kharghar Station, Utsav Chowk, Central Park, Hiranandani, Sectors 7/12/20/35, CBD Belapur, Vashi, Panvel) aur 38 roads hain."),
        ("4. Are these travel times live GPS data?", "Nahi sir, yeh clearly labeled simulated academic model weights hain jo Case Study 51 ke controlled experiments ke liye banaye gaye hain — real live GPS API nahi hai."),
        ("5. Why do you store weights in minutes internally but display hr/min/sec?", "Algorithms ke liye numeric minutes (<code>double</code>) comparison aur addition easy aur fast rehta hai, jabki user interface mein <code>hr / min / sec</code> format commuters ke liye zyada readable hai (e.g., 42.5 min = 0 hr 42 min 30 sec)."),
        ("6. Why not confuse journey duration with algorithm execution time?", "Journey duration road par gaadi chalne ka time hai (minutes/hours mein), jabki algorithm execution time C++ code ke route calculate karne ka CPU time hai (microseconds µs mein)."),
        ("7. Why did you choose Adjacency List as the primary representation?", "Urban road networks sparse hote hain (Kharghar mein E=38, city maps mein E ≈ 2V–4V). Adjacency List sirf <code>O(V+E)</code> memory leti hai aur Dijkstra ko <code>O((V+E) log V)</code> mein chalati hai."),
        ("8. Why did you also implement Adjacency Matrix?", "Case Study 51 ke academic experiment ke liye! Matrix <code>O(V^2)</code> memory aur <code>O(V^2)</code> time leta hai — humne dikhaya ki V=1000 sparse par Matrix 24 MB leta hai aur 29.5x slow hota hai."),
        ("9. What is the role of the Edge List in your architecture?", "Bellman-Ford saare open directed edges par iterate karta hai, isliye contiguous <code>directedEdges_</code> Edge List cache-friendly hoti hai. Saath hi <code>roads_</code> master list road metadata aur closed status preserve karti hai."),
        ("10. How do you keep all 3 representations synchronized?", "C++ <code>TrafficGraph</code> class mein jab bhi koi road update, close, reopen, add ya delete hota hai, <code>rebuildRepresentations()</code> teeno structures (<code>adjList_</code>, <code>adjMatrix_</code>, <code>directedEdges_</code>) ko ek saath rebuild karta hai, aur SQLite sync hota hai."),
        ("11. How does road closure work without losing road data?", "<code>closeRoad(roadId)</code> edge ko delete nahi karta, sirf <code>isClosed = true</code> set karta hai. Graph build hote waqt closed edges skip ho jaati hain, aur <code>reopenRoad()</code> wapas original attributes ke saath enable kar deta hai."),
        ("12. Explain Dijkstra's algorithm in simple words.", "Dijkstra greedy approach hai: source se distance 0 mark karke min-heap se sabse kareebi unvisited vertex uthata hai aur uske neighbors ko relax karta hai jab tak destination settle na ho jaye."),
        ("13. Why does Dijkstra fail on negative edge weights?", "Dijkstra maanta hai ki jab ek vertex min-heap se pop ho gaya, uska distance final hai. Agar aage negative weight edge mil jaye, toh pehle settled vertex ka rasta aur chhota ho sakta hai — isliye greedy invariant toot jata hai."),
        ("14. How does your implementation handle negative weights in Dijkstra?", "Safety ke liye <code>dijkstraAdjList()</code> aur <code>dijkstraAdjMatrix()</code> pehle open edges scan karte hain; agar koi <code>travelTime < 0</code> mile toh algorithm run karne ki jagah explicit error return karke reject kar deta hai."),
        ("15. Explain Bellman-Ford algorithm step by step.", "Bellman-Ford <code>dist[src]=0</code> rakhta hai aur up to <code>V-1</code> passes mein har open directed edge <code>(u,v,w)</code> ko relax karta hai. Agar kisi pass mein koi update na ho, toh early termination se loop break ho jata hai."),
        ("16. Why V-1 passes in Bellman-Ford?", "V vertices wale graph mein kisi bhi simple shortest path mein maximum <code>V-1</code> edges ho sakte hain. Har pass mein kam se kam ek edge aur settle hoti hai, isliye <code>V-1</code> passes kaafi hote hain."),
        ("17. How do you detect negative cycles in Bellman-Ford?", "V-1 passes ke baad hum ek extra V-th pass chalate hain. Agar ab bhi koi edge relax hoti hai, matlab reachable negative cycle hai. Phir BFS chala kar check karte hain ki destination us cycle se affected hai ya nahi — agar hai, toh finite path refuse karte hain."),
        ("18. What is early termination in Bellman-Ford?", "Har pass mein ek boolean flag <code>updated = false</code> rakhte hain. Agar poora pass chalne par ek bhi distance improve na ho, toh aage ke passes waste nahi karte aur loop turant break kar dete hain."),
        ("19. Why is Bellman-Ford O(V*E) while Dijkstra (List) is O((V+E) log V)?", "Bellman-Ford worst case mein V-1 baar saare E edges check karta hai = <code>O(VE)</code>. Dijkstra har vertex ko heap se ek baar pop karta hai aur har edge ko ek baar inspect karta hai = <code>O((V+E) log V)</code>."),
        ("20. Why did Bellman-Ford look fast on V=19 Kharghar in your comparison?", "Honest measured observation! Chhote graph (<code>V=19</code>) par hamara <code>directedEdges_</code> flat <code>std::vector</code> CPU L1 cache ke liye friendly hai aur early termination 4–5 passes mein ruk jata hai, jabki min-heap mein push/pop overhead hota hai. Lekin V=500 dense par Bellman-Ford 6.2x slow ho gaya."),
        ("21. How is the shortest path reconstructed after finding minimum distance?", "Relaxation ke dauran hum <code>parentIdx[v]</code> aur <code>parentRoad[v]</code> save karte hain. End mein <code>dst</code> se <code>src</code> tak backtrack karke reverse karte hain — <code>parentRoad</code> exact road ID batata hai agar duplicate roads hon."),
        ("22. What happens if two parallel roads connect the same two intersections?", "Jaise Test #7 mein verify kiya gaya: Adjacency List aur Edge List dono parallel edges rakhti hain, Matrix minimum open weight rakhta hai, aur algorithms automatically fastest open road choose karte hain."),
        ("23. How do you handle disconnected intersections or one-way dead ends?", "Agar destination unreachable hai toh <code>dist[dst]</code> infinity rehta hai aur C++ engine <code>reachable = false</code> + clear <code>'Unreachable'</code> status return karta hai without crashing."),
        ("24. How is the C++ engine connected to the web dashboard?", "Node.js backend (<code>backend/server.js</code>) C++ binary <code>./bin/traffic_cli --worker</code> ko child process mein spawn karta hai aur JSON-lines stdin/stdout ke through real-time communicate karta hai — yani Web aur CLI exact same C++ code chalate hain."),
        ("25. Why did you use SQLite in the backend?", "Taaki user jab koi road close kare, travel time badhaye, ya route query chalaye toh changes aur activity log server restart ke baad bhi persist rahein aur graph ke saath synchronized rahein."),
        ("26. How did you make sure benchmarks are accurate and reproducible?", "Fixed random seed (<code>2026051</code>), <code>-O2</code> optimization, graph generation time ko alag rakha, 1 warm-up + 5 repeated timing runs liye, aur average + median <code>std::chrono::steady_clock</code> microseconds mein record kiye."),
        ("27. What edge cases did you test before benchmarking?", "Humne 18 automated C++ tests run kiye: empty graph, single vertex, src==dst, disconnected, one-way unreachable, equal-cost, duplicate edges, zero-weight, closure/reopen, invalid IDs, negative weights, negative cycles, aur V=1000 boundary chain."),
        ("28. Which Indian traffic conventions are respected in the map?", "One-way flyovers/underpasses, U-turn bays, left-hand traffic orientation, aur realistic Indian junction types (signal, roundabout/chowk, flyover hub) simulated hain."),
        ("29. If a road closes on the Traffic Management page, how does the map react?", "Backend SQLite update karta hai, C++ worker <code>closeRoad()</code> run karke 3 representations rebuild karta hai, aur map par road dashed grey ho jati hai aur next route calculation naya detour path highlight karti hai."),
        ("30. What are the limitations of your current model?", "Weights static simulated minutes hain (live GPS nahi), dynamic time-of-day turn penalties model nahi hain, aur Adjacency Matrix large city graphs (V > 10,000) par O(V^2) memory ki wajah se scale nahi karta."),
        ("31. What is your final evidence-based recommendation?", "Production urban routing ke liye <strong>Dijkstra with Adjacency List + Min-Heap</strong> best hai (<code>O((V+E) log V)</code> time, <code>O(V+E)</code> space), saath mein <strong>Edge List</strong> road updates aur closures manage karne ke liye. Bellman-Ford sirf negative-weight cases ke liye use hona chahiye."),
        ("32. How can someone run the CLI experiment without the web UI?", "Terminal mein <code>make all</code> ke baad <code>./bin/traffic_cli --interactive</code> ya direct flags jaise <code>./bin/traffic_cli --compare 0 18</code> run karke poora CLI experiment chalaya ja sakta hai."),
    ]

    viva_html = "\n".join(
        f"<div class='qa-card'><div class='qa-q'>{q}</div><div class='qa-a'>{a}</div></div>"
        for q, a in viva_qas
    )

    demo_steps = [
        ("1. Open Dashboard", "Sidebar -> '1 Overview Dashboard'", "\"Sir, yeh hamara Mint Cream theme dashboard hai jo Navi Mumbai / Kharghar network ka live summary dikhata hai — 19 intersections, 38 roads, 1 closed road, aur average travel time <code>0 hr 06 min 32 sec</code>.\""),
        ("2. Explain the Graph", "Point to KPI cards & Traffic Distribution", "\"Is graph mein intersections vertices hain aur roads weighted edges hain jinke weights minutes mein hain. Traffic distribution bar dikhata hai kitni roads Free, Moderate, Heavy, Severe ya Closed hain.\""),
        ("3. Open Kharghar Map", "Click '2 Road Map & Route Finder' or 'Open Kharghar Map'", "\"Yeh Kharghar ka interactive schematic map hai — left-hand traffic aur directional one-way flyovers/underpasses ke saath. Hum Zoom In, Pan, aur Fit Network bhi kar sakte hain.\""),
        ("4. Select Source & Destination", "Source = [0] Ghansoli, Destination = [18] Panvel", "\"Ab hum Ghansoli se Panvel tak fastest route calculate karte hain.\""),
        ("5. Run Dijkstra", "Algorithm = Dijkstra (Adjacency List) -> Click 'Calculate Route'", "\"Dijkstra binary min-heap ne <code>0 hr 37 min</code> ka shortest route nikala via Ghansoli -> Sector 12 -> Utsav Chowk -> Kalamboli -> Panvel in ~8-10 microseconds.\""),
        ("6. Run Bellman-Ford", "Algorithm = Bellman-Ford (Edge List) -> Click 'Calculate Route'", "\"Same input par Bellman-Ford bhi exact same <code>0 hr 37 min</code> route deta hai, jo dono algorithms ki correctness parity prove karta hai.\""),
        ("7. Compare the Results", "Click '4 Algorithms & Graph Structures' -> 'Compare Algorithms'", "\"Yahan teenon variants — Dijkstra List, Dijkstra Matrix, aur Bellman-Ford — identical graph par compare hote hain: operations, relaxations, execution time, aur O(V+E) vs O(V²) memory ke saath.\""),
        ("8. Close a Road", "Go to Map (or Page 3) -> Click/Select 'Kharghar-Kalamboli Flyover' (#33) or 'Utsav Chowk Underpass' (#15) -> Click 'Close Road'", "\"Ab hum ek active road close kar rahe hain. Record delete nahi hota, sirf <code>isClosed=true</code> mark hota hai aur SQLite mein save hota hai.\""),
        ("9. Recalculate the Route", "Return to Map -> Click 'Calculate Route'", "\"Dekhiye sir, route turant detour le kar alternate khuli sadak choose karta hai aur duration automatically update ho jati hai.\""),
        ("10. Show Traffic Updates", "Click '3 Traffic & Road Management' & spike weight / Reopen road -> Check Dashboard Feed", "\"Traffic Management se hum kisi road par heavy congestion simulate kar sakte hain aur Dashboard ke Recent Updates feed mein har action timestamp ke saath logged dikhta hai.\""),
        ("11. Open Benchmarks", "Click '5 Benchmarks & Tests'", "\"Yahan 10 se 2000 vertices ke sparse aur dense graphs par C++ chrono benchmarks aur 4 Matplotlib charts hain, jinse prove hota hai ki sparse road maps par Adjacency List Dijkstra best scale karta hai.\""),
        ("12. Explain Test Results", "Scroll to 'Automated Edge-Case & Correctness Test Suite'", "\"Timing se pehle humne 18 automated C++ tests pass kiye hain — jisme empty graph, disconnected, one-way, closure/reopen, negative weight rejection, aur negative-cycle detection sab PASS hain.\""),
    ]

    demo_html = "\n".join(
        f"<tr><td><strong>{s}</strong></td><td>{c}</td><td>{say}</td></tr>"
        for s, c, say in demo_steps
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>Traffic Analyzer Project &amp; Viva Guide — Case Study No. 51</title>
<style>
  @page {{
    size: A4;
    margin: 14mm 14mm 16mm 14mm;
    @bottom-right {{
      content: "Page " counter(page) " of " counter(pages);
      font-size: 8.5pt;
      color: #238689;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
    @bottom-left {{
      content: "Case Study No. 51 • Project & Hinglish Viva Guide (Navi Mumbai / Kharghar)";
      font-size: 8.5pt;
      color: #456669;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }}
  }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #022225;
    background: #ffffff;
    font-size: 9.6pt;
    line-height: 1.48;
    margin: 0;
  }}
  .hero {{
    background: #022225;
    color: #F2FFF6;
    padding: 22px 24px;
    border-radius: 10px;
    border-bottom: 6px solid #25C5E9;
    margin-bottom: 16px;
  }}
  .hero .tag {{
    display: inline-block;
    background: #25C5E9;
    color: #022225;
    font-weight: 800;
    font-size: 8.5pt;
    padding: 3px 10px;
    border-radius: 999px;
    margin-bottom: 8px;
  }}
  .hero h1 {{
    margin: 0 0 6px;
    font-size: 18pt;
    color: #F2FFF6;
  }}
  .hero p {{
    margin: 0;
    color: #CAFFDE;
    font-size: 10pt;
  }}
  .sec-title {{
    background: #CAFFDE;
    color: #022225;
    border-left: 5px solid #238689;
    padding: 7px 12px;
    font-size: 12pt;
    font-weight: 800;
    margin: 18px 0 10px;
    border-radius: 0 7px 7px 0;
    page-break-after: avoid;
  }}
  h3 {{
    color: #238689;
    font-size: 10.5pt;
    margin: 10px 0 4px;
    page-break-after: avoid;
  }}
  .box {{
    background: #F2FFF6;
    border: 1px solid #8fd4b0;
    border-radius: 8px;
    padding: 10px 13px;
    margin: 8px 0;
    page-break-inside: avoid;
  }}
  .box-dark {{
    background: #022225;
    color: #F2FFF6;
    border-radius: 8px;
    padding: 11px 14px;
    font-family: ui-monospace, Menlo, monospace;
    font-size: 8.3pt;
    white-space: pre-wrap;
    margin: 8px 0;
    page-break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 8pt;
    margin: 8px 0 12px;
  }}
  th {{
    background: #022225;
    color: #F2FFF6;
    padding: 6px 7px;
    text-align: left;
  }}
  td {{
    padding: 5px 7px;
    border-bottom: 1px solid #d4f2df;
    vertical-align: top;
  }}
  tr:nth-child(even) {{ background: #F2FFF6; }}
  .mono {{ font-family: ui-monospace, Menlo, monospace; font-size: 7.7pt; }}
  .pill-pass {{
    background: #dcfce7;
    color: #14532d;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 999px;
    font-size: 7.5pt;
  }}
  .shot-card {{
    border: 1px solid #8fd4b0;
    border-radius: 8px;
    padding: 9px;
    background: #F2FFF6;
    margin-bottom: 12px;
    page-break-inside: avoid;
  }}
  .shot-card img {{
    width: 100%;
    height: auto;
    border-radius: 6px;
    border: 1px solid #238689;
    display: block;
  }}
  .shot-cap {{
    margin-top: 6px;
    font-size: 8.7pt;
    color: #022225;
  }}
  .qa-card {{
    background: #F2FFF6;
    border: 1px solid #bde8ce;
    border-left: 4px solid #25C5E9;
    border-radius: 7px;
    padding: 7px 10px;
    margin-bottom: 7px;
    page-break-inside: avoid;
  }}
  .qa-q {{ font-weight: 700; color: #022225; font-size: 9.2pt; }}
  .qa-a {{ color: #093539; font-size: 8.8pt; margin-top: 2px; }}
  .page-break {{ page-break-before: always; }}
</style>
</head>
<body>
  <div class="hero">
    <span class="tag">CASE STUDY NO. 51 • COMPLETE STUDY &amp; HINGLISH VIVA GUIDE</span>
    <h1>Real-Time Traffic Congestion Analyzer</h1>
    <p>Graph Algorithms, Weighted Graphs &amp; Shortest Paths • Geographic Focus: Navi Mumbai – Kharghar</p>
  </div>

  <div class="sec-title">SECTION 1: PROJECT INTRODUCTION</div>
  <p>
    <strong>What is this project?</strong> This project solves <strong>Case Study No. 51 (Real-Time Traffic Congestion Analyzer)</strong>. In any fast-growing urban node like <strong>Kharghar (Navi Mumbai)</strong>, travel times on roads keep changing due to peak-hour traffic, flyover bottlenecks, or Metro/maintenance road closures. An urban mobility team needs a fast, mathematically sound way to compute the shortest-time route between two intersections.
  </p>
  <p>
    We model the road network as a <strong>weighted mixed graph</strong> (19 intersections as vertices, 38 roads as weighted edges in minutes) and treat this as an <strong>algorithmic investigation</strong>: comparing <strong>Dijkstra's Algorithm</strong> (Adjacency List + Binary Min-Heap and Adjacency Matrix) against <strong>Bellman-Ford</strong> (Edge List) across correctness tests, dynamic road closures/updates, CLI experiments, SQLite persistence, and reproducible C++ benchmarks (10 to 2,000 vertices).
  </p>

  <div class="sec-title">SECTION 2: REQUIREMENT MAPPING (CASE STUDY NO. 51)</div>
  <table>
    <thead>
      <tr><th>Original Requirement</th><th>Meaning</th><th>Implementation Location</th><th>Relevant File / Module</th><th>How to Demonstrate</th></tr>
    </thead>
    <tbody>{req_html}</tbody>
  </table>

  <div class="page-break"></div>
  <div class="sec-title">SECTION 3: ACTUAL WEBSITE SCREENSHOTS (RUNNING APPLICATION)</div>
  <div class="shot-card">
    <img src="../reports/screenshots/01_dashboard.png" alt="Overview Dashboard" />
    <div class="shot-cap"><strong>1. Overview Dashboard:</strong> Displays 19 Total Intersections, 38 Total Roads, 37 Active Roads, 1 Closed Road, 11 Congested Roads, Average Travel Time (<code>0 hr 06 min 32 sec</code>), Traffic Distribution bars, and SQLite-persisted Recent Updates.</div>
  </div>
  <div class="shot-card">
    <img src="../reports/screenshots/02_map_route.png" alt="Navi Mumbai Kharghar Road Map & Route Finder" />
    <div class="shot-cap"><strong>2. Navi Mumbai / Kharghar Road Map &amp; Route Finder:</strong> Interactive SVG map showing all 19 Kharghar &amp; Navi Mumbai intersections, one-way arrows, simulated signal indicators, traffic colors, and the Sky Aqua shortest path (<code>0 hr 37 min</code>) from Ghansoli to Panvel with segment-by-segment breakdown.</div>
  </div>

  <div class="page-break"></div>
  <div class="shot-card">
    <img src="../reports/screenshots/03_traffic_management.png" alt="Traffic and Road Management" />
    <div class="shot-cap"><strong>3. Traffic &amp; Road Management:</strong> Allows updating travel time (minutes or presets), closing/reopening roads without losing identity, adding new roads, resetting simulation, and viewing all 38 road segments with live congestion badges.</div>
  </div>
  <div class="shot-card">
    <img src="../reports/screenshots/04_algorithms_comparison.png" alt="Algorithms and Graph Structures" />
    <div class="shot-cap"><strong>4. Algorithms &amp; Graph Structures:</strong> Side-by-side comparison of Dijkstra (Adj List), Dijkstra (Adj Matrix), and Bellman-Ford (Edge List) on identical inputs, plus Negative-Weight/Cycle validation buttons and Live Memory &amp; Data-Structure Inspector.</div>
  </div>

  <div class="page-break"></div>
  <div class="shot-card">
    <img src="../reports/screenshots/05_benchmarks_charts.png" alt="Benchmark Charts" />
    <div class="shot-cap"><strong>5. Benchmark Charts:</strong> Four Matplotlib charts generated from real C++ <code>std::chrono</code> benchmark runs (10–2,000 vertices, sparse &amp; dense) comparing runtime scaling and log-scale memory usage.</div>
  </div>
  <div class="shot-card">
    <img src="../reports/screenshots/06_results_and_tests.png" alt="Benchmark Results Table" />
    <div class="shot-cap"><strong>6. Measured Benchmark Results Table:</strong> Full 38-configuration CSV-backed results table showing vertices, edges, density, average &amp; median runtime (&mu;s), operation counts, relaxations, memory bytes, and parity PASS status.</div>
  </div>
  <div class="shot-card">
    <img src="../reports/screenshots/07_test_suite.png" alt="Automated Test Suite Results" />
    <div class="shot-cap"><strong>7. Automated Correctness Test Suite:</strong> Displays all 18 deterministic C++ edge-case tests (empty, single vertex, disconnected, one-way, closure/reopening, negative weight rejection, negative cycle detection) passing 18/18.</div>
  </div>

  <div class="page-break"></div>
  <div class="sec-title">SECTION 4: SYSTEM FLOWCHARTS</div>
  <h3>Flowchart A: Shortest-Path Route Calculation Pipeline</h3>
  <div class="box" style="text-align:center;">
    <svg viewBox="0 0 760 220" width="100%" xmlns="http://www.w3.org/2000/svg">
      <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L9 5 L0 9z" fill="#022225"/></marker></defs>
      <rect x="10" y="18" width="130" height="44" rx="7" fill="#CAFFDE" stroke="#238689" stroke-width="1.5"/>
      <text x="75" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">User Input</text>
      <text x="75" y="51" text-anchor="middle" font-size="8.5" fill="#022225">Src, Dst &amp; Algo</text>

      <line x1="140" y1="40" x2="165" y2="40" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="165" y="18" width="130" height="44" rx="7" fill="#ffffff" stroke="#238689" stroke-width="1.5"/>
      <text x="230" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">Node.js Backend</text>
      <text x="230" y="51" text-anchor="middle" font-size="8.5" fill="#022225">POST /api/route</text>

      <line x1="295" y1="40" x2="320" y2="40" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="320" y="18" width="135" height="44" rx="7" fill="#022225"/>
      <text x="387" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#F2FFF6">C++ Worker Graph</text>
      <text x="387" y="51" text-anchor="middle" font-size="8.5" fill="#CAFFDE">Synchronized State</text>

      <line x1="455" y1="40" x2="480" y2="40" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="480" y="18" width="130" height="44" rx="7" fill="#25C5E9" stroke="#022225" stroke-width="1.3"/>
      <text x="545" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">Algorithm Select</text>
      <text x="545" y="51" text-anchor="middle" font-size="8.5" fill="#022225">Dijkstra / Bellman-Ford</text>

      <line x1="610" y1="40" x2="635" y2="40" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="635" y="18" width="115" height="44" rx="7" fill="#CAFFDE" stroke="#238689" stroke-width="1.5"/>
      <text x="692" y="37" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">Shortest Path</text>
      <text x="692" y="51" text-anchor="middle" font-size="8.5" fill="#022225">dist[] &amp; relaxations</text>

      <path d="M 692 62 L 692 105 L 610 105" fill="none" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="465" y="83" width="145" height="44" rx="7" fill="#ffffff" stroke="#238689" stroke-width="1.5"/>
      <text x="537" y="102" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">Path Reconstruction</text>
      <text x="537" y="116" text-anchor="middle" font-size="8.5" fill="#022225">parentIdx + parentRoad</text>

      <line x1="465" y1="105" x2="430" y2="105" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="275" y="83" width="155" height="44" rx="7" fill="#CAFFDE" stroke="#238689" stroke-width="1.5"/>
      <text x="352" y="102" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">Format &amp; Log SQLite</text>
      <text x="352" y="116" text-anchor="middle" font-size="8.5" fill="#022225">hr/min/sec + route_history</text>

      <line x1="275" y1="105" x2="240" y2="105" stroke="#022225" stroke-width="1.5" marker-end="url(#arr)"/>
      <rect x="95" y="83" width="145" height="44" rx="7" fill="#25C5E9" stroke="#022225" stroke-width="1.3"/>
      <text x="167" y="102" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">Frontend Result &amp;</text>
      <text x="167" y="116" text-anchor="middle" font-size="10" font-weight="700" fill="#022225">SVG Map Highlight</text>
    </svg>
  </div>

  <h3>Flowchart B: Dynamic Road Updates &amp; Closures</h3>
  <div class="box" style="text-align:center;">
    <svg viewBox="0 0 760 110" width="100%" xmlns="http://www.w3.org/2000/svg">
      <defs><marker id="arr2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L9 5 L0 9z" fill="#022225"/></marker></defs>
      <rect x="10" y="25" width="128" height="48" rx="7" fill="#CAFFDE" stroke="#238689" stroke-width="1.5"/>
      <text x="74" y="45" text-anchor="middle" font-size="9.5" font-weight="700" fill="#022225">Update / Close /</text>
      <text x="74" y="59" text-anchor="middle" font-size="9.5" font-weight="700" fill="#022225">Reopen Road</text>

      <line x1="138" y1="49" x2="162" y2="49" stroke="#022225" stroke-width="1.5" marker-end="url(#arr2)"/>
      <rect x="162" y="25" width="132" height="48" rx="7" fill="#ffffff" stroke="#238689" stroke-width="1.5"/>
      <text x="228" y="45" text-anchor="middle" font-size="9.5" font-weight="700" fill="#022225">Validate Input</text>
      <text x="228" y="59" text-anchor="middle" font-size="8.2" fill="#022225">0.5 &le; min &le; 300</text>

      <line x1="294" y1="49" x2="318" y2="49" stroke="#022225" stroke-width="1.5" marker-end="url(#arr2)"/>
      <rect x="318" y="25" width="144" height="48" rx="7" fill="#022225"/>
      <text x="390" y="45" text-anchor="middle" font-size="9.5" font-weight="700" fill="#F2FFF6">C++ Worker Mutate</text>
      <text x="390" y="59" text-anchor="middle" font-size="8.2" fill="#CAFFDE">Rebuild List/Matrix/Edge</text>

      <line x1="462" y1="49" x2="486" y2="49" stroke="#022225" stroke-width="1.5" marker-end="url(#arr2)"/>
      <rect x="486" y="25" width="128" height="48" rx="7" fill="#CAFFDE" stroke="#238689" stroke-width="1.5"/>
      <text x="550" y="45" text-anchor="middle" font-size="9.5" font-weight="700" fill="#022225">SQLite Sync + Log</text>
      <text x="550" y="59" text-anchor="middle" font-size="8.2" fill="#022225">roads &amp; activity_log</text>

      <line x1="614" y1="49" x2="638" y2="49" stroke="#022225" stroke-width="1.5" marker-end="url(#arr2)"/>
      <rect x="638" y="25" width="112" height="48" rx="7" fill="#25C5E9" stroke="#022225" stroke-width="1.3"/>
      <text x="694" y="45" text-anchor="middle" font-size="9.5" font-weight="700" fill="#022225">Refresh UI &amp;</text>
      <text x="694" y="59" text-anchor="middle" font-size="9.5" font-weight="700" fill="#022225">Re-route Map</text>
    </svg>
  </div>

  <div class="sec-title">SECTION 5: DATA STRUCTURES</div>
  <table>
    <thead>
      <tr><th>Data Structure</th><th>Meaning</th><th>Why Used</th><th>Where Used</th><th>Simple Example</th><th>Complexity</th></tr>
    </thead>
    <tbody>{ds_html}</tbody>
  </table>

  <div class="page-break"></div>
  <div class="sec-title">SECTION 6: ALGORITHMS (STEP-BY-STEP, PSEUDOCODE &amp; HAND-SOLVED EXAMPLES)</div>
  <h3>A. Dijkstra's Algorithm (Binary Min-Heap + Adjacency List)</h3>
  <p>
    1. Check all open edges are non-negative (<code>w >= 0</code>). If negative weight found, reject immediately.<br/>
    2. Set <code>dist[src] = 0</code>, all other <code>dist[v] = +INF</code>, and push <code>(0, src)</code> into min-heap.<br/>
    3. Pop minimum <code>(d, u)</code>. If <code>d > dist[u]</code>, skip stale entry. If <code>u == dst</code>, stop early.<br/>
    4. Relax every open neighbor <code>(v, w)</code> of <code>u</code>: if <code>dist[u] + w < dist[v]</code>, update <code>dist[v]</code>, set <code>parentIdx[v] = u</code>, <code>parentRoad[v] = roadId</code>, and push <code>(dist[v], v)</code>.
  </p>
  <div class="box-dark">DIJKSTRA(G, src, dst):
  dist[0..V-1] = INF; dist[src] = 0; PQ.push((0, src))
  while !PQ.empty():
    (d, u) = PQ.pop_min()
    if d > dist[u]: continue
    if u == dst: break
    for (v, roadId, w) in G.adjList[u]:
      if dist[u] + w &lt; dist[v]:
        dist[v] = dist[u] + w; parentIdx[v] = u; parentRoad[v] = roadId; PQ.push((dist[v], v))</div>
  <div class="box">
    <strong>Manually Solvable Example (Kharghar Segment):</strong> Let CBD Belapur (5) &rarr; Kharghar Stn (6) = 8.5 min, Belapur (5) &rarr; Hiranandani (8) = 5.0 min, Hiranandani (8) &rarr; Kharghar Stn (6) = 4.5 min.<br/>
    &bull; Start at 5 (<code>dist[5]=0</code>). Pop 5 &rarr; relax 6 (<code>8.5</code>) and 8 (<code>5.0</code>).<br/>
    &bull; Pop 8 (<code>5.0</code>) &rarr; <code>5.0 + 4.5 = 9.5</code> (not &lt; 8.5), so 6 stays <code>8.5</code>. Pop 6 (<code>8.5</code>) &rarr; Fastest = <strong>0 hr 08 min 30 sec</strong>.
  </div>

  <h3>B. Bellman-Ford Algorithm (Edge List + Early Termination + Cycle Check)</h3>
  <p>
    1. Set <code>dist[src] = 0</code>, others <code>+INF</code>.<br/>
    2. Run up to <code>V - 1</code> passes over <code>directedEdges_</code>. Relax <code>(u, v, w)</code> if <code>dist[u] + w < dist[v]</code>. If an entire pass makes zero updates, break early.<br/>
    3. Run <code>V</code>-th pass: any edge still relaxable marks a reachable negative cycle; run BFS from those nodes to check if <code>dst</code> is affected.
  </p>
  <div class="box-dark">BELLMAN_FORD(G, src, dst):
  dist[0..V-1] = INF; dist[src] = 0
  for pass = 1 to V - 1:
    updated = false
    for (u, v, roadId, w) in G.directedEdges:
      if dist[u] != INF and dist[u] + w &lt; dist[v]:
        dist[v] = dist[u] + w; parentIdx[v] = u; parentRoad[v] = roadId; updated = true
    if !updated: break
  // V-th pass + BFS propagation checks negativeCycleDetected &amp; dstAffectedByNegativeCycle</div>
  <div class="box">
    <strong>Manually Solvable Negative-Weight Example (Validation):</strong> Edges: <code>0->1 (5)</code>, <code>0->2 (6)</code>, <code>2->1 (-3)</code>, <code>1->3 (2)</code>.<br/>
    &bull; Pass 1 updates <code>dist[1]=5, dist[2]=6, dist[1]=min(5, 6-3)=3, dist[3]=3+2=5</code>.<br/>
    &bull; Pass 2 makes 0 updates &rarr; Early stops! Shortest path = <code>0->2->1->3</code> = <strong>5.0 min</strong> (Dijkstra rejects this input due to <code>-3</code>).
  </div>

  <div class="page-break"></div>
  <div class="sec-title">SECTION 7: HOW THE PROJECT WORKS (ACTUAL FILES, FUNCTIONS &amp; APIS)</div>
  <ul>
    <li><strong>Data Layer (<code>data/kharghar_network.json</code>, <code>data/traffic_network.db</code>):</strong> Initial network seeds SQLite (<code>intersections</code>, <code>roads</code>, <code>activity_log</code>, <code>route_history</code> tables) inside <code>backend/server.js</code> via <code>seedDatabaseFromJson()</code> using Node's native <code>node:sqlite</code> (<code>DatabaseSync</code>).</li>
    <li><strong>C++17 Core (<code>src/traffic_engine.hpp</code>, <code>src/traffic_engine.cpp</code>):</strong> Class <code>TrafficGraph</code> holds synchronized <code>adjList_</code>, <code>adjMatrix_</code>, and <code>directedEdges_</code>. Key methods: <code>dijkstraAdjList()</code>, <code>dijkstraAdjMatrix()</code>, <code>bellmanFord()</code>, <code>updateRoadWeight()</code>, <code>closeRoad()</code>, <code>reopenRoad()</code>, <code>addRoad()</code>, <code>removeRoad()</code>, <code>runBenchmarkSuite()</code>.</li>
    <li><strong>CLI &amp; Worker Bridge (<code>src/main_cli.cpp</code>):</strong> Builds <code>bin/traffic_cli</code>. Supports <code>--interactive</code>, <code>--inspect</code>, <code>--route</code>, <code>--compare</code>, <code>--benchmark</code>, and <code>--worker</code> (JSON-lines IPC over stdin/stdout used by <code>CppWorker</code> in <code>backend/server.js</code>).</li>
    <li><strong>Backend APIs (<code>backend/server.js</code> on port 3051):</strong>
      <ul>
        <li><code>GET /api/network</code>: Returns authoritative graph state, <code>memoryStats</code>, dashboard KPIs (<code>computeDashboardMetrics</code>), and SQLite logs.</li>
        <li><code>POST /api/route</code>: Runs <code>dijkstra</code>, <code>matrix</code>, <code>bellman</code>, or <code>compare</code> in C++, logs to <code>route_history</code>, returns formatted <code>hr / min / sec</code> durations.</li>
        <li><code>POST /api/roads/update</code>, <code>/api/roads/close</code>, <code>/api/roads/reopen</code>, <code>/api/roads/add</code>, <code>/api/roads/delete</code>, <code>/api/reset</code>: Validate inputs, mutate C++ worker, sync SQLite (<code>syncDbFromWorkerData()</code>), and log activity.</li>
        <li><code>POST /api/negative-demo</code>, <code>GET/POST /api/benchmarks</code>, <code>GET /api/benchmarks/csv</code>, <code>GET/POST /api/tests</code>.</li>
      </ul>
    </li>
    <li><strong>Frontend (<code>frontend/index.html</code>, <code>frontend/styles.css</code>, <code>frontend/map.js</code>, <code>frontend/app.js</code>):</strong> <code>KhargharMap</code> class renders interactive SVG roads/intersections with pan/zoom/signal simulation and dispatches clicks to <code>renderIntersectionInspector()</code> / <code>renderRoadInspector()</code> in <code>app.js</code>.</li>
  </ul>

  <div class="sec-title">SECTION 8: COMPLEXITY IN SIMPLE HINGLISH</div>
  <div class="box">
    <ul>
      <li><strong>O(V) — Linear in Vertices:</strong> Har intersection ko sirf ek baar visit ya store karna (e.g., <code>dist[]</code> aur <code>parent[]</code> arrays mein V elements = <code>O(V)</code> space).</li>
      <li><strong>O(E) — Linear in Edges:</strong> Saari sadkon ki list ko ek baar scan karna (Bellman-Ford ka ek pass <code>O(E)</code> leta hai).</li>
      <li><strong>O((V + E) log V) — Dijkstra (Adjacency List + Min-Heap):</strong> Har vertex ek baar heap se nikalta hai (<code>V log V</code>) aur har road relax hone par heap update hota hai (<code>E log V</code>). Sparse road maps par yeh sabse fast aur scalable formula hai.</li>
      <li><strong>O(V&sup2;) — Adjacency Matrix:</strong> Har vertex ke liye poori row (<code>V</code> columns) check karni padti hai aur matrix <code>V x V</code> cells leti hai. Agar V=1,000 ho toh 10,00,000 cells ban jaati hain (~24 MB) chahe roads sirf 3,200 hi hon!</li>
      <li><strong>O(V &times; E) — Bellman-Ford:</strong> Worst case mein V-1 baar saare E edges relax karne padte hain. Small graphs par early stopping aur vector cache ki wajah se fast lagta hai, par V aur E badhte hi (e.g. Dense V=500, E=50,000) runtime tezi se jump karta hai.</li>
    </ul>
  </div>

  <div class="page-break"></div>
  <div class="sec-title">SECTION 9: TESTING AND BENCHMARKS (MEASURED EVIDENCE)</div>
  <p><strong>Automated Correctness Suite (<code>bin/test_suite</code>):</strong> {test_data['passed']} / {test_data['total']} PASS across all boundary &amp; adversarial inputs:</p>
  <table>
    <thead><tr><th>#</th><th>Test Case</th><th>Input</th><th>Actual Measured Output</th><th>Status</th></tr></thead>
    <tbody>{test_sample_html}</tbody>
  </table>

  <p><strong>Measured C++ Benchmark Highlights (Seed 2026051, 5 repeats, separated graph generation):</strong></p>
  <table>
    <thead><tr><th>Dataset</th><th>Algorithm</th><th>Representation</th><th>Avg (&mu;s)</th><th>Med (&mu;s)</th><th>Ops</th><th>Graph Mem</th></tr></thead>
    <tbody>{bench_summary_html}</tbody>
  </table>
  <p>
    <strong>What These Numbers Prove:</strong> At <strong>V=1000 Sparse</strong>, Adjacency List Dijkstra runs in <strong>{b_1000_dl['avg_runtime_us']} &mu;s</strong> using <strong>{int(b_1000_dl['graph_memory_bytes']):,} B</strong>, whereas Adjacency Matrix takes <strong>{b_1000_dm['avg_runtime_us']} &mu;s</strong> (29.5&times; slower) and <strong>{int(b_1000_dm['graph_memory_bytes']):,} B</strong> (146.9&times; more RAM). At <strong>V=2000 Sparse</strong>, Dijkstra List stays under 100 &mu;s (<strong>{b_2000_dl['avg_runtime_us']} &mu;s</strong>) vs Bellman-Ford <strong>{b_2000_bf['avg_runtime_us']} &mu;s</strong>. At <strong>V=500 Dense</strong> (50,000 edges), Bellman-Ford jumps to <strong>{b_500d_bf['avg_runtime_us']} &mu;s</strong> vs Dijkstra List <strong>{b_500d_dl['avg_runtime_us']} &mu;s</strong>.
  </p>

  <div class="page-break"></div>
  <div class="sec-title">SECTION 10: 32 VIVA QUESTIONS &amp; EASY HINGLISH ANSWERS</div>
  {viva_html}

  <div class="page-break"></div>
  <div class="sec-title">SECTION 11: COMPLETE HINGLISH SPEAKING SCRIPT (FOR VIVA)</div>
  <div class="box">
    <p><strong>Opening (30 sec):</strong> "Good morning Sir/Ma'am. Mera naam [Your Name] hai aur mera Case Study No. 51 hai — <em>Real-Time Traffic Congestion Analyzer</em>. Isme humne Navi Mumbai aur Kharghar ke 19 intersections aur 38 roads ko ek weighted mixed graph ke roop mein model kiya hai, jahan vertices chowks/stations hain aur edge weights minutes mein travel time hain."</p>
    <p><strong>Architecture &amp; Data Structures (45 sec):</strong> "Sir, yeh sirf frontend demo nahi hai — iske peeche ek C++17 DSA engine hai (<code>traffic_engine.cpp</code>), jo Node.js backend aur SQLite database se connected hai. Same authoritative graph teen representations mein sync rehta hai: Adjacency List (<code>O(V+E)</code>), Adjacency Matrix (<code>O(V²)</code>), aur Edge List (<code>O(V+E)</code>)."</p>
    <p><strong>Algorithms &amp; Edge Cases (45 sec):</strong> "Humne Dijkstra (Binary Min-Heap aur Matrix variants) aur Bellman-Ford implement aur compare kiye hain. Ordinary road weights non-negative hote hain isliye Dijkstra reject guard ke saath optimal hai. Agar kabhi negative weights test karne hon, toh Bellman-Ford early termination aur V-th pass BFS se reachable negative cycles detect karke invalid finite paths ko block karta hai."</p>
    <p><strong>Evidence &amp; Conclusion (45 sec):</strong> "Timing se pehle humne 18 automated C++ edge-case tests pass kiye hain — closed roads, one-way roads, duplicate edges, disconnected nodes aur negative cycles. Benchmarks mein V=1000 sparse par Adjacency List Dijkstra 74.35 µs mein chala jabki Matrix 2191 µs aur 24 MB RAM le gaya. Is measured evidence ke base par hum sparse urban road routing ke liye Adjacency List + Min-Heap Dijkstra recommend karte hain."</p>
  </div>

  <div class="sec-title">SECTION 12: 12-STEP LIVE DEMONSTRATION GUIDE</div>
  <table>
    <thead><tr><th>Step</th><th>What to Click</th><th>What to Say</th></tr></thead>
    <tbody>{demo_html}</tbody>
  </table>

  <div class="sec-title">SECTION 13: ASSUMPTIONS AND LIMITATIONS</div>
  <div class="box">
    <ul>
      <li><strong>Simulated Traffic vs Live Traffic:</strong> Kharghar coordinates approximate schematic placements hain aur travel times simulated model weights hain, live Google/TomTom GPS probes nahi.</li>
      <li><strong>Static Per-Query Snapshot:</strong> Algorithm ek route query ke dauran current weights ko fixed manta hai; time-dependent future congestion prediction included nahi hai.</li>
      <li><strong>Simulated Traffic Signals:</strong> Map par dikhne wale Red/Yellow/Green dots visual traffic simulation indicators hain, real civic signal-controller integration nahi.</li>
      <li><strong>Matrix Scale Limit:</strong> Adjacency Matrix <code>O(V²)</code> memory leti hai, isliye dense/large benchmarks practical limits (<code>V <= 1000</code> sparse, <code>V <= 500</code> dense) tak run kiye gaye.</li>
    </ul>
  </div>

  <div class="sec-title">SECTION 14: CONCLUSION</div>
  <div class="box">
    Case Study No. 51 successfully demonstrates that combining <strong>Adjacency List (<code>O(V+E)</code>)</strong> with <strong>Binary Min-Heap Dijkstra (<code>O((V+E) log V)</code>)</strong> provides the best balance of speed, memory efficiency, and dynamic route accuracy for sparse urban road networks like Navi Mumbai / Kharghar, backed by 18/18 passing correctness tests, 38 reproducible C++ benchmark measurements, a functional CLI experiment, SQLite persistence, and a complete interactive web dashboard.
  </div>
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

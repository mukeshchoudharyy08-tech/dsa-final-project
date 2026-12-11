import csv
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "benchmark_results.csv")
OUT_PPTX = os.path.join(ROOT, "presentation", "case_study_51_presentation.pptx")
os.makedirs(os.path.dirname(OUT_PPTX), exist_ok=True)

MINT_CREAM = RGBColor(0xF2, 0xFF, 0xF6)
TEA_GREEN = RGBColor(0xCA, 0xFF, 0xDE)
SKY_AQUA = RGBColor(0x25, 0xC5, 0xE9)
DARK_CYAN = RGBColor(0x23, 0x86, 0x89)
INK_BLACK = RGBColor(0x02, 0x22, 0x25)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x45, 0x66, 0x69)


def set_slide_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, badge_text, title_text, subtitle_text):
    # Top dark Ink Black bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.1))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INK_BLACK
    bar.line.fill.background()

    # Sky Aqua accent stripe
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.06), Inches(13.333), Inches(0.06))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = SKY_AQUA
    stripe.line.fill.background()

    # Badge
    badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.45), Inches(0.24), Inches(1.35), Inches(0.56))
    badge.fill.solid()
    badge.fill.fore_color.rgb = SKY_AQUA
    badge.line.fill.background()
    tf = badge.text_frame
    tf.word_wrap = False
    p = tf.paragraphs[0]
    p.text = badge_text
    p.alignment = PP_ALIGN.CENTER
    p.font.bold = True
    p.font.size = Pt(14)
    p.font.color.rgb = INK_BLACK

    # Title
    tb = slide.shapes.add_textbox(Inches(1.98), Inches(0.14), Inches(10.9), Inches(0.85))
    tf2 = tb.text_frame
    tf2.word_wrap = True
    p1 = tf2.paragraphs[0]
    p1.text = title_text
    p1.font.bold = True
    p1.font.size = Pt(22)
    p1.font.color.rgb = MINT_CREAM

    p2 = tf2.add_paragraph()
    p2.text = subtitle_text
    p2.font.size = Pt(12.5)
    p2.font.color.rgb = TEA_GREEN


def add_card(slide, left, top, width, height, title, bullets, bg=WHITE, title_color=DARK_CYAN):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = DARK_CYAN
    card.line.width = Pt(1.2)

    tb = slide.shapes.add_textbox(Inches(left + 0.2), Inches(top + 0.14), Inches(width - 0.4), Inches(height - 0.28))
    tf = tb.text_frame
    tf.word_wrap = True
    p0 = tf.paragraphs[0]
    p0.text = title
    p0.font.bold = True
    p0.font.size = Pt(15)
    p0.font.color.rgb = title_color
    p0.space_after = Pt(6)

    for b in bullets:
        p = tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(12.2)
        p.font.color.rgb = INK_BLACK
        p.space_after = Pt(4)
    return tb


def main():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    def get_avg(ds, algo, rep):
        for r in rows:
            if r["dataset"] == ds and r["algorithm"] == algo and r["representation"] == rep:
                return r["avg_runtime_us"]
        return "N/A"

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # SLIDE 1: Problem Statement, Scenario & Graph Model
    s1 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s1, MINT_CREAM)
    add_header(
        s1, "SLIDE 1/4",
        "Problem Statement, Scenario & Navi Mumbai / Kharghar Graph Model",
        "Case Study No. 51: Real-Time Traffic Congestion Analyzer (Weighted Graphs & Shortest Paths)"
    )
    add_card(
        s1, 0.45, 1.35, 6.2, 2.7,
        "Objective & Algorithmic Investigation",
        [
            "Estimate fastest routes when road travel times change dynamically due to congestion or closures.",
            "Model intersections as vertices (V=19) and roads as weighted edges (E=38, weights in minutes).",
            "Compare Dijkstra & Bellman-Ford across identical inputs using reproducible C++17 experiments.",
            "User-facing durations formatted in hr / min / sec; compute timings in microseconds (µs)."
        ],
        bg=WHITE
    )
    add_card(
        s1, 0.45, 4.25, 6.2, 2.85,
        "Kharghar & Navi Mumbai Graph Specification",
        [
            "Kharghar Core: Railway Station, Utsav Chowk, Central Park, Hiranandani, Sectors 7/12/20/35, Little World Mall, Taloja Link Rd.",
            "Surrounding Nodes: Ghansoli, Kopar Khairane, Vashi, Nerul, Seawoods, CBD Belapur, Taloja, Kalamboli, Panvel.",
            "Mixed Graph: 29 two-way roads + 9 one-way flyovers, underpasses & U-turn bays (left-hand traffic).",
            "Authoritative simulated model synchronized across C++ core, SQLite DB, CLI & Web Map."
        ],
        bg=TEA_GREEN, title_color=INK_BLACK
    )
    map_img = os.path.join(ROOT, "reports", "screenshots", "02_map_route.png")
    if os.path.exists(map_img):
        s1.shapes.add_picture(map_img, Inches(6.9), Inches(1.35), width=Inches(5.95))

    # SLIDE 2: Data Structures & Shortest-Path Algorithms
    s2 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s2, MINT_CREAM)
    add_header(
        s2, "SLIDE 2/4",
        "Synchronized Graph Data Structures & Shortest-Path Algorithms",
        "Adjacency List vs Adjacency Matrix vs Edge List • Dijkstra vs Bellman-Ford"
    )
    add_card(
        s2, 0.45, 1.35, 4.0, 5.7,
        "Graph Representations (C++17)",
        [
            "Adjacency List — O(V + E): Primary structure for sparse road maps (2,016 B on Kharghar). Fast neighbor iteration.",
            "Adjacency Matrix — O(V²): Grid lookup for academic comparison (9,120 B on Kharghar; 24 MB at V=1000).",
            "Edge List — O(V + E): Flat vector of directed edges (5,816 B) used by Bellman-Ford & road closure/update tracking.",
            "Road Closure Rule: Sets isClosed=true while keeping road identity & metadata intact."
        ],
        bg=WHITE
    )
    add_card(
        s2, 4.68, 1.35, 4.0, 5.7,
        "Dijkstra's Algorithm",
        [
            "Uses Binary Min-Heap over Adjacency List: O((V + E) log V) time, O(V + E) space.",
            "Also implemented on Adjacency Matrix: O(V²) time for empirical comparison.",
            "Precondition: Strictly requires non-negative road travel times (w >= 0).",
            "Explicitly rejects negative edge weights before search rather than producing wrong results.",
            "Tracks parentVertex & parentRoadId for exact segment reconstruction."
        ],
        bg=TEA_GREEN, title_color=INK_BLACK
    )
    add_card(
        s2, 8.91, 1.35, 3.97, 5.7,
        "Bellman-Ford Algorithm",
        [
            "Uses Edge List over open directed edges: O(V * E) worst-case time, O(V + E) space.",
            "Runs up to V - 1 relaxation passes with early termination when no edge improves.",
            "Supports negative edge weights in isolated academic validation tests.",
            "Performs V-th pass + BFS propagation to detect reachable negative cycles.",
            "Refuses finite shortest-path output when a negative cycle affects destination."
        ],
        bg=WHITE
    )

    # SLIDE 3: Benchmark Results & Experimental Evidence
    s3 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s3, MINT_CREAM)
    add_header(
        s3, "SLIDE 3/4",
        "Measured Benchmark Results & Experimental Evidence",
        "Fixed Seed (2026051), 5 Repetitions, Graph Generation Separated from Algorithm Execution"
    )
    c1 = os.path.join(ROOT, "graphs", "chart_1_dijkstra_vs_bellman_ford.png")
    c2 = os.path.join(ROOT, "graphs", "chart_2_list_vs_matrix.png")
    if os.path.exists(c1):
        s3.shapes.add_picture(c1, Inches(0.45), Inches(1.32), width=Inches(6.05))
    if os.path.exists(c2):
        s3.shapes.add_picture(c2, Inches(6.8), Inches(1.32), width=Inches(6.05))

    add_card(
        s3, 0.45, 5.05, 12.4, 2.1,
        "Key Measured Findings (18 / 18 Correctness Tests PASS • 38 / 38 Benchmark Configs PASS)",
        [
            f"V=1000 Sparse (E=3200): Dijkstra List = {get_avg('V=1000 Sparse','Dijkstra','Adjacency List')} µs (164 KB) vs Matrix = {get_avg('V=1000 Sparse','Dijkstra','Adjacency Matrix')} µs (24 MB) vs Bellman-Ford = {get_avg('V=1000 Sparse','Bellman-Ford','Edge List')} µs.",
            f"V=2000 Sparse (E=6500): Dijkstra List = {get_avg('V=2000 Sparse','Dijkstra','Adjacency List')} µs vs Bellman-Ford = {get_avg('V=2000 Sparse','Bellman-Ford','Edge List')} µs; V=500 Dense (E=50,000): Dijkstra List = {get_avg('V=500 Dense','Dijkstra','Adjacency List')} µs vs Bellman-Ford = {get_avg('V=500 Dense','Bellman-Ford','Edge List')} µs.",
            "Honest Observation: On small/shallow graphs (e.g. V=19 Kharghar), contiguous Edge-List cache locality + early stop makes Bellman-Ford (~2.3 µs) competitive with min-heap Dijkstra, but O(VE) degrades rapidly as V & E grow."
        ],
        bg=TEA_GREEN, title_color=INK_BLACK
    )

    # SLIDE 4: Recommendation, Conclusion & Limitations
    s4 = prs.slides.add_slide(blank_layout)
    set_slide_bg(s4, MINT_CREAM)
    add_header(
        s4, "SLIDE 4/4",
        "Recommendation, Conclusion, Limitations & Project Deliverables",
        "Evidence-Backed Algorithmic Choice for Urban Road-Network Routing"
    )
    add_card(
        s4, 0.45, 1.35, 6.1, 3.0,
        "Justified Final Recommendation",
        [
            "Primary Engine: Dijkstra (Adjacency List + Binary Min-Heap) for O((V+E) log V) scalability and minimal O(V+E) RAM on sparse city road maps.",
            "Auxiliary Structure: Maintain Edge List in sync for road closures, weight updates, SQLite persistence, and Bellman-Ford verification.",
            "Safeguard: Enforce non-negative travel times for road traffic; route negative-weight test cases strictly to Bellman-Ford."
        ],
        bg=TEA_GREEN, title_color=INK_BLACK
    )
    add_card(
        s4, 6.75, 1.35, 6.1, 3.0,
        "Assumptions & Limitations",
        [
            "Simulated Model: Kharghar travel times and signal cycles are academic simulations, not live GPS feeds.",
            "Static Per-Query Weights: Assumes edge weights do not change mid-journey.",
            "Matrix Memory Ceiling: O(V²) Adjacency Matrix becomes infeasible beyond a few thousand vertices."
        ],
        bg=WHITE
    )

    # Hyperlinks card
    link_card = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.45), Inches(4.55), Inches(12.4), Inches(2.5))
    link_card.fill.solid()
    link_card.fill.fore_color.rgb = INK_BLACK
    link_card.line.color.rgb = SKY_AQUA
    link_card.line.width = Pt(1.5)
    ltb = s4.shapes.add_textbox(Inches(0.7), Inches(4.7), Inches(11.9), Inches(2.2))
    ltf = ltb.text_frame
    ltf.word_wrap = True
    lp0 = ltf.paragraphs[0]
    lp0.text = "Deliverables & Direct Project Hyperlinks"
    lp0.font.bold = True
    lp0.font.size = Pt(15)
    lp0.font.color.rgb = SKY_AQUA
    lp0.space_after = Pt(6)

    links = [
        ("Algorithm Design Document (Markdown)", "../reports/algorithm_design_document.md"),
        ("5–7 Page Analytical Benchmark Report (PDF)", "../reports/analytical_report.pdf"),
        ("Complete Project & Hinglish Viva Guide (PDF)", "./Traffic_Analyzer_Project_And_Viva_Guide.pdf"),
        ("Measured Benchmark Dataset (CSV)", "../data/benchmark_results.csv"),
        ("C++17 Engine & Automated 18-Test Suite", "../src/traffic_engine.cpp"),
    ]
    for label, rel_target in links:
        p = ltf.add_paragraph()
        run = p.add_run()
        run.text = f"• {label}  [{rel_target}]"
        run.hyperlink.address = rel_target
        run.font.size = Pt(12)
        run.font.color.rgb = MINT_CREAM
        p.space_after = Pt(3)

    prs.save(OUT_PPTX)
    print(f"Generated {OUT_PPTX}")


if __name__ == "__main__":
    main()

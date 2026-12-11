import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(ROOT, "data", "benchmark_results.csv")
OUT_DIR = os.path.join(ROOT, "graphs")
os.makedirs(OUT_DIR, exist_ok=True)

MINT_CREAM = "#F2FFF6"
TEA_GREEN = "#CAFFDE"
SKY_AQUA = "#25C5E9"
DARK_CYAN = "#238689"
INK_BLACK = "#022225"
AMBER = "#d97706"

plt.rcParams.update({
    "figure.facecolor": "#ffffff",
    "axes.facecolor": MINT_CREAM,
    "axes.edgecolor": DARK_CYAN,
    "axes.labelcolor": INK_BLACK,
    "text.color": INK_BLACK,
    "xtick.color": INK_BLACK,
    "ytick.color": INK_BLACK,
    "grid.color": "#bfe8cf",
    "grid.linestyle": "--",
    "grid.linewidth": 0.7,
    "font.size": 10,
})


def load_rows():
    rows = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append({
                "dataset": r["dataset"],
                "vertices": int(r["vertices"]),
                "edges": int(r["edges"]),
                "density": float(r["density"]),
                "topology": r["topology"],
                "algorithm": r["algorithm"],
                "representation": r["representation"],
                "avg_us": float(r["avg_runtime_us"]),
                "med_us": float(r["median_runtime_us"]),
                "ops": int(r["avg_operations"]),
                "relax": int(r["avg_relaxations"]),
                "mem_bytes": int(r["graph_memory_bytes"]),
                "aux_bytes": int(r["auxiliary_bytes"]),
                "ok": r["correctness_ok"],
            })
    return rows


def save_fig(fig, filename):
    path = os.path.join(OUT_DIR, filename)
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


def chart_1_dijkstra_vs_bellman(rows):
    sparse = [r for r in rows if r["topology"] == "sparse"]
    vs = sorted(set(r["vertices"] for r in sparse))
    d_list = [next(r["avg_us"] for r in sparse if r["vertices"] == v and r["algorithm"] == "Dijkstra" and r["representation"] == "Adjacency List") for v in vs]
    bf = [next(r["avg_us"] for r in sparse if r["vertices"] == v and r["algorithm"] == "Bellman-Ford") for v in vs]

    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.plot(vs, d_list, marker="o", linewidth=2.4, color=SKY_AQUA, label="Dijkstra (Adjacency List + Min-Heap)")
    ax.plot(vs, bf, marker="s", linewidth=2.4, color=INK_BLACK, label="Bellman-Ford (Edge List + Early Stop)")
    ax.set_title("Chart 1: Dijkstra vs Bellman-Ford Runtime (Sparse Graphs, E ≈ 3V)", fontweight="bold", pad=10)
    ax.set_xlabel("Number of Vertices (V)")
    ax.set_ylabel("Average Runtime (microseconds, µs)")
    ax.grid(True)
    ax.legend(frameon=True, facecolor="#ffffff", edgecolor=DARK_CYAN)
    save_fig(fig, "chart_1_dijkstra_vs_bellman_ford.png")


def chart_2_list_vs_matrix(rows):
    sparse = [r for r in rows if r["topology"] == "sparse" and r["algorithm"] == "Dijkstra"]
    vs_mat = sorted(set(r["vertices"] for r in sparse if r["representation"] == "Adjacency Matrix"))
    d_list = [next(r["avg_us"] for r in sparse if r["vertices"] == v and r["representation"] == "Adjacency List") for v in vs_mat]
    d_mat = [next(r["avg_us"] for r in sparse if r["vertices"] == v and r["representation"] == "Adjacency Matrix") for v in vs_mat]

    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.plot(vs_mat, d_list, marker="o", linewidth=2.4, color=DARK_CYAN, label="Dijkstra — Adjacency List O((V+E) log V)")
    ax.plot(vs_mat, d_mat, marker="^", linewidth=2.4, color=AMBER, label="Dijkstra — Adjacency Matrix O(V²)")
    ax.set_title("Chart 2: Adjacency List vs Adjacency Matrix (Sparse Road Networks)", fontweight="bold", pad=10)
    ax.set_xlabel("Number of Vertices (V)")
    ax.set_ylabel("Average Runtime (microseconds, µs)")
    ax.grid(True)
    ax.legend(frameon=True, facecolor="#ffffff", edgecolor=DARK_CYAN)
    save_fig(fig, "chart_2_list_vs_matrix.png")


def chart_3_sparse_vs_dense(rows):
    dense = [r for r in rows if r["topology"] == "dense"]
    vs = sorted(set(r["vertices"] for r in dense))
    d_list = [next(r["avg_us"] for r in dense if r["vertices"] == v and r["representation"] == "Adjacency List") for v in vs]
    d_mat = [next(r["avg_us"] for r in dense if r["vertices"] == v and r["representation"] == "Adjacency Matrix") for v in vs]
    bf = [next(r["avg_us"] for r in dense if r["vertices"] == v and r["algorithm"] == "Bellman-Ford") for v in vs]

    x = np.arange(len(vs))
    w = 0.25
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.bar(x - w, d_list, width=w, color=SKY_AQUA, edgecolor=INK_BLACK, label="Dijkstra (Adj List)")
    ax.bar(x, d_mat, width=w, color=DARK_CYAN, edgecolor=INK_BLACK, label="Dijkstra (Adj Matrix)")
    ax.bar(x + w, bf, width=w, color=INK_BLACK, label="Bellman-Ford (Edge List)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"V={v}" for v in vs])
    ax.set_title("Chart 3: Dense Graph Scaling Comparison (E up to 50,000)", fontweight="bold", pad=10)
    ax.set_xlabel("Dense Graph Size")
    ax.set_ylabel("Average Runtime (microseconds, µs)")
    ax.grid(True, axis="y")
    ax.legend(frameon=True, facecolor="#ffffff", edgecolor=DARK_CYAN)
    save_fig(fig, "chart_3_sparse_vs_dense.png")


def chart_4_memory_usage(rows):
    sparse = [r for r in rows if r["topology"] == "sparse"]
    vs = sorted(set(r["vertices"] for r in sparse if r["representation"] == "Adjacency Matrix"))
    mem_list = [next(r["mem_bytes"] for r in sparse if r["vertices"] == v and r["representation"] == "Adjacency List") / 1024.0 for v in vs]
    mem_mat = [next(r["mem_bytes"] for r in sparse if r["vertices"] == v and r["representation"] == "Adjacency Matrix") / 1024.0 for v in vs]
    mem_edge = [next(r["mem_bytes"] for r in sparse if r["vertices"] == v and r["representation"] == "Edge List") / 1024.0 for v in vs]

    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    ax.plot(vs, mem_list, marker="o", linewidth=2.4, color=SKY_AQUA, label="Adjacency List O(V + E)")
    ax.plot(vs, mem_edge, marker="s", linewidth=2.2, color=DARK_CYAN, label="Edge List O(V + E)")
    ax.plot(vs, mem_mat, marker="^", linewidth=2.4, color=INK_BLACK, label="Adjacency Matrix O(V²)")
    ax.set_yscale("log")
    ax.set_title("Chart 4: Graph Storage Memory Footprint (Sparse Networks, Log Scale)", fontweight="bold", pad=10)
    ax.set_xlabel("Number of Vertices (V)")
    ax.set_ylabel("Graph Storage (KB, log scale)")
    ax.grid(True, which="both")
    ax.legend(frameon=True, facecolor="#ffffff", edgecolor=DARK_CYAN)
    save_fig(fig, "chart_4_memory_usage.png")


def main():
    rows = load_rows()
    chart_1_dijkstra_vs_bellman(rows)
    chart_2_list_vs_matrix(rows)
    chart_3_sparse_vs_dense(rows)
    chart_4_memory_usage(rows)


if __name__ == "__main__":
    main()

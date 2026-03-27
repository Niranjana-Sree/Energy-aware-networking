import matplotlib.pyplot as plt

schedulers = ["ML-Based", "RIEGO", "FCFS"]
avg_exec_ms = [59.34, 64.81, 184.62]

colors = ["#3498db", "#f39c12", "#2ecc71"]

plt.figure(figsize=(6, 4))
bars = plt.bar(
    schedulers,
    avg_exec_ms,
    color=colors,
    edgecolor="black",
    alpha=0.85,
)

for bar, t in zip(bars, avg_exec_ms):
    h = bar.get_height()
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        h,
        f"{t:.2f}ms",
        ha="center",
        va="bottom",
        fontsize=11,
        fontweight="bold",
    )

plt.ylabel("Execution Time (ms)")
plt.xlabel("Scheduler")
plt.title("Scheduling Overhead")
plt.ylim(0, max(avg_exec_ms) * 1.2)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig("paper/figs/scheduling_overhead_updated.png", dpi=300)
plt.close()


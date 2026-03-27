import matplotlib.pyplot as plt

schedulers = ["ML-Based", "RIEGO", "FCFS"]
deadline_misses = [0, 2, 22]

plt.figure(figsize=(6, 4))
colors_dm = ["#2ecc71", "#f39c12", "#e74c3c"]
bars = plt.bar(schedulers, deadline_misses,
               color=colors_dm, edgecolor="black", alpha=0.85)

for bar, m in zip(bars, deadline_misses):
    h = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2, h,
             f"{m}", ha="center", va="bottom",
             fontsize=11, fontweight="bold")

plt.ylabel("Deadline Misses (count)")
plt.xlabel("Scheduler")
plt.title("Deadline Miss Comparison")
plt.ylim(0, max(deadline_misses) * 1.2)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig("paper/figs/deadline_misses_updated.png", dpi=300)
plt.close()


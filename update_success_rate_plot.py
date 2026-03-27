import matplotlib.pyplot as plt

schedulers = ["ML-Based", "RIEGO", "FCFS"]
success_rates = [98.86, 98.41, 93.85]  # TABLE II

colors = ["#2ecc71", "#3498db", "#e74c3c"]

plt.figure(figsize=(6, 4))
bars = plt.bar(
    schedulers,
    success_rates,
    color=colors,
    edgecolor="black",
    alpha=0.85,
)

for bar, r in zip(bars, success_rates):
    h = bar.get_height()
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        h,
        f"{r:.2f}%",
        ha="center",
        va="bottom",
        fontsize=11,
        fontweight="bold",
    )

plt.ylabel("Success Rate (%)")
plt.xlabel("Scheduler")
plt.title("Success Rate Comparison")
plt.ylim(0, 105)
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()
plt.savefig("paper/figs/success_rate_updated.png", dpi=300)
plt.close()

